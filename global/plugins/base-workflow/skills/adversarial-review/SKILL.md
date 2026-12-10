---
name: adversarial-review
description: >-
  Adversarial code review workflow auditing a combined git diff against SPEC.md
  with severity scoring and a capped failing-test-first fix loop. Use before
  opening a PR, after merging slices, or when the user asks for a strict code
  review.
---

# Adversarial Diff Review

## Core Principles
- **Fresh context:** Delegate the audit to a read-only subagent that has NOT seen the builder's summary or reasoning.
- **Source of truth:** Audit the actual combined `git diff` against `SPEC.md` (and `DECISIONS.md`), never against the builder's summary.

## Finding Format
Report numbered findings only. Every finding must include:
1. **Severity:** `1` (critical bug / data loss / security), `2` (spec mismatch / broken edge case / missing test), or `3` (minor / nit).
2. **Location:** `file:line`.
3. **Repro:** concrete input, call path, or failing scenario.
4. **Expected:** required behavior per `SPEC.md`.
5. **Actual:** observed behavior in the diff.

If no Severity 1–2 findings exist, output `PASS (0 Sev 1-2 findings)`.

## Fix Loop (Hard Cap: 3 Rounds — Only When Authorized)
0. **Read-only by default:** Do not edit files unless the user explicitly authorized fixing findings on the target workspace/branch.
1. Fix **Severity 1 and 2 only** (avoid churn on Severity 3 unless trivial and zero-risk).
2. For each Sev 1–2 finding:
   - Write a **failing test first** that reproduces the issue.
   - Apply the minimal fix.
   - Re-run the test suite to confirm the new test passes with no regressions.
3. Re-audit the updated diff.
4. **Stop rule:** Maximum **3 review rounds**. If Sev 1–2 findings remain after round 3, **stop and report failure** with the unresolved findings—do not open a PR or claim success.
