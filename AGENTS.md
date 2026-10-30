# Repository guidance

## Purpose and implementation

- This repository implements the `LCRefState` ESPEI reference-state plugin for
  fitted unary endmembers. Read `README.md` and the companion librecalphad
  `docs/unary-reference-state-export.md` before changing export behavior.
- `setup.py` registers `LCRefState = refstate` in `espei.reference_states`.
  `refstate.py` reads `LCRefstates.json` and `LCSERparams.json` at import time,
  and uses librecalphad's `create_espei_custom_refstate_stable` to build Gibbs
  expressions. This repository and librecalphad must be validated together.
- Use bare element keys for stable models, `ELEMENT-PHASE` keys for phase models,
  and a `GHSER` symbol alias for the stable phase. Native `THETA`, `BMAGN`,
  `TC`/`NT`, and `GD` parameters are exported separately into the database by
  librecalphad. Do not add those full Gibbs contributions again without an
  explicit plan to avoid double counting.
- SER metadata is not an automatic energy-offset correction. Establish the
  reference convention before updating `phase`, `mass`, `H298`, or `S298`.
- Use a fresh Python generation process after approved registry changes.
  `reload(espei)` alone does not refresh the plugin. Inspect the seed database
  for existing symbols, unary `G` parameters, and SER entries that ESPEI preserves.
- Verify fitted Cp against generated pycalphad Cp, including XML round-trip and
  branch boundaries. Do not assume the existing magnetic and melt/two-state
  export limitations are resolved by plugin registration.

## Scope, validation, and commits

- Treat registry JSON edits as assessment changes requiring explicit approval;
  do not refit, regenerate, or adjust parameters as a side effect of documentation
  or code review. Preserve unrelated and pre-existing work in both repositories.
- Keep trial outputs separate from source inputs. Do not commit generated
  assessment data, plots, or databases unless explicitly requested.
- Use portable example paths, not machine-specific home directories. The current
  development workflow requires an editable checkout; JSON wheel packaging is
  not declared by `setup.py`.
- For documentation changes, check diffs, links, and documented read-only
  discovery examples. For implementation changes, add deterministic isolated
  tests and run relevant librecalphad focused tests and its full suite.
- Before completion, inspect status/diffs/recent history and commit only the
  requested change in this repository. Report any validation or commit blocker.
