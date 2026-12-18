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

## Triage & Refutation (Before Any Fix)
Treat every finding and severity label as a **claim to test**, not an automatic order:
- **Refute first:** Verify the real code, preconditions, and trigger frequency before editing. An unnecessary fix is itself a defect.
- **One-sentence harm check:** State in one plain sentence what actually fails for a real user or caller. Reject findings combining a real mechanism with speculative harm.
- **Severity floor & blocking rule:** Severe harm (data loss, secret leak, security bypass) is never Sev 3 regardless of trigger rarity. Block on any **introduced** Sev 1–2 finding or any Sev 1 finding regardless of age; document refuted or deferred items with concrete code evidence.

## Fix Loop (Hard Cap: 3 Rounds — Only When Authorized)
0. **Read-only by default:** Do not edit files unless the user explicitly authorized fixing findings on the target workspace/branch.
1. Fix **blocking findings only** (`introduced Sev 1–2` and any `Sev 1` regardless of age); document pre-existing `Sev 2` as deferred and avoid churn on `Sev 3` unless trivial and zero-risk.
2. For each blocking finding:
   - Write a **failing test first** that reproduces the issue.
   - Apply the minimal fix.
   - Re-run the test suite to confirm the new test passes with no regressions.
3. Re-audit the updated diff.
4. **Stop rule:** Maximum **3 review rounds**. If blocking findings remain after round 3, **stop and report failure** with the unresolved findings—do not open a PR or claim success.
