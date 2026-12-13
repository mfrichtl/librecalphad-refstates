# LCRefState: fitted unary reference states for ESPEI

This repository implements the unary reference-state plugin used by
[librecalphad](https://github.com/mfrichtl/librecalphad). Its registered ESPEI
reference-state name is **`LCRefState`**. It supplies Gibbs reference expressions
and SER metadata; it does not fit experimental Cp or export all native pycalphad
parameters by itself.

The detailed cross-repository workflow and known limitations are documented in
librecalphad's [unary reference-state export guide](https://github.com/mfrichtl/librecalphad/blob/main/docs/unary-reference-state-export.md)
(locally, `docs/unary-reference-state-export.md` in that checkout).

## Installation

Install librecalphad and its dependencies, including ESPEI and pycalphad, in the
same Python environment. Then install this checkout in editable mode:

```sh
python -m pip install -e /path/to/librecalphad-refstates
```

`setup.py` registers the `espei.reference_states` entry point
`LCRefState = refstate`. The current package definition does not declare the JSON
files as wheel resources. Use the editable source checkout for this workflow;
do not assume a non-editable installation contains the registry files.

`refstate.py` reads JSON beside the installed module, not from the working
directory. Verify the installed module points at the intended checkout before
editing assessment data.

## Files and dictionary contract

| File | Role |
|---|---|
| `refstate.py` | Loads JSON and constructs ESPEI's three reference dictionaries at import time. |
| `LCRefstates.json` | Approved fitted-model dictionaries and stable-phase symbol aliases. |
| `LCSERparams.json` | Reference metadata by element: `phase`, `mass`, `H298`, `S298`. |
| `setup.py` | Registers the ESPEI plugin entry point. |

`refstate.py` calls
`libreCalphad.models.energy.create_espei_custom_refstate_stable` for the usual
stable and phase-specific model dictionaries. It creates:

- `LCRefStateStable[element]`: the stable-element Gibbs reference expression.
- `LCRefState[(element, phase)]`: the phase's unary reference expression.
- `LCRefStateSER[element]`: the SER metadata.

For an Fe assessment, map the reviewed BCC model to the bare `FE` key and set
`FE-BCC_A2` to the string `"GHSERFE"`. Other reviewed phase models go under
`FE-FCC_A1`, `FE-LIQUID`, or `FE-GAS`, as needed. Only exported phases should be
assumed available; registration alone does not guarantee coverage.

Do not copy librecalphad's nested `_fitted_params.json` directly into this file:
its `FE -> phase -> model` layout differs from this plugin's registry. A phase
model dictionary defines the reference expression assigned to that phase; it is
not implicitly a difference from the stable phase plus an automatically added
`GHSERFE` term.

The existing `upsert_custom_refstate_json` helper in librecalphad writes a stable
element entry when `phase=None`, or an `ELEMENT-PHASE` entry when a phase is given.
It does not create the stable-phase alias or export native model parameters.

## Coordinated export, not duplicate Gibbs terms

The plugin supplies the non-native Gibbs terms assembled by librecalphad, such
as integrated symbolic Cp, energy offsets, and the melt correction. Native
`THETA=ln(theta)`, `BMAGN`, `TC`/`NT`, and `GD` parameters must also be supplied in
the seed database through librecalphad's native exporter. Do not add full
Einstein, magnetic, or two-state Gibbs terms to the plugin while leaving the
same native contributions active.

### Complete occupied Gibbs functions

The installed vacancy-enabled Fe solids use a standalone `gibbs_intervals`
block under `FE` and `FE-FCC_A1`. Each row has `lower` and `upper` in kelvin
and an `expression` in J/mol Fe, using the same temperature-only expression
syntax as an LC-steels XML interval. The finite intervals must be increasing
and adjacent. They include the lower endpoint and exclude the upper endpoint;
the raw reference expression returns zero outside its intervals.

These expressions already contain Einstein, magnetic, melt-region, and (for
FCC) two-state Gibbs contributions. Keep `FE-BCC_A2: "GHSERFE"` and generate
with a seed that has the approved vacancy constituents and parameters but no
active native solid Fe terms already included in the expressions. The
empty-lattice and Fe–vacancy interaction parameters belong in that seed;
the plugin supplies only the occupied reference.

### Liquid and gas reference states

For LC-steels `C-LIQUID`, the `HM` entry is the unchanged constant from
He–Selleby (2022), Table 4, not an additional offset fitted against graphite.
The matching database holds the Einstein `THETA` and two-state `GD` terms;
the latter is not repeated in the registry.

For LC-steels, the `C-GAS` and `FE-GAS` entries both use a fixed
`monatomic_partition` and calibrated `HM`/`SM` offsets. They generate
`GGASC` and `GGASFE` through LibreCalphad revision `78c14e0` or later.
The Fe entry uses 846 Nave Fe I levels at 843 distinct energies. The
vacancy-enabled Gibbs installation applies the same affine shift to Fe liquid
and gas, preserving the JANAF boiling anchors.
The installed GAS phase needs no native `GD` or `THETA` for either
endmember. See the
[LC-steels Fe assessment](https://github.com/mfrichtl/librecalphad-databases/tree/main/librecalphad_databases/LC-steels_validation/FE)
for the reference convention and installation checks.

For Al, the bare `AL` entry supplies the occupied FCC Gibbs intervals
and `AL-FCC_A1` aliases `GHSERAL`. `AL-LIQUID` supplies the electronic
and affine terms for CEF generation; generate with native `THETA=ln(254)`
and `GD=13398-8.3145*T-0.16597*T*ln(T)`. When using the installed
LC-steels SUBG liquid, its `MQMG` already contains the complete pure-Al
energy, including these two native contributions. `AL-GAS` uses the
114 neutral Al I levels (combining degeneracies at coincident energies),
the 1-bar monatomic normalization, and the CODATA atomization anchor.
The Al SER enthalpy is the FCC 0-to-298.15 K increment; the Gibbs
expression itself sets FCC enthalpy to zero at 298.15 K. See the
[Al installation review](https://github.com/mfrichtl/librecalphad-databases/tree/main/librecalphad_databases/LC-steels_validation/AL#installed-aluminum)
for equations, source provenance, and the replay command.

Fitting flags, bounds, optimizer indices, cached `variable_values`, and fit
diagnostics are not independent thermodynamic terms. Use named coefficient
values to construct expressions and retain metadata only for provenance.
`LCSERparams.json` is separate reference metadata, not a substitute for applying
or calibrating a Gibbs energy offset.

Current limitations still require incremental implementation and validation:

- Fitted magnetic `p` is skipped by the native exporter; changing a shared
  phase-wide hint can affect other endmembers.
- The installed pycalphad 0.11.2 magnetic expression is not identical to the Cp fitter.
- Native two-state Cp is not removed above melting as the fitter requires.
- Gas constants and magnetic energy-reference conventions must be reconciled.
- Numerical Debye database export remains unsupported and explicitly rejected.

Plugin discovery is not proof that these issues are fixed or a fit is accepted.

## ESPEI generation and refresh

After review and explicit approval, update the relevant registry entries and
native seed parameters together. Configure ESPEI with:

```yaml
generate_parameters:
  ref_state: LCRefState
  excess_model: linear
```

This is a configuration fragment, not a complete ESPEI input. The bundled
`espei-example/gen_Ag-Al.yaml` is a historical template using a different
reference-state name; it is not a ready-to-run LC-steels export example.

Start generation in a **fresh Python process after writing the registry**.
`reload(espei)` does not reload this module's JSON or rebind its dictionaries in
`espei.refdata`. A generated database is not updated merely by refreshing imports.

Also inspect the seed database. In ESPEI 0.9.1, existing `GHSER` symbols, unary
`G` parameters, SER rows, and phase definitions can be retained instead of the
new plugin data. Missing SER data may fall back to SGTE91. Use a reviewed,
disposable seed with the necessary native parameters and phase hints; do not
blindly reuse or overwrite a production assessment to force an update.

Save trial output separately, compare fitted and pycalphad Cp (including branch
boundaries and XML save/reload), and then check G/H/S reference conventions.
Only promote reviewed outputs. Record revisions of both repositories and the
ESPEI/pycalphad versions because this plugin depends on librecalphad's Gibbs
builder as well as on these JSON files.

## Read-only discovery check

Run this in a fresh process in the intended environment:

```python
from importlib.metadata import entry_points
import espei.refdata

plugins = [ep for ep in entry_points(group="espei.reference_states")
           if ep.name == "LCRefState"]
assert len(plugins) == 1, "Expected exactly one LCRefState plugin"
plugin = plugins[0].load()
for name in ("LCRefState", "LCRefStateStable", "LCRefStateSER"):
    assert getattr(espei.refdata, name) is getattr(plugin, name)
print("Plugin source:", plugin.__file__)
print("Stable elements:", sorted(plugin.LCRefStateStable))
print("Unary phases:", sorted(plugin.LCRefState))
```

This checks discovery and dictionary bindings only. It does not modify the JSON
files, generate a database, or establish thermodynamic agreement.
