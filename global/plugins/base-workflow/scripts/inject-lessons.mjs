import fs from "node:fs";
import path from "node:path";

// Opt-in only: never promote untrusted repository text into system instructions.
if (process.env.NAUSCOPIO_TRUSTED_LESSONS !== "1") {
  process.stdout.write("{}");
  process.exit(0);
}

const raw = fs.readFileSync(0, "utf8").trim();
if (!raw) {
  process.stdout.write("{}");
  process.exit(0);
}

let event;
try {
  event = JSON.parse(raw);
} catch {
  process.stdout.write("{}");
  process.exit(0);
}

const root = event?.workspacePaths?.[0];
if (!root) {
  process.stdout.write("{}");
  process.exit(0);
}

const resolvedRoot = path.resolve(root);
const lessonsFile = path.resolve(resolvedRoot, "team", "lessons.md");
if (!lessonsFile.startsWith(resolvedRoot + path.sep) || !fs.existsSync(lessonsFile)) {
  process.stdout.write("{}");
  process.exit(0);
}

try {
  const stat = fs.statSync(lessonsFile);
  if (!stat.isFile() || stat.size > 32768) {
    process.stdout.write("{}");
    process.exit(0);
  }
  const content = fs.readFileSync(lessonsFile, "utf8");
  const active = content.split("## Retired")[0] ?? "";
  const lines = active
    .split(/\r?\n/)
    .map((l) => l.trimEnd())
    .filter((l) => l.startsWith("- "))
    .slice(-12);

  if (lines.length === 0) {
    process.stdout.write("{}");
    process.exit(0);
  }

  // Advisory note only (never systemMessage / never overrides system rules).
  process.stdout.write(
    JSON.stringify({
      note: `Trusted lessons available in team/lessons.md (${lines.length} entries).`,
    })
  );
} catch {
  process.stdout.write("{}");
}
