# Base Workflow (Global Antigravity Plugin)

Spec-driven engineering workflow optimized for Antigravity: concise global operating invariants, parallel slice delivery, adversarial review, and a command safety hook.

## What's Included
- **`rules/AGENTS.md`**: Concise, always-on global invariants (verification, stop rules, failure modes, context hygiene, and autonomy guardrails).
- **`skills/spec-delivery/SKILL.md`**: On-demand workflow for `SPEC.md` planning, parallel worktree slicing (`Workspace: "share"`), dependency-ordered integration, and draft PR delivery.
- **`skills/adversarial-review/SKILL.md`**: On-demand fresh-context diff audit against `SPEC.md` with Severity 1–3 scoring and a 3-round failing-test-first fix cap.
- **`hooks.json` + `scripts/safety-gate.mjs`**: Active `PreToolUse` command guardrail blocking catastrophic pushes/deletes and requiring confirmation for destructive commands, DB migrations, or secrets.

## Toggling the Safety Hook
Set `"enabled": false` under `autonomy-safety-gate` in `hooks.json` if you want to disable command gating while keeping rules and skills active.

## Recommended Antigravity Slash Commands
- `/grill-me` — sharpen ambiguous requirements before writing `SPEC.md`
- `/plan` — draft `SPEC.md` and `DECISIONS.md`
- `/goal` — iterate until the test suite passes with a new covering test
- `/teamwork` — coordinate multi-slice parallel work
- `/compact` — trim context between workflow phases
- `/learn` — persist repo-specific conventions
