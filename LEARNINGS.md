# Learnings: mapwright

Research: [RESEARCH.md](RESEARCH.md).

Procedural lessons for [skills/mapwright/SKILL.md](skills/mapwright/SKILL.md). Changes are logged in [CHANGELOG.md](CHANGELOG.md); test runs in [TESTS.md](TESTS.md). Trigger and Hypothesis are required.

## Active

### L-077 · 2026-12-22 · `no-answer-needs-a-rival`: check "it cannot be done" against random tries before a command says so
- Trigger: a command is about to tell the person that a wish is impossible, because the solver behind it did not meet it.
- Hypothesis: least squares aims at values, while the wish was a yes or no, so it misses answers that exist.
- Rule: before the message ships, run 1,000 or more random answers through the same score. If they beat the solver, fix the solver. Say "cannot" only for what is proved, and "none was found" for the rest.
- Evidence: plate motions for drawn boundaries: random tries beat least squares on 10 of 12 worlds, by up to 32 points. T-20261222-28
- Scope: skill

## Archived

Folded 2026-11-16 (C-20261116-3) into [LEARNINGS-ARCHIVE.md](LEARNINGS-ARCHIVE.md): entries now enforced by a test or by code, closed fixes, and merged duplicates.
