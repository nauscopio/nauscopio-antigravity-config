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

function isWithin(parentDir, childPath) {
  const rel = path.relative(parentDir, childPath);
  return Boolean(rel) && !rel.startsWith("..") && !path.isAbsolute(rel);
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

  const lessonsFile = path.join(realTeamDir, "lessons.md");
  const fileLstat = fs.lstatSync(lessonsFile);
  if (!fileLstat.isFile() || fileLstat.isSymbolicLink() || fileLstat.size > 32768) {
    process.stdout.write("{}");
    process.exit(0);
  }
  const realLessons = fs.realpathSync(lessonsFile);
  if (!isWithin(realTeamDir, realLessons)) {
    process.stdout.write("{}");
    process.exit(0);
  }

  const flags = fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW ?? 0);
  fd = fs.openSync(lessonsFile, flags);
  const stat = fs.fstatSync(fd);
  if (!stat.isFile() || stat.nlink !== 1 || stat.size > 32768) {
    process.stdout.write("{}");
    process.exit(0);
  }
  const content = fs.readFileSync(fd, "utf8");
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
} finally {
  if (fd !== undefined) {
    try {
      fs.closeSync(fd);
    } catch {
      // ignore
    }
  }
}
