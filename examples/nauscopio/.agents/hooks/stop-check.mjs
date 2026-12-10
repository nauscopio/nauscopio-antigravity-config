import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

const raw = fs.readFileSync(0, "utf8").trim();
if (!raw) {
  process.stdout.write(JSON.stringify({ decision: "stop" }));
  process.exit(0);
}

let event;
try {
  event = JSON.parse(raw);
} catch {
  process.stdout.write(JSON.stringify({ decision: "stop" }));
  process.exit(0);
}

const root = event?.workspacePaths?.[0];
if (!root || (event?.executionNum ?? 0) >= 3) {
  process.stdout.write(JSON.stringify({ decision: "stop" }));
  process.exit(0);
}

const git = spawnSync(
  "git",
  ["status", "--porcelain=v1", "-z", "--untracked-files=all"],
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
  const destPath = entry.slice(3).replace(/\\/g, "/");
  if (destPath) {
    affectedPaths.push(destPath);
    existingDestinations.push(destPath);
  }
  if (x === "R" || x === "C" || y === "R" || y === "C") {
    const origPath = (tokens[i + 1] ?? "").replace(/\\/g, "/");
    if (origPath) affectedPaths.push(origPath);
    i += 1; // Consume original path emitted after NUL for renames/copies
  }
}

if (affectedPaths.length === 0) {
  process.stdout.write(JSON.stringify({ decision: "stop" }));
  process.exit(0);
}

const touchedTools = affectedPaths.some(
  (f) => f.startsWith("tools/") && f.endsWith(".py")
);
const touchedJs = [...new Set(existingDestinations)].filter(
  (f) =>
    f.startsWith("assets/") &&
    f.endsWith(".js") &&
    fs.existsSync(path.join(root, f))
);

const failures = [];

if (touchedTools) {
  const suites = ["tools/test_audit_nauscopio.py", "tools/test_validate_local.py"].filter(
    (rel) => fs.existsSync(path.join(root, rel))
  );
  if (suites.length > 0) {
    const py = spawnSync("python", ["-B", "-m", "unittest", ...suites], {
      cwd: root,
      encoding: "utf8",
      timeout: 35000,
    });
    if (py.error || py.status !== 0) {
      failures.push(`unittest failed (exit=${py.status ?? "err"}, suites=${suites.join(",")})`);
    }
  }
}

for (const jsFile of touchedJs) {
  const chk = spawnSync("node", ["--check", jsFile], {
    cwd: root,
    encoding: "utf8",
    timeout: 8000,
  });
  if (chk.error || chk.status !== 0) {
    failures.push(`node --check failed (${jsFile}, exit=${chk.status ?? "err"})`);
  }
}

if (failures.length > 0) {
  process.stdout.write(
    JSON.stringify({
      decision: "continue",
      reason:
        "Checks failed after your edits. Fix the root cause (never weaken assertions) and re-run locally: " +
        failures.join("; "),
    })
  );
} else {
  process.stdout.write(JSON.stringify({ decision: "stop" }));
}
