# Human Futures 2.0

[Explore the dashboard](https://sebastienspiess.ch/hfo/?lang=en) · [Interface guide and data inputs](INTERFACE.md) · [Scientific release 3.3.0](RELEASE-3.3.0.md)

How does the UN population projection for Switzerland compare with three Swiss Federal Statistical Office scenarios? Choose a year, compare countries and examine heat, runoff and crop outcomes under different emissions pathways. The retrospective distinguishes earlier projections, later UN estimates and recorded Swiss population counts.

The ORBIT interface was updated on 24 December 2026. **2.0** identifies the web interface. **3.3.0** identifies the scientific release, including the dry-season correction. Its archived citation and checksum files remain unchanged.

## Try the interface

Use Python 3.10 or newer in a virtual environment. Tests run offline with synthetic observations. The last command explicitly enables the use of published data and artwork on demand.

~~~sh
python -m pip install -r requirements.txt
python -B test_hfo.py
python -B preview_hfo.py --public-data
~~~

Open [the local interface](http://127.0.0.1:8844/hfo/). No account or API key is required. The code runs locally. Country selections trigger read requests to the public website. The [guide](INTERFACE.md) explains how to prepare data independently and describes the limits of the comparison. The public source archive excludes imagery, font binaries, generated country profiles and raw inputs.

## Scientific release 3.3.0

### Can a dry season cross New Year?

Yes. November, December and January form one three-month window. A missing month makes that grid cell unsupported. It must not erase valid neighbouring cells or turn missing runoff into zero.

[Open the related dashboard or methods page](https://sebastienspiess.ch/hfo/)

### Local check · 18 December 2026

From the repository root, use NumPy to check circular windows, missing months, independent cells and valid zero runoff.

~~~sh
python methods/test_seasonal_runoff.py
~~~

### Background map

The source copy starts without a background tile layer. To enable one, configure **window.observatoryTiles.dark** with an authorised dark tile URL template before the map script runs. Use the separate **darkNoLabels** property for the unlabelled map. Keep provider credentials on the server and check the required attribution when changing providers.

Earlier release manifests and citations refer to their dated snapshots. The local check covers the source in this branch.

An independent country-level dashboard for population, heat, runoff, crops and supply context. Observations, projections, model sensitivity and uncertainty are explicitly separated.

[Open HFO](https://sebastienspiess.ch/hfo/) · [Release notes](RELEASE-3.3.0.md)

## Important correction

Version 3.3.0 includes the 8 September 2026 dry-season runoff correction. Earlier dry-season results are superseded. Decoded calendar months and all twelve circular three-month windows replace the faulty time-offset grouping. See the release notes for scope, interpretation and checksum.

## Scope

- UN WPP population estimates and projections.
- CMIP6/CCKP heat exposure and ISIMIP3b runoff/crop ensembles.
- Historical crop evaluation and observed water/food and human-system context.
- AQUASTAT groundwater, JMP drinking-water coverage via WDI, FAOSTAT cereal import dependency and WDI food import-value share.

Groundwater flow is not stored water or a depletion forecast. Drinking-water service coverage does not certify local water quality. Crop response does not predict hunger. Import-value share does not measure food-consumption dependence. Missing data are not zero.

## Source repository versus data archive

This is the **source repository**, not a self-contained copy of the hosted website. Data directories are excluded from Git. `release-metadata/evidence_registry.json` records source provenance and artifact hashes; `release-metadata/release.json` records version, update policy and correction scope. Large original model inputs are not bundled.

The Flask entry point `app.py` serves the new files in `v2/` and the earlier research views in `index.html`. It resolves files relative to its own location. A full installation needs the artifacts in `raw_data/`, a prepared interface bundle, Flask and a WSGI mount at `/hfo/`. Shared `/assets/` navigation and styling belong to the host website and are not bundled here. Existing collector scripts may also require their documented deployment paths and dependencies; installing Flask alone is not sufficient for scientific reprocessing.

`methods/seasonal_runoff.py` provides the circular-window statistic, with a focused unit test. It is **not** the complete spatial aggregation and ensemble-processing pipeline. Original source manifests and processing evidence remain necessary to reproduce country results.

## Updates and rights

Versioned model ensembles change through reviewed releases. The new supply-context snapshot requires source review and is not covered by automatic weekly refresh. See `RELEASE-3.3.0.md`, `RIGHTS.md`, `SOURCES.md` and the evidence registry. MIT applies to original software only; upstream data retain their own terms and attribution.

## Citation

Use `CITATION.cff`. No published Zenodo DOI is currently claimed for this release; the live URL is the citation target until publication is verified.
