import fs from "node:fs";

const raw = fs.readFileSync(0, "utf8").trim();
if (!raw) process.exit(0);

let payload;
try {
  payload = JSON.parse(raw);
} catch {
  process.exit(0);
}

const cmd = String(payload?.toolCall?.args?.CommandLine ?? "");

const HARD_DENY = [
  /\brm\s+-[a-z]*r[a-z]*f\s+\/(\s|$)/i,
  /\bgit\b(?:\s+[^\s;&|]+)*\s+push\b.*(--force|-f)\b.*\b(main|master)\b/i,
  /\b(rm\s+-[a-z]*r|remove-item\b|rmdir\b|rd\b).*([\\/]|%USERPROFILE%[\\/]|~[\\/])\.gemini[\\/]?($|[\s"'`;|&])/i,
];

const FORCE_ASK = [
  /\b(rm\s+-[a-z]*r[a-z]*f|remove-item\b.*-recurse.*-force|git\s+reset\s+--hard|git\s+clean\s+-[a-z]*f)/i,
  /\b(git\b(?:\s+[^\s;&|]+)*\s+push|gh\s+pr\s+merge|(?:npm|pnpm|yarn)\s+publish)\b/i,
  /\b(prisma\s+migrate\s+deploy|alembic\s+upgrade|typeorm\s+migration:run|drop\s+table|truncate\s+table)\b/i,
  /(\.env(?:\.(?!example\b|sample\b|template\b)[\w.-]+)?(?=$|[\s"'`;|&])|\bprintenv\b|get-childitem\s+env:|\bcredentials\b|\bid_rsa\b)/i,
];

for (const re of HARD_DENY) {
  if (re.test(cmd)) {
    process.stdout.write(
      JSON.stringify({
        decision: "deny",
        reason: `Blocked catastrophic command matching ${re}`,
      })
    );
    process.exit(0);
  }
}

for (const re of FORCE_ASK) {
  if (re.test(cmd)) {
    process.stdout.write(
      JSON.stringify({
        decision: "force_ask",
        reason:
          "Requires explicit confirmation (destructive delete, DB migration, or secret-sensitive command).",
      })
    );
    process.exit(0);
  }
}

process.stdout.write(JSON.stringify({ decision: "ask" }));
