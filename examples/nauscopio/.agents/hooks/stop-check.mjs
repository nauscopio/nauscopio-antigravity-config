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

const git = spawnSync("git", ["status", "--porcelain"], {
  cwd: root,
  encoding: "utf8",
  timeout: 5000,
});
const lines = (git.stdout ?? "")
  .split(/\r?\n/)
  .map((l) => l.trim())
  .filter(Boolean);

if (lines.length === 0) {
  process.stdout.write(JSON.stringify({ decision: "stop" }));
  process.exit(0);
}

const changedFiles = lines.map((l) => l.slice(3).replace(/\\/g, "/"));
const touchedTools = changedFiles.some(
  (f) => f.startsWith("tools/") && f.endsWith(".py")
);
const touchedJs = changedFiles.filter(
  (f) => f.startsWith("assets/") && f.endsWith(".js") && fs.existsSync(path.join(root, f))
);

const failures = [];

if (touchedTools) {
  const py = spawnSync(
    "python",
    ["-m", "unittest", "tools/test_audit_nauscopio.py", "tools/test_validate_local.py"],
    { cwd: root, encoding: "utf8", timeout: 45000 }
  );
  if (py.status !== 0) {
    const tail = ((py.stdout ?? "") + "\n" + (py.stderr ?? "")).slice(-1200);
    failures.push("unittest failed:\n" + tail);
  }
}

for (const jsFile of touchedJs) {
  const chk = spawnSync("node", ["--check", jsFile], {
    cwd: root,
    encoding: "utf8",
    timeout: 10000,
  });
  if (chk.status !== 0) {
    const tail = ((chk.stdout ?? "") + "\n" + (chk.stderr ?? "")).slice(-600);
    failures.push(`node --check ${jsFile} failed:\n` + tail);
  }
}

if (failures.length > 0) {
  process.stdout.write(
    JSON.stringify({
      decision: "continue",
      reason:
        "Checks failed after your edits. Fix the root cause (never weaken or delete assertions):\n" +
        failures.join("\n---\n"),
    })
  );
} else {
  process.stdout.write(JSON.stringify({ decision: "stop" }));
}
