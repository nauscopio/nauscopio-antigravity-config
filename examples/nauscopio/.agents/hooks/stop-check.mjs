import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

const raw = fs.readFileSync(0, "utf8").trim();
if (!raw) {
  process.stdout.write(JSON.stringify({ decision: "stop", status: "incomplete", note: "Missing hook input; no checks performed." }));
  process.exit(0);
}

let event;
try {
  event = JSON.parse(raw);
} catch {
  process.stdout.write(JSON.stringify({ decision: "stop", status: "incomplete", note: "Invalid hook input; no checks performed." }));
  process.exit(0);
}

const root = event?.workspacePaths?.[0];
if (!root || (event?.executionNum ?? 0) >= 3) {
  process.stdout.write(JSON.stringify({
    decision: "stop",
    status: "incomplete",
    note: !root ? "No workspace; checks not performed." : "Retry limit reached; unresolved checks must be reported, not accepted.",
  }));
  process.exit(0);
}

// Porcelain v1 uses repository-relative paths, even from a nested workspace.
const prefixResult = spawnSync("git", ["rev-parse", "--show-prefix"], {
  cwd: root, encoding: "utf8", timeout: 5000,
});
if (prefixResult.error || prefixResult.status !== 0) {
  process.stdout.write(JSON.stringify({ decision: "stop", status: "incomplete", note: "Git workspace prefix unavailable." }));
  process.exit(0);
}
const prefix = (prefixResult.stdout ?? "").replace(/\r?\n$/, "").replace(/\\/g, "/");
const relativeToWorkspace = (repoPath) => {
  const clean = repoPath.replace(/\\/g, "/");
  if (prefix && !clean.startsWith(prefix)) return null;
  const rel = clean.slice(prefix.length);
  return rel && !rel.split("/").includes("..") ? rel : null;
};

const git = spawnSync(
  "git",
  ["--no-optional-locks", "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", "."],
  {
    cwd: root,
    encoding: "utf8",
    timeout: 5000,
  }
);

if (git.error || git.status !== 0) {
  process.stdout.write(
    JSON.stringify({
      decision: "stop",
      status: "incomplete",
      note: `git status unavailable (status=${git.status ?? "err"})`,
    })
  );
  process.exit(0);
}

const tokens = (git.stdout ?? "").split("\0");
const affectedPaths = [];
const existingDestinations = [];
for (let i = 0; i < tokens.length; i += 1) {
  const entry = tokens[i];
  if (!entry || entry.length < 4) continue;
  const x = entry[0];
  const y = entry[1];
  const destPath = relativeToWorkspace(entry.slice(3));
  if (destPath) {
    affectedPaths.push(destPath);
    existingDestinations.push(destPath);
  }
  if (x === "R" || x === "C" || y === "R" || y === "C") {
    const origPath = relativeToWorkspace(tokens[i + 1] ?? "");
    if (origPath) affectedPaths.push(origPath);
    i += 1; // Consume original path emitted after NUL for renames/copies
  }
}

if (affectedPaths.length === 0) {
  process.stdout.write(JSON.stringify({ decision: "stop", status: "not_applicable", note: "No changes in workspace." }));
  process.exit(0);
}

const touchedTools = affectedPaths.some(
  (f) => (f.startsWith("tools/") && f.endsWith(".py")) ||
    f === "tools/reg36.mjs" || f.startsWith("tools/vendor/acorn-")
);
const touchedDesign = affectedPaths.some(
  (f) => f === "DESIGN.md" || f === "tools/check_design_tokens.py" ||
    f === "tools/test_check_design_tokens.py" ||
    /^assets\/v[^/]+\/(?:report-core\.min\.css|portada(?:\.min)?\.css|initP52\.js)$/.test(f) ||
    f.startsWith(".agents/skills/nauscopio-frontend-design/")
);
const touchedHook = affectedPaths.some(
  (f) => f === ".agents/hooks/stop-check.mjs" || f === ".agents/hooks.json"
);
const agentsChanged = affectedPaths.includes("AGENTS.md");
const proposalChanged = affectedPaths.includes("entrada-propuesta.md");
const workshopChanged = proposalChanged || affectedPaths.some(
  (f) => f === "entrada-original.md" || f.startsWith("referencias-codex/")
);
const touchedConfig = agentsChanged || workshopChanged || affectedPaths.some(
  (f) => f === "tools/check_config_sync.py" ||
    f === "tools/test_check_config_sync.py" ||
    f === "docs/generar_portable.py" || f === "docs/regresiones.md" ||
    (f.startsWith(".agents/rules/") && f.endsWith(".md")) ||
    (f.startsWith(".agents/skills/") && f.endsWith(".md")) ||
    /^NAUSCOPIO-Directivas-IA-[^/]+\.md$/.test(f)
);
const touchedJs = [...new Set(existingDestinations)].filter(
  (f) =>
    ((f.startsWith("assets/") && f.endsWith(".js")) || f === ".agents/hooks/stop-check.mjs") &&
    fs.existsSync(path.join(root, f))
);

