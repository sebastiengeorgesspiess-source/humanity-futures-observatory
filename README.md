# Humanity Futures Observatory 3.2.0

Humanity Futures Observatory (HFO) is an independent scientific dashboard that keeps observations, model projections and uncertainty explicitly separate. It combines demographic, climate, water, food-system, environmental and societal evidence at country level.

Live application: https://sebastienspiess.ch/hfo/

## Scientific scope

- UN World Population Prospects 2024 estimates and probabilistic projections
- CMIP6 heat-exposure climatologies from the World Bank Climate Change Knowledge Portal
- ISIMIP3b multi-model water projections for SSP1-2.6, SSP3-7.0 and SSP5-8.5
- ISIMIP3b crop-yield responses for maize, rice, soybean and wheat, separated by irrigated and rainfed regimes
- Historical crop-model evaluation against FAOSTAT
- Observed water stress, food-system, environmental and human-system indicators
- INFORM and ND-GAIN contextual risk indicators

Projection changes use 1995–2014 as the reference period and report 2030, 2050, 2070 and 2100 windows. Ensemble summaries retain P10, median, P90 and member count. Crop response is not a forecast of hunger or food security; composite views support hypothesis generation and do not establish causality.

## Reproducibility and integrity

`raw_data/evidence_registry.json` documents publisher, dataset version, source or DOI, licence, access date, coverage, resolution, unit, transformations, missingness, update cadence and artifact SHA-256.

`raw_data/science/isimip_manifest.json` identifies 684 versioned ISIMIP inputs and their source checksums. Its canonical checksum is calculated from sorted compact JSON after omitting the self-referential `manifest_sha256` field.

`raw_data/science/scientific_audit.json` records the release audit. It verifies quantile ordering, ensemble size, cross-file manifest integrity and every bundled artifact referenced by the evidence registry. Source-coverage gaps remain null and are never interpolated.

## Bundled data

This archival package includes the compact derived ISIMIP ensemble, input manifest and validation artifacts required to inspect the Water and Food modules. Large mutable provider datasets and Natural Earth geometry used by the live service are not duplicated in this software archive; their provenance and hashes remain documented in the Evidence Registry.

## Running the archived application

The Flask backend uses `/var/www/worldmonitor/hfo` as its deployment root. For another environment, change `BASE_DIR` in `app.py`, provide the remaining artifacts listed in the Evidence Registry, install Flask, and run the application through a production WSGI server.

## Licence

Original source code is released under the MIT License. Third-party datasets and geographic material retain their own licences and attribution requirements; see `RIGHTS.md` and `SOURCES.md`.

## Citation

Use the citation in `CITATION.cff`. A version DOI will be added to the live release metadata after the Zenodo record is published.
