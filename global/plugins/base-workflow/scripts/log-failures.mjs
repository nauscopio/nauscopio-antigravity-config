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

const err = event?.error;
const root = event?.workspacePaths?.[0];
if (!err || !root) {
  process.stdout.write("{}");
  process.exit(0);
}

const teamDir = path.join(root, "team");
if (!fs.existsSync(teamDir)) {
  process.stdout.write("{}");
  process.exit(0);
}

try {
  const row = {
    at: new Date().toISOString().slice(0, 19),
    cmd: String(event?.toolCall?.args?.CommandLine ?? ""),
    error: String(err).slice(0, 300),
  };
  fs.appendFileSync(
    path.join(teamDir, "failures.jsonl"),
    JSON.stringify(row) + "\n",
    "utf8"
  );
} catch {
  // Never block tool execution on logging errors
}

process.stdout.write("{}");
