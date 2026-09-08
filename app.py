from flask import Flask, Response, jsonify, send_from_directory, abort, request
from pathlib import Path
import csv
import io
import json

app = Flask(__name__)
BASE_DIR = Path('/var/www/worldmonitor/hfo')
POP_FILE = BASE_DIR / 'raw_data/un_wpp/un_real_population.json'
UNCERTAINTY_FILE = BASE_DIR / 'raw_data/un_wpp/un_population_uncertainty.json'
HEAT_FILE = BASE_DIR / 'raw_data/climate/cckp_cmip6_hd35.json'
OBSERVED_FILE = BASE_DIR / 'raw_data/observed/water_food_observed.json'
SYSTEMS_FILE = BASE_DIR / 'raw_data/observed/human_systems.json'
COMPOUND_FILE = BASE_DIR / 'raw_data/compound/compound_risk_2026.json'
SCIENCE_FILE = BASE_DIR / 'raw_data/science/isimip3b_country_ensemble.json'
REGISTRY_FILE = BASE_DIR / 'raw_data/evidence_registry.json'
VALIDATION_FILE = BASE_DIR / 'raw_data/science/crop_historical_validation.json'
WATER_VALIDATION_FILE = BASE_DIR / 'raw_data/science/water_historical_validation.json'
RELEASE_FILE = BASE_DIR / 'raw_data/release.json'
SUPPLY_FILE = BASE_DIR / 'raw_data/observed/supply_context.json'


@app.get('/')
def index():
    return send_from_directory(BASE_DIR, 'index.html')


@app.get('/raw_data/compound/countries.geojson')
def compound_geography():
    return send_from_directory(BASE_DIR / 'raw_data/compound', 'countries.geojson')


@app.get('/api/data')
def data():
    with POP_FILE.open(encoding='utf-8') as handle:
        population = json.load(handle)
    population['metadata'].update({
        'source_url': 'https://population.un.org/wpp/',
        'methodology_url': 'https://www.un.org/development/desa/pd/content/world-population-prospects-2024-methodology-report',
        'license': 'CC BY 3.0 IGO',
        'unit': 'million persons',
        'estimate_period': '1950-2023',
        'projection_period': '2024-2100',
        'projection_variant': 'Medium',
        'uncertainty_note': 'Probabilistic 80% and 95% prediction intervals are displayed for 2025-2100.'
    })
    with UNCERTAINTY_FILE.open(encoding='utf-8') as handle:
        uncertainty = json.load(handle)
    with HEAT_FILE.open(encoding='utf-8') as handle:
        heat = json.load(handle)
    with OBSERVED_FILE.open(encoding='utf-8') as handle:
        observed = json.load(handle)
    with SYSTEMS_FILE.open(encoding='utf-8') as handle:
        systems = json.load(handle)
    with COMPOUND_FILE.open(encoding='utf-8') as handle:
        compound = json.load(handle)
    science = None
    if SCIENCE_FILE.exists():
        with SCIENCE_FILE.open(encoding='utf-8') as handle:
            science = json.load(handle)
    registry = None
    if REGISTRY_FILE.exists():
        with REGISTRY_FILE.open(encoding='utf-8') as handle:
            registry = json.load(handle)
    validation = None
    if VALIDATION_FILE.exists():
        with VALIDATION_FILE.open(encoding='utf-8') as handle:
            validation = json.load(handle)
    water_validation = None
    if WATER_VALIDATION_FILE.exists():
        with WATER_VALIDATION_FILE.open(encoding='utf-8') as handle:
            water_validation = json.load(handle)
    supply = json.loads(SUPPLY_FILE.read_text(encoding='utf-8')) if SUPPLY_FILE.exists() else None
    return jsonify({'status': 'success', 'supply': supply, 'population': population, 'uncertainty': uncertainty,
                    'heat': heat, 'observed': observed, 'systems': systems, 'compound': compound,
                    'science': science, 'validation': validation,
                    'water_validation': water_validation, 'evidence_registry': registry})


@app.get('/api/supply')
def supply_context():
    if not SUPPLY_FILE.exists():
        abort(503)
    return send_from_directory(SUPPLY_FILE.parent, SUPPLY_FILE.name, mimetype='application/json', as_attachment=True)


@app.get('/api/evidence')
def evidence_registry():
    if not REGISTRY_FILE.exists():
        abort(503)
    return send_from_directory(REGISTRY_FILE.parent, REGISTRY_FILE.name, mimetype='application/json')


@app.get('/api/release')
def release_metadata():
    if not RELEASE_FILE.exists():
        abort(503)
    return send_from_directory(RELEASE_FILE.parent, RELEASE_FILE.name, mimetype='application/json')


