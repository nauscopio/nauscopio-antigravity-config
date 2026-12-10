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

const resolvedRoot = path.resolve(root);
const teamDir = path.resolve(resolvedRoot, "team");
if (!teamDir.startsWith(resolvedRoot + path.sep) || !fs.existsSync(teamDir)) {
  process.stdout.write("{}");
  process.exit(0);
}

function classifyError(message) {
  const text = String(message).toLowerCase();
  if (text.includes("timeout") || text.includes("timed out")) return "timeout";
  if (text.includes("enoent") || text.includes("not found")) return "not_found";
  if (text.includes("eperm") || text.includes("eacces") || text.includes("denied")) return "permission";
  if (text.includes("syntax")) return "syntax";
  return "tool_error";
}

try {
  // Never store literal CommandLine arguments or raw error payloads (privacy / GOV-10).
  const row = {
    at: new Date().toISOString(),
    tool: String(event?.toolCall?.name ?? "run_command").slice(0, 64),
    category: classifyError(err),
  };
  const outPath = path.resolve(teamDir, "failures.jsonl");
  if (outPath.startsWith(teamDir + path.sep)) {
    fs.appendFileSync(outPath, JSON.stringify(row) + "\n", "utf8");
  }
} catch {
  // Never block tool execution on logging errors
}

process.stdout.write("{}");