const failures = [];
let configNotice = "";
let executed = 0;
const suites = new Set();
const required = [
  ["tools/check_ine_series.py", "tools/test_check_ine_series.py"],
  ["tools/validate_local.py", "tools/test_blogger.py"],
  ["tools/audit_nauscopio.py", "tools/test_audit_nauscopio.py"],
  ["tools/validate_local.py", "tools/test_validate_local.py"],
  ["tools/check_design_tokens.py", "tools/test_check_design_tokens.py"],
  [".agents/hooks/stop-check.mjs", "tools/test_stop_check.py"],
  ["tools/check_config_sync.py", "tools/test_check_config_sync.py"],
];
if (touchedTools || touchedDesign || touchedHook || touchedConfig) {
  for (const [source, test] of required) {
    const relevant = source === "tools/check_design_tokens.py" ? touchedDesign :
      source === "tools/check_config_sync.py" ? (touchedTools || touchedConfig) :
      source === ".agents/hooks/stop-check.mjs" ? (touchedHook || touchedTools) :
      touchedTools;
    if (!relevant) continue;
    const sourceExists = fs.existsSync(path.join(root, source));
    const testExists = fs.existsSync(path.join(root, test));
    if (testExists) suites.add(test);
    // A missing suite for an affected implementation is not a successful check.
    else if (sourceExists || affectedPaths.includes(source) || affectedPaths.includes(test)) {
      failures.push("Required suite unavailable: " + test);
    }
  }
  if (touchedTools && suites.size === 0) failures.push("No applicable Python suites available.");
  if (suites.size > 0) {
    const py = spawnSync("python", ["-B", "-m", "unittest", ...suites], {
      cwd: root, encoding: "utf8", timeout: 35000,
    });
    executed += 1;
    if (py.error || py.status !== 0) {
      failures.push("unittest failed (exit=" + (py.status ?? "err") + ", suites=" + [...suites].join(",") + ")");
    }
  }
}

if (touchedDesign) {
  const checker = "tools/check_design_tokens.py";
  if (!fs.existsSync(path.join(root, checker))) {
    failures.push("Design checker unavailable.");
  } else {
    const design = spawnSync("python", ["-B", checker], { cwd: root, encoding: "utf8", timeout: 8000 });
    executed += 1;
    if (design.error || design.status !== 0) {
      failures.push("Design verification failed or incomplete (exit=" + (design.status ?? "err") + ")");
    }
  }
}

if (touchedConfig) {
  const checker = "tools/check_config_sync.py";
  if (!fs.existsSync(path.join(root, checker))) {
    failures.push("Config sync checker unavailable.");
  } else {
    const workshop = workshopChanged || ["entrada-original.md", "referencias-codex"].some(
      (name) => fs.existsSync(path.join(root, name))
    );
    const args = ["-B", checker];
    if (workshop) args.push("--candidate");
    if (proposalChanged) args.push("--integrity", "entrada-propuesta.md");
    if (agentsChanged) args.push("--entry-only", "AGENTS.md");
    const cfg = spawnSync("python", args, { cwd: root, encoding: "utf8", timeout: 8000 });
    executed += 1;
    // Forward only known messages. Never expose raw subprocess output.
    const notices = new Set();
    for (const line of (cfg.stdout || "").split(/\r?\n/)) {
      if (!line.startsWith("AVISO:")) continue;
      notices.add(line === "AVISO: Stop deshabilitado en el descriptor archivado"
        ? "Stop deshabilitado en el descriptor archivado."
        : "Hay avisos adicionales. Revisar el comprobador de configuración local.");
    }
    if (notices.size) configNotice = " AVISO: " + [...notices].join(" ");
    if (cfg.error || cfg.status !== 0) {
      failures.push("Config sync verification failed or incomplete (exit=" + (cfg.status ?? "err") + ")");
    }
  }
}

for (const jsFile of touchedJs) {
  const chk = spawnSync("node", ["--check", jsFile], {
    cwd: root, encoding: "utf8", timeout: 8000,
  });
  executed += 1;
  if (chk.error || chk.status !== 0) {
    failures.push("node --check failed (" + jsFile + ", exit=" + (chk.status ?? "err") + ")");
  }
}

if (failures.length > 0) {
  process.stdout.write(
    JSON.stringify({
      decision: "continue",
      status: "failed_or_incomplete",
      reason:
        "Checks failed after your edits. Fix the root cause (never weaken assertions) and re-run locally: " +
        failures.join("; ") + configNotice,
    })
  );
} else {
  process.stdout.write(JSON.stringify({
    decision: "stop",
    status: executed ? "verified" : "not_applicable",
    note: executed ? "Selected checks passed; this is not a publication approval." + configNotice : "No applicable automated checks.",
  }));
}