@app.get('/api/export/heat-water-concurrence.csv')
def export_heat_water_concurrence():
    scenario = request.args.get('scenario', 'ssp370').lower()
    horizon = request.args.get('horizon', '2050')
    periods = {'2030': '2020-2039', '2050': '2040-2059',
               '2070': '2060-2079', '2100': '2080-2099'}
    if scenario not in {'ssp126', 'ssp370', 'ssp585'} or horizon not in periods:
        abort(400)
    try:
        heat_reference = float(request.args.get('heat_reference', '30'))
        runoff_reference = float(request.args.get('runoff_reference', '-5'))
    except ValueError:
        abort(400)
    if heat_reference not in {15, 30, 60} or runoff_reference not in {-5, -10, -20}:
        abort(400)
    water_periods = {'2030': '2021-2040', '2050': '2041-2060', '2070': '2061-2080', '2100': '2081-2100'}
    with HEAT_FILE.open(encoding='utf-8') as handle:
        heat = json.load(handle)['countries']
    with SCIENCE_FILE.open(encoding='utf-8') as handle:
        science = json.load(handle)['countries']
    output = io.StringIO()
    fields = ['iso3', 'country', 'scenario', 'horizon', 'heat_period', 'water_period',
              'heat_days_p10', 'heat_days_median', 'heat_days_p90',
              'dryseason_runoff_pct_p10', 'dryseason_runoff_pct_median',
              'dryseason_runoff_pct_p90', 'heat_reference_days',
              'runoff_reference_pct', 'concurrence_class']
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for iso3, item in sorted(heat.items()):
        h = item.get('scenarios', {}).get(scenario, {}).get(periods[horizon])
        w = science.get(iso3, {}).get('water', {}).get(scenario, {}).get(horizon, {}).get('dryseason')
        if not h or not w:
            continue
        if h['p10'] >= heat_reference and w['p90'] <= runoff_reference:
            classification = 'intervals_beyond_references'
        elif h['median'] >= heat_reference and w['median'] <= runoff_reference:
            classification = 'median_only'
        else:
            classification = 'no_concurrence'
        writer.writerow({
            'iso3': iso3, 'country': science.get(iso3, {}).get('name', item.get('name', iso3)),
            'scenario': scenario, 'horizon': horizon, 'heat_period': periods[horizon], 'water_period': water_periods[horizon],
            'heat_days_p10': h['p10'], 'heat_days_median': h['median'], 'heat_days_p90': h['p90'],
            'dryseason_runoff_pct_p10': w['p10'],
            'dryseason_runoff_pct_median': w['median'],
            'dryseason_runoff_pct_p90': w['p90'],
            'heat_reference_days': heat_reference, 'runoff_reference_pct': runoff_reference,
            'concurrence_class': classification,
        })
    filename = f'hfo_heat_water_{scenario}_{horizon}.csv'
    return Response(output.getvalue(), mimetype='text/csv',
                    headers={'Content-Disposition': f'attachment; filename="{filename}"'})


def country_profile(iso3):
    iso3 = iso3.upper()
    profile = {'iso3': iso3}
    sources = [('population', POP_FILE), ('population_uncertainty', UNCERTAINTY_FILE),
               ('heat', HEAT_FILE), ('observed', OBSERVED_FILE), ('systems', SYSTEMS_FILE),
               ('compound', COMPOUND_FILE), ('science', SCIENCE_FILE), ('validation', VALIDATION_FILE),
               ('water_validation', WATER_VALIDATION_FILE), ('supply_context', SUPPLY_FILE)]
    found = False
    for key, path in sources:
        if not path.exists():
            continue
        with path.open(encoding='utf-8') as handle:
            data = json.load(handle)
        country = data.get('countries', {}).get(iso3)
        if country is not None:
            profile[key] = country
            if key == 'supply_context':
                profile['supply_metadata'] = {k: data.get(k) for k in ('schema', 'retrieved_at', 'update_policy', 'indicators', 'sources', 'license')}
            found = True
    if not found:
        abort(404)
    return profile


@app.get('/api/export/country/<iso3>.json')
def export_country_json(iso3):
    profile = country_profile(iso3)
    return Response(json.dumps(profile, ensure_ascii=False, indent=2), mimetype='application/json',
                    headers={'Content-Disposition': f'attachment; filename="hfo_{iso3.upper()}_profile.json"'})


@app.get('/api/export/country/<iso3>.csv')
def export_country_csv(iso3):
    profile = country_profile(iso3)
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(['iso3', 'domain', 'path', 'value'])
    def flatten(value, path=()):
        if isinstance(value, dict):
            for key, child in value.items():
                yield from flatten(child, path + (str(key),))
        elif isinstance(value, list):
            for index, child in enumerate(value):
                yield from flatten(child, path + (str(index),))
        else:
            yield path, value
    for domain, data in profile.items():
        if domain == 'iso3':
            continue
        for path, value in flatten(data):
            writer.writerow([profile['iso3'], domain, '.'.join(path), value])
    return Response(stream.getvalue(), mimetype='text/csv', headers={
        'Content-Disposition': f'attachment; filename="hfo_{iso3.upper()}_profile.csv"'})


