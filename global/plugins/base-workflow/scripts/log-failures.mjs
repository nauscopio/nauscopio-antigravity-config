import fs from "node:fs";
import path from "node:path";

// Opt-in only: never write into a repository tree unless explicitly enabled.
if (process.env.NAUSCOPIO_LOG_FAILURES !== "1") {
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

const err = event?.error;
const root = event?.workspacePaths?.[0];
if (!err || !root) {
  process.stdout.write("{}");
  process.exit(0);
}

function isWithin(parentDir, childPath) {
  const rel = path.relative(parentDir, childPath);
  return Boolean(rel) && !rel.startsWith("..") && !path.isAbsolute(rel);
}

function classifyError(message) {
  const text = String(message).toLowerCase();
  if (text.includes("timeout") || text.includes("timed out")) return "timeout";
  if (text.includes("enoent") || text.includes("not found")) return "not_found";
  if (text.includes("eperm") || text.includes("eacces") || text.includes("denied")) return "permission";
  if (text.includes("syntax")) return "syntax";
  return "tool_error";
}

let fd;
try {
  const realRoot = fs.realpathSync(path.resolve(root));
  const teamDir = path.join(realRoot, "team");
  const teamLstat = fs.lstatSync(teamDir);
  if (!teamLstat.isDirectory() || teamLstat.isSymbolicLink()) {
    process.stdout.write("{}");
    process.exit(0);
  }
  const realTeamDir = fs.realpathSync(teamDir);
  if (!isWithin(realRoot, realTeamDir)) {
    process.stdout.write("{}");
    process.exit(0);
  }

  const outPath = path.join(realTeamDir, "failures.jsonl");
  try {
    const outLstat = fs.lstatSync(outPath);
    if (!outLstat.isFile() || outLstat.isSymbolicLink()) {
      process.stdout.write("{}");
      process.exit(0);
    }
    const realOut = fs.realpathSync(outPath);
    if (!isWithin(realTeamDir, realOut)) {
      process.stdout.write("{}");
      process.exit(0);
    }
  } catch (statErr) {
    if (statErr?.code !== "ENOENT") {
      process.stdout.write("{}");
      process.exit(0);
    }
  }

  // Never store literal CommandLine arguments or raw error payloads (privacy / GOV-10).
  const row = {
    at: new Date().toISOString(),
    tool: String(event?.toolCall?.name ?? "run_command").slice(0, 64),
    category: classifyError(err),
  };

  const flags =
    fs.constants.O_WRONLY |
    fs.constants.O_APPEND |
    fs.constants.O_CREAT |
    (fs.constants.O_NOFOLLOW ?? 0);
  fd = fs.openSync(outPath, flags, 0o600);
  const fdStat = fs.fstatSync(fd);
  if (fdStat.isFile() && fdStat.nlink === 1) {
    fs.writeSync(fd, JSON.stringify(row) + "\n", undefined, "utf8");
  }
} catch {
  // Never block tool execution on logging errors
} finally {
  if (fd !== undefined) {
    try {
      fs.closeSync(fd);
    } catch {
      // ignore
    }
  }
}

process.stdout.write("{}");
