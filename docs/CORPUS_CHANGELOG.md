# Corpus changelog

Tracks changes to the fixture corpus (`fixtures/`) and its provenance. Fixture
*bytes* and hashes are the audit trail — see `fixtures/manifest.json`'s
`sha256` block. This file records *why* the manifest looks the way it does
across repository revisions, independent of the repo's own release history
(`docs/CHANGELOG.md`).

## Layout revision — 2026-07-21

Repository reorganized for a clean first impression (moved
`generate_fixtures.m`, `run_reference.m`, `matlab_src/`, and the `verify/`
package under `harness/`; moved methodology docs under `docs/`). **The
`fixtures/` directory itself did not move, and no fixture file was opened,
regenerated, or re-encoded.**

- `fixtures/manifest.json` — byte-identical. Same SHA-256 for all three
  `.mat` files as before the reorganization:
  - `inputs_mie.mat` — `140c68a815560956fae2929e155571b7adf3eade23e14ba315a2a512f2066b8f`
  - `inputs_mie_abcd.mat` — `1e034284d890304bacb8eac4f3339a4e460c4a06882bcbe92f299c5fdab2e8d5`
  - `inputs_getMieScatter.mat` — `ae58420ef433966254d0a0a893555e84c8d06011e39f429dd245956f8bf8d4d0`
- Seed (`20260707`), ranges, and fixture counts (243 / 242 / 229) — unchanged.
- This is a **layout-only** revision: no corpus version bump, because no
  fixture byte changed. If a future entry changes an actual `.mat` file, that
  entry must bump a corpus version and explain what changed and why.