@app.get('/api/export/population.csv')
def export_population():
    with POP_FILE.open(encoding='utf-8') as handle:
        population = json.load(handle)
    with UNCERTAINTY_FILE.open(encoding='utf-8') as handle:
        uncertainty = json.load(handle)
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(['iso3', 'country', 'year', 'data_class', 'medium_million',
                     'p80_low_million', 'p80_high_million', 'p95_low_million', 'p95_high_million'])
    for iso3, country in sorted(population['countries'].items()):
        bounds = uncertainty['countries'].get(iso3, {}).get('timeline', {})
        for year, values in sorted(country['timeline'].items(), key=lambda item: int(item[0])):
            if int(year) > 2100:
                continue
            interval = bounds.get(year, {})
            writer.writerow([iso3, country['name'], year,
                             'estimated' if int(year) <= 2023 else 'projected', values.get('Medium'),
                             interval.get('p80_low', ''), interval.get('p80_high', ''),
                             interval.get('p95_low', ''), interval.get('p95_high', '')])
    return Response(stream.getvalue(), mimetype='text/csv', headers={
        'Content-Disposition': 'attachment; filename="hfo_population_wpp2024.csv"'
    })


@app.get('/api/export/hfo-evidence.json')
def export_evidence():
    bundle = {}
    for key, path in [('population', POP_FILE), ('population_uncertainty', UNCERTAINTY_FILE),
                      ('heat', HEAT_FILE), ('observed_water_food', OBSERVED_FILE),
                      ('human_systems', SYSTEMS_FILE), ('compound_risk_resilience', COMPOUND_FILE),
                      ('isimip3b_ensemble', SCIENCE_FILE), ('historical_validation', VALIDATION_FILE),
                      ('water_historical_validation', WATER_VALIDATION_FILE),
                      ('water_food_supply', SUPPLY_FILE), ('evidence_registry', REGISTRY_FILE)]:
        if not path.exists():
            continue
        with path.open(encoding='utf-8') as handle:
            bundle[key] = json.load(handle)
    return Response(json.dumps(bundle, ensure_ascii=False, indent=2), mimetype='application/json',
                    headers={'Content-Disposition': 'attachment; filename="hfo_evidence_bundle.json"'})


@app.get('/api/citation.bib')
def citation_bib():
    bibliography = '''@misc{HFO2026,
  author = {Spiess, Sebastien},
  title = {Humanity Futures Observatory: Scientific Evidence Dashboard},
  year = {2026},
  url = {https://sebastienspiess.ch/hfo/},
  note = {Data sources: UN World Population Prospects 2024, World Bank CCKP CMIP6, FAO AQUASTAT and FAOSTAT, ISIMIP3b Global Water and Agriculture, EU JRC INFORM Risk 2026, and ND-GAIN Country Index 2026}
}

@dataset{ISIMIPWater2026,
  author = {Gosling, Simon N. and others},
  title = {ISIMIP3b Simulation Data from the Global Water Sector, version 1.10},
  year = {2026},
  publisher = {ISIMIP Repository},
  doi = {10.48364/ISIMIP.230418.10}
}

@dataset{ISIMIPAgriculture2024,
  title = {ISIMIP3b Simulation Data from the Agriculture Sector, version 1.2},
  year = {2024},
  publisher = {ISIMIP Repository},
  doi = {10.48364/ISIMIP.723340.2}
}
'''
    return Response(bibliography, mimetype='application/x-bibtex',
                    headers={'Content-Disposition': 'attachment; filename="humanity_futures_observatory.bib"'})


@app.get('/api/health')
def health():
    return jsonify({'status': 'ok', 'population_dataset': POP_FILE.exists(),
                    'uncertainty_dataset': UNCERTAINTY_FILE.exists(),
                    'heat_dataset': HEAT_FILE.exists(), 'observed_dataset': OBSERVED_FILE.exists(),
                    'systems_dataset': SYSTEMS_FILE.exists(), 'compound_dataset': COMPOUND_FILE.exists(),
                    'science_dataset': SCIENCE_FILE.exists(), 'historical_validation': VALIDATION_FILE.exists(),
                    'water_historical_validation': WATER_VALIDATION_FILE.exists(),
                    'release_metadata': RELEASE_FILE.exists(), 'supply_dataset': SUPPLY_FILE.exists(),
                    'evidence_registry': REGISTRY_FILE.exists()})


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8091)
