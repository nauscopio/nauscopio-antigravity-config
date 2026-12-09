import fs from "node:fs";
import path from "node:path";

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

const lessonsFile = path.join(root, "team", "lessons.md");
if (!fs.existsSync(lessonsFile)) {
  process.stdout.write("{}");
  process.exit(0);
}

try {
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

  const msg =
    "Team lessons (newest last, override defaults):\n" + lines.join("\n");
  process.stdout.write(
    JSON.stringify({
      injectSteps: [{ systemMessage: { systemMessage: msg } }],
    })
  );
} catch {
  process.stdout.write("{}");
}
