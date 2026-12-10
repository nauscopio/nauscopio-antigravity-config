# Base Workflow (Global Antigravity Plugin)

Spec-driven engineering workflow optimized for Antigravity: concise global operating invariants, parallel slice delivery, adversarial review, and a command safety hook.

## What's Included
- **`rules/AGENTS.md`**: Concise, always-on global invariants (verification, stop rules, failure modes, context hygiene, and autonomy guardrails).
- **`skills/spec-delivery/SKILL.md`**: On-demand workflow for `SPEC.md` planning, parallel worktree slicing (`Workspace: "share"`), dependency-ordered integration, and draft PR delivery.
- **`skills/adversarial-review/SKILL.md`**: On-demand fresh-context diff audit against `SPEC.md` with Severity 1–3 scoring (read-only findings by default; apply fixes only when explicitly authorized).
- **`skills/deep-research/SKILL.md`**: Parallel primary-source research workflow with step caps and explicit conflict reporting.
- **`skills/verify-readonly/SKILL.md`**: Strict read-only verification of paths, symbols and real command outputs before release.
- **`hooks.json` + scripts**:
  - `scripts/safety-gate.mjs` (`PreToolUse`): blocks catastrophic pushes/deletes and asks confirmation for destructive commands or secrets.
  - `scripts/inject-lessons.mjs` (`SessionStart`): disabled by default (opt-in only via `NAUSCOPIO_TRUSTED_LESSONS=1`); never elevates repository text to system instructions.
  - `scripts/log-failures.mjs` (`PostToolUse`): disabled by default (opt-in only via `NAUSCOPIO_LOG_FAILURES=1`); rejects symlinks/outside-root paths and logs only `{ at, tool, category }` to `team/failures.jsonl` (never literal command arguments or error payloads; excluded in `.gitignore`).

## Toggling the Safety Hook
Set `"enabled": false` under `autonomy-safety-gate` in `hooks.json` if you want to disable command gating while keeping rules and skills active.

## Recommended Antigravity Slash Commands
- `/grill-me` — sharpen ambiguous requirements before writing `SPEC.md`
- `/plan` — draft `SPEC.md` and `DECISIONS.md`
- `/goal` — iterate until the test suite passes with a new covering test
- `/teamwork` — coordinate multi-slice parallel work
- `/compact` — trim context between workflow phases
- `/learn` — persist repo-specific conventions
