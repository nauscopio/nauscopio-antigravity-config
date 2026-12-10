import fs from "node:fs";

const raw = fs.readFileSync(0, "utf8").trim();
if (!raw) process.exit(0);

let payload;
try {
  payload = JSON.parse(raw);
} catch {
  process.stdout.write(
    JSON.stringify({
      decision: "force_ask",
      reason: "Unparseable hook payload; requires explicit confirmation.",
    })
  );
  process.exit(0);
}

const cmd = String(payload?.toolCall?.args?.CommandLine ?? "");

function splitSegments(input) {
  const segments = [];
  let current = "";
  let quote = null;
  for (let i = 0; i < input.length; i += 1) {
    const ch = input[i];
    const next = input[i + 1];
    if (quote) {
      if (ch === "\\" && quote === '"' && next !== undefined) {
        current += ch + next;
        i += 1;
      } else if (ch === quote) {
        quote = null;
        current += ch;
      } else {
        current += ch;
      }
      continue;
    }
    if (ch === "'" || ch === '"') {
      quote = ch;
      current += ch;
      continue;
    }
    if (ch === ";" || ch === "\n" || ch === "\r") {
      if (current.trim()) segments.push(current.trim());
      current = "";
      continue;
    }
    if ((ch === "&" && next === "&") || (ch === "|" && next === "|")) {
      if (current.trim()) segments.push(current.trim());
      current = "";
      i += 1;
      continue;
    }
    if (ch === "|") {
      if (current.trim()) segments.push(current.trim());
      current = "";
      continue;
    }
    current += ch;
  }
  if (quote !== null) {
    return null; // Unbalanced quotes
  }
  if (current.trim()) segments.push(current.trim());
  return segments;
}

function tokenizeSegment(segment) {
  const tokens = [];
  let cur = "";
  let quote = null;
  for (let i = 0; i < segment.length; i += 1) {
    const ch = segment[i];
    const next = segment[i + 1];
    if (quote) {
      if (ch === "\\" && quote === '"' && next !== undefined) {
        cur += next;
        i += 1;
      } else if (ch === quote) {
        quote = null;
      } else {
        cur += ch;
      }
      continue;
    }
    if (ch === "'" || ch === '"') {
      quote = ch;
      continue;
    }
    if (/\s/.test(ch)) {
      if (cur) {
        tokens.push(cur);
        cur = "";
      }
      continue;
    }
    cur += ch;
  }
  if (quote !== null) return null;
  if (cur) tokens.push(cur);
  return tokens;
}

function isGeminiRootTarget(arg) {
  const norm = arg.replace(/\\/g, "/").replace(/\/+$/, "").toLowerCase();
  return (
    norm === ".gemini" ||
    norm === "~/.gemini" ||
    norm === "%userprofile%/.gemini" ||
    norm === "$home/.gemini" ||
    norm.endsWith("/.gemini")
  );
}

function isRootTarget(arg) {
  const norm = arg.replace(/\\/g, "/");
  return norm === "/" || norm === "/*" || /^[a-z]:\/?$/i.test(norm);
}

function parseGitSubcommand(args) {
  const valueFlags = new Set(["-c", "-C", "--git-dir", "--work-tree", "--namespace", "--exec-path"]);
  let i = 0;
  while (i < args.length) {
    const t = args[i];
    if (t === "--") {
      i += 1;
      break;
    }
    if (valueFlags.has(t)) {
      i += 2;
      continue;
    }
    if (t.startsWith("-")) {
      i += 1;
      continue;
    }
    return { sub: t.toLowerCase(), rest: args.slice(i + 1) };
  }
  return { sub: "", rest: [] };
}

