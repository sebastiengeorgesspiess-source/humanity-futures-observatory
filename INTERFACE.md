# Human Futures 2.0 · ORBIT interface

[Live dashboard](https://sebastienspiess.ch/hfo/) · [English](https://sebastienspiess.ch/hfo/?lang=en) · [Research views](https://sebastienspiess.ch/hfo/?classic=1)

The 24 December 2026 interface update adds a country selector, a comparison country and a timeline from 1950 to 2100. Choose a country on the globe or use the keyboard-accessible list. The default view opens Switzerland in 2050. The URL records only changes to the defaults. The original research views, evidence register and exports remain available on the host site.

## Reading the projections

- UN World Population Prospects 2024 gives annual population on 1 January for 237 countries and territories. Estimates end in 2023. Projections start in 2024. Prediction intervals for 2025–2100 are included for twelve areas. A missing interval does not imply certainty.
- The Swiss Federal Statistical Office (FSO, BFS) provides three scenarios for 2025–2055. They have different assumptions and population definitions from the UN series. They carry no probability weights.
- The Swiss retrospective compares selected annual closing populations with STATPOP. The international comparison instead uses the July populations in two UN editions, pairing 2019 projections with 2024 estimates in 233 comparable areas for 2020–2023. It does not measure error against a census.
- Heat, flow and crop indicators describe multi-year periods. Changing an emissions pathway changes those indicators independently of the demographic projection. Missing data remain missing. The 10th and 90th percentiles describe the model ensemble.
- The globe draws approximate country boundaries. Night lights are a geographic backdrop. They do not represent future development.

## Local preview

Use Python 3.10 or newer with Flask 3. For the published assets, the system must have a current CA certificate bundle. Minimal container images may need the ca-certificates package. In an isolated environment, from this directory, run

~~~sh
python -m pip install "Flask>=3,<4"
python -B test_hfo.py
python -B preview_hfo.py --public-data
~~~

Open [the preview](http://127.0.0.1:8844/hfo/). HTML, CSS and JavaScript run from this checkout. With explicit opt-in, the preview reads missing dashboard data, font and images from the published site on demand. It caches them only in memory. This needs an internet connection and the selected country codes are visible in requests to the site. More analyses and evidence open on the live website. A full bundle works offline with `python -B preview_hfo.py` for the main interface.

The main Flask app serves the project root and expects the host to mount it under `/hfo/`. The research views use the full scientific archive. The old API and collectors have separate dependencies. The preview does not run a production server, rebuild climate ensembles or schedule data collection.

## Rebuild the reviewed profile data

Use three separate folders. The builder needs Python's standard library and the exact input editions listed below. Run without Python optimisation so validation is enabled.

~~~sh
python build_profiles.py RAW_DATA ADDITIONAL_INPUTS OUTPUT
python verify_profiles.py OUTPUT RAW_DATA
~~~

Use a fresh empty output folder. Compare the results before copying them into a local `v2/` folder. The builder writes country profiles, a catalogue, generalised geometry and the Swiss series. It does not replace the frontend or download images.

| Folder | File | Source or selection |
| --- | --- | --- |
| RAW_DATA | `WPP2024_Demographic_Indicators_Medium.csv.gz` | [UN Population Division](https://population.un.org/wpp/) medium variant |
| RAW_DATA | `un_population_uncertainty.json` | 12-area uncertainty extract from WPP 2024 |
| RAW_DATA | `countries.geojson` | [Natural Earth](https://www.naturalearthdata.com/) country polygons, 1:110m |
| RAW_DATA | `cckp_cmip6_hd35.json` | [World Bank CCKP](https://climateknowledgeportal.worldbank.org/) annual days of maximum temperature at least 35 °C, 20 December 2026 snapshot |
| RAW_DATA | `isimip3b_country_ensemble.json` | HFO country summaries from [ISIMIP3b water](https://doi.org/10.48364/ISIMIP.230418.10) and [agriculture](https://doi.org/10.48364/ISIMIP.723340.2) |
| ADDITIONAL_INPUTS | `old19.csv` | WPP 2019 total population by sex, medium. The builder checks the hash of the [archived copy used here](https://github.com/Suchisrit/dataviz-for-mental-health/blob/master/WPP2019_TotalPopulationBySex.csv) and three 2020 totals against the [UN tables](https://population.un.org/wpp/assets/Files/WPP2019_Volume-I_Comprehensive-Tables.pdf). |
| ADDITIONAL_INPUTS | `scenarios.json` | [BFS scenarios](https://www.pxweb.bfs.admin.ch/pxweb/de/px-x-0104000000_101/px-x-0104000000_101/px-x-0104000000_101.px/) in German JSON-stat2. Select codes 0, 1, 2 for scenarios, 0 for nationality, sex and age, years 2024–2055 and measure codes 0, 1, 2, 3, 4, 6. |
| ADDITIONAL_INPUTS | `observed.json` | [BFS STATPOP](https://www.pxweb.bfs.admin.ch/pxweb/de/px-x-0102020000_101/px-x-0102020000_101/px-x-0102020000_101.px/) in German JSON-stat2. Select years 2000–2025, code 0 for Switzerland, nationality and sex, component codes 0 and 14. |

The 2020 Swiss reference totals come from [FSO 2020, table TA1](https://dam-api.bfs.admin.ch/hub/api/dam/assets/14963221/master#page=72). The [2025 tables](https://dam-api.bfs.admin.ch/hub/api/dam/assets/34687099/master#page=33) provide the later scenarios. See the [NASA Earth Observatory](https://science.nasa.gov/earth/earth-observatory/earth-at-night/) for the night-light imagery. Original source terms apply separately to data, images, branding and typefaces.

The live service reads the updated CCKP file when it changes. If that file is unavailable or unreadable, the service can display the dated snapshot. The Swiss and UN editions and the ISIMIP ensembles are versioned inputs. Updating those editions requires renewed checks. The builder deliberately checks known reference numbers for this edition.
