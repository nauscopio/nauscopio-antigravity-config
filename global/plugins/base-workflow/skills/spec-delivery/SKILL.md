---
name: spec-delivery
description: >-
  End-to-end delivery workflow for non-trivial features, refactors, or multi-file
  fixes. Use when the user asks to plan, implement, parallelize slices, integrate,
  or ship a feature with SPEC.md, DECISIONS.md, and a draft PR.
---

# Spec-Driven Delivery Workflow

Follow these phases in order. Do not skip verification or start unapproved implementation.

## Phase 1: Plan (`SPEC.md`)
1. Inspect relevant codebase areas in parallel and discover the project's test and lint commands.
2. Write or update `SPEC.md` only when authorized and able to write that file. Otherwise deliver the plan through the authorized channel and stop at planning if that is the scope. Include the following in either case:
   - **Goal:** measurable outcome.
   - **Files touched:** grouped by logical area.
   - **Ranked risks:** highest impact first.
   - **Test plan:** unit/integration cases and exact verification commands.
   - **Non-goals:** explicitly what will NOT be changed.
3. Ask only essential blocking questions with recommended defaults. Reuse authorization already granted for the same scope; do not infer permission to publish, alter shared originals, or expand scope.

## Phase 2: Slice & Parallel Execution
1. Split `SPEC.md` into slices that touch **disjoint files**.
2. For multiple independent slices, delegate each slice to a subagent using the workspace mechanism actually available. A shared workspace or worktree is not proof of isolation; verify effective permissions and exclusive file ownership. Use this brief:
   - `GOAL`: one sentence.
   - `CONTEXT`: exact files + relevant `SPEC.md` section.
   - `DONE WHEN`: relevant acceptance tests pass, and a regression test covers a reproducible defect when feasible.
   - `DO NOT`: off-limits files, commands, or refactors outside scope.
   - `RETURN`: files changed, raw test output, and open doubts.
3. For a single-slice change, execute directly without spawning unnecessary subagents.

## Phase 3: Integration
1. Integrate slices in dependency order; use a branch only within authorized scope.
2. Run affected tests after each integration; run the essential suite at coherent checkpoints. Resolve conflicts before continuing.

## Phase 4: Adversarial Review
- Activate the `adversarial-review` skill to audit the combined `git diff` against `SPEC.md`.

## Phase 5: Docs & Draft PR
1. Only after review passes, update `README`, `CHANGELOG` (3-line entry), and UI strings last on the final diff—written in clear, plain high-school (*bachillerato*) prose without jargon or fluff.
2. Run the full test suite and linter one final time.
3. Commit locally only if authorized. Reuse explicit permission for the destination and action; otherwise request it before push or opening a draft PR. If a PR is authorized, include:
   - Summary linked to `SPEC.md`
   - Raw passing test summary
   - 3-line changelog entry
   - Any decisions logged in `DECISIONS.md`