function classifySegment(segment) {
  const tokens = tokenizeSegment(segment);
  if (!tokens) {
    return { decision: "force_ask", reason: "Unparseable command segment; requires explicit confirmation." };
  }
  if (tokens.length === 0) return null;

  // Skip leading env assignments (KEY=VAL) or sudo/env wrappers
  let idx = 0;
  while (idx < tokens.length && (/^[A-Za-z_][A-Za-z0-9_]*=/.test(tokens[idx]) || ["sudo", "env"].includes(tokens[idx].toLowerCase()))) {
    idx += 1;
  }
  if (idx >= tokens.length) return null;

  const bin = tokens[idx].replace(/\\/g, "/").split("/").pop().toLowerCase().replace(/\.exe$/, "");
  const args = tokens.slice(idx + 1);

  if (bin === "rm") {
    let recursive = false;
    let force = false;
    const targets = [];
    let afterDoubleDash = false;
    for (const a of args) {
      if (!afterDoubleDash && a === "--") {
        afterDoubleDash = true;
        continue;
      }
      if (!afterDoubleDash && a.startsWith("--")) {
        const low = a.toLowerCase();
        if (low === "--recursive") recursive = true;
        else if (low === "--force") force = true;
        continue;
      }
      if (!afterDoubleDash && a.startsWith("-") && a.length > 1) {
        const flags = a.slice(1).toLowerCase();
        if (flags.includes("r")) recursive = true;
        if (flags.includes("f")) force = true;
        continue;
      }
      targets.push(a);
    }
    if (recursive && force && targets.some(isRootTarget)) {
      return { decision: "deny", reason: "Blocked catastrophic command: recursive forced delete on root." };
    }
    if (recursive && targets.some(isGeminiRootTarget)) {
      return { decision: "deny", reason: "Blocked catastrophic command: deleting .gemini configuration directory." };
    }
    if (recursive && force) {
      return {
        decision: "force_ask",
        reason: "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
      };
    }
  }

  if (bin === "remove-item" || bin === "ri" || bin === "rmdir" || bin === "rd") {
    const lowArgs = args.map((a) => a.toLowerCase());
    const hasRecurse = lowArgs.some((a) => a === "-recurse" || a === "-r" || a === "/s");
    const hasForce = lowArgs.some((a) => a === "-force" || a === "-fo" || a === "/q");
    const targets = args.filter((a) => !a.startsWith("-") && !/^\/[a-z]+$/i.test(a));
    if (targets.some(isGeminiRootTarget)) {
      return { decision: "deny", reason: "Blocked catastrophic command: deleting .gemini configuration directory." };
    }
    if (bin === "remove-item" && hasRecurse && hasForce) {
      return {
        decision: "force_ask",
        reason: "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
      };
    }
  }

  if (bin === "git") {
    const { sub, rest } = parseGitSubcommand(args);
    if (sub === "push") {
      let hasForce = false;
      let touchesProtected = false;
      for (const a of rest) {
        const low = a.toLowerCase();
        if (
          low === "--force" ||
          low === "-f" ||
          low === "--force-with-lease" ||
          low.startsWith("--force-with-lease=") ||
          low === "--force-if-includes"
        ) {
          hasForce = true;
          continue;
        }
        if (a.startsWith("-") && !a.startsWith("--") && a.slice(1).includes("f")) {
          hasForce = true;
          continue;
        }
        if (a.startsWith("-")) continue;
        if (a.startsWith("+")) hasForce = true;
        const ref = a.replace(/^\+/, "");
        const dst = ref.includes(":") ? ref.split(":").pop() : ref;
        const dstLow = dst.toLowerCase();
        if (
          dstLow === "main" ||
          dstLow === "master" ||
          dstLow === "refs/heads/main" ||
          dstLow === "refs/heads/master"
        ) {
          touchesProtected = true;
        }
      }
      if (hasForce && touchesProtected) {
        return { decision: "deny", reason: "Blocked catastrophic command: forced git push to main/master." };
      }
      return {
        decision: "force_ask",
        reason: "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
      };
    }
    if (sub === "reset" && rest.some((a) => a.toLowerCase() === "--hard")) {
      return {
        decision: "force_ask",
        reason: "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
      };
    }
    if (
      sub === "clean" &&
      rest.some((a) => a.toLowerCase() === "--force" || (a.startsWith("-") && !a.startsWith("--") && a.slice(1).includes("f")))
    ) {
      return {
        decision: "force_ask",
        reason: "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
      };
    }
  }

  if (bin === "gh" && args[0]?.toLowerCase() === "pr" && args[1]?.toLowerCase() === "merge") {
    return {
      decision: "force_ask",
      reason: "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
    };
  }

  if ((bin === "npm" || bin === "pnpm" || bin === "yarn") && args[0]?.toLowerCase() === "publish") {
    return {
      decision: "force_ask",
      reason: "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
    };
  }

  const FORCE_ASK_SEGMENT = [
    /\b(prisma\s+migrate\s+deploy|alembic\s+upgrade|typeorm\s+migration:run|drop\s+table|truncate\s+table)\b/i,
    /(\.env(?:\.(?!example\b|sample\b|template\b)[\w.-]+)?(?=$|[\s"'`;|&])|\bprintenv\b|get-childitem\s+env:|\bcredentials\b|\bid_rsa\b)/i,
  ];
  if (bin !== "echo" && bin !== "write-output" && bin !== "printf") {
    for (const re of FORCE_ASK_SEGMENT) {
      if (re.test(segment)) {
        return {
          decision: "force_ask",
          reason:
            "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
        };
      }
    }
  }

  return null;
}

const segments = splitSegments(cmd);
if (!segments) {
  process.stdout.write(
    JSON.stringify({
      decision: "force_ask",
      reason: "Unparseable command line (unbalanced quotes); requires explicit confirmation.",
    })
  );
  process.exit(0);
}

let forceAsk = null;
for (const seg of segments) {
  const verdict = classifySegment(seg);
  if (!verdict) continue;
  if (verdict.decision === "deny") {
    process.stdout.write(JSON.stringify(verdict));
    process.exit(0);
  }
  if (verdict.decision === "force_ask" && !forceAsk) {
    forceAsk = verdict;
  }
}

if (forceAsk) {
  process.stdout.write(JSON.stringify(forceAsk));
  process.exit(0);
}

process.stdout.write(JSON.stringify({ decision: "ask" }));
