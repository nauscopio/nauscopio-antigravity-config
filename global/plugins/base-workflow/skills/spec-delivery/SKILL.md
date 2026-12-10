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
2. Write or update `SPEC.md` with:
   - **Goal:** measurable outcome.
   - **Files touched:** grouped by logical area.
   - **Ranked risks:** highest impact first.
   - **Test plan:** unit/integration cases and exact verification commands.
   - **Non-goals:** explicitly what will NOT be changed.
3. Ask **at most 3 blocking questions**, each with a recommended default. Stop and wait for user approval before editing production code.

## Phase 2: Slice & Parallel Execution
1. Split `SPEC.md` into slices that touch **disjoint files**.
2. For multiple independent slices, delegate each slice to a subagent with `Workspace: "share"` (isolated worktree) using this brief:
   - `GOAL`: one sentence.
   - `CONTEXT`: exact files + relevant `SPEC.md` section.
   - `DONE WHEN`: project test suite passes AND a new test covers the change.
   - `DO NOT`: off-limits files, commands, or refactors outside scope.
   - `RETURN`: files changed, raw test output, and open doubts.
3. For a single-slice change, execute directly without spawning unnecessary subagents.

## Phase 3: Integration
1. Merge slices into one integration branch in dependency order.
2. Run the full test suite and linter after **each** merge; resolve conflicts immediately before merging the next slice.

## Phase 4: Adversarial Review
- Activate the `adversarial-review` skill to audit the combined `git diff` against `SPEC.md`.

## Phase 5: Docs & Draft PR
1. Only after review passes, update `README`, `CHANGELOG` (3-line entry), and UI strings last on the final diff—written in clear, plain high-school (*bachillerato*) prose without jargon or fluff.
2. Run the full test suite and linter one final time.
3. Commit cleanly locally. Ask for explicit user confirmation specifying the target branch and remote before running `git push` or opening a **draft PR** containing:
   - Summary linked to `SPEC.md`
   - Raw passing test summary
   - 3-line changelog entry
   - Any decisions logged in `DECISIONS.md`
