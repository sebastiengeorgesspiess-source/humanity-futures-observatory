# Humanity Futures Observatory 3.3.0

Released on 8 September 2026. Live application: https://sebastienspiess.ch/hfo/

## Data correction — dry-season runoff (3.2.1, included here)

The previous implementation grouped numeric time offsets modulo twelve rather than decoded calendar months, and omitted three-month windows crossing December. The corrected calculation uses decoded calendar months and all twelve circular three-month windows. It supersedes the earlier dry-season runoff results: 2,064 country/scenario/horizon summaries changed. All 36 original water inputs were checked against their pinned checksums before recalculation.

The reference period is 1995–2014. Future water windows are 2021–2040, 2041–2060, 2061–2080 and 2081–2100. Each grid cell uses its own driest three-month mean runoff rate. This is not a shared national dry season, a groundwater estimate or the volume available for drinking. Very small reference runoff can produce large percentage changes. Other model results were not changed by this correction.

Corrected `isimip3b_country_ensemble.json` SHA-256:
`abd2d6df1e3afa665a86b14485ef79963030cf5c82e59d8923a3878c63faa8d7`

## Added observations and supply context

Six indicators across 219 countries/territories, with indicator-specific coverage:

- AQUASTAT renewable groundwater: long-term annual flow, not storage, depletion or safe pumping capacity.
- AQUASTAT groundwater withdrawal: source estimates and imputation flags retained.
- WHO/UNICEF JMP via World Bank WDI: safely managed and at least basic drinking-water services. These nested categories must not be added together.
- FAOSTAT cereal import dependency: net imports divided by production plus imports minus exports, multiplied by 100. Three-year reporting periods retained; negative values indicate net exporters.
- WDI food import-value share: food imports as a share of merchandise imports, not dependence on imports for food consumption.

These are reviewed historical snapshots, not forecasts or automatic weekly updates. Missing observations remain missing; HFO adds no interpolation. Published metadata retains source URLs, hashes, reporting periods and flags. Provider licences remain applicable and are not replaced by the software MIT licence.

## Interpretation and interface

- Per-module source and interpretation guides; separate observed, projected and sensitivity views.
- Adjustable exploratory heat/runoff thresholds with matching CSV exports and shareable state.
- Heat and runoff windows explicitly distinguished; their one-year offset is not hidden. Shared climate inputs are not independent evidence.
- Historical crop evaluation is not presented as validation of the separate CO2-sensitivity view.
- Country downloads follow the active country; irrelevant future controls are disabled for historical supply context.
- Responsive controls and restored local view navigation.

## Verification and limitations

Release checks included syntax validation, 36 concurrence export variants (6,084 classified rows), invalid-parameter rejection, country downloads, source flags and missingness, and desktop/mobile interactions. These checks do not establish exhaustive scientific validation, local drinking-water safety, groundwater-depletion forecasts or all-food consumption dependency.

## Reuse and archive status

This GitHub repository distributes source code and release documentation, not the complete live dataset. `release-metadata/` records the public release and evidence registry. The deployment source retains its existing service root and shared website asset dependencies; see the README before attempting a local run. No external DOI is claimed for 3.3.0 until a Zenodo deposit has actually been published.
