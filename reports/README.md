# Verification report archive

- `v2/` — current report (extended envelope x ≤ 150, branch-tagged statuses,
  scenario coverage matrix, SHA-256 corpus provenance). Auto-synced from the
  top-level `report.html` / `verification_report.md` on every
  `harness.compare` run — never edit by hand, it cannot go stale.
- `v1/` — pre-review report (x ≤ 50 envelope), frozen on purpose as a
  historical snapshot of the pre-review-fixes state.

Regenerate the live report anytime with `./verify.sh`.
