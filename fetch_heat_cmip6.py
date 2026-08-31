#!/usr/bin/env python3
"""Fetch reproducible country-level CMIP6 heat climatologies from World Bank CCKP."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
import hashlib
import json
import time
import urllib.request

OUTPUT = Path('/var/www/worldmonitor/hfo/raw_data/climate/cckp_cmip6_hd35.json')
SCIENCE = Path('/var/www/worldmonitor/hfo/raw_data/science/isimip3b_country_ensemble.json')
BASE = 'https://cckpapi.worldbank.org/cckp/v1/'
SCENARIOS = ['ssp126', 'ssp245', 'ssp370', 'ssp585']
PERIODS = ['2020-2039', '2040-2059', '2060-2079', '2080-2099']
PERCENTILES = ['p10', 'median', 'p90']


def endpoint(scenario, period, percentile):
    product = (f'cmip6-x0.25_climatology_hd35_climatology_annual_{period}_'
               f'{percentile}_{scenario}_ensemble_all_mean/all_countries?_format=json')
    return BASE + product


def fetch(task):
    scenario, period, percentile = task
    url = endpoint(*task)
    request = urllib.request.Request(url, headers={'User-Agent': 'HFO scientific data pipeline/1.0'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                payload = json.load(response)
            return task, url, payload['data']
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def scalar(record):
    if not record:
        return None
    values = [value for value in record.values() if isinstance(value, (int, float))]
    return round(float(values[0]), 4) if values else None


def main():
    with SCIENCE.open(encoding='utf-8') as handle:
        target_countries = set(json.load(handle)['countries'])
    tasks = [(scenario, period, percentile) for scenario in SCENARIOS
             for period in PERIODS for percentile in PERCENTILES]
    results, urls = {}, []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(fetch, task) for task in tasks]
        for future in as_completed(futures):
            task, url, data = future.result()
            results[task] = data
            urls.append(url)
    available = set.intersection(*(set(data) for data in results.values()))
    countries = {}
    missing_countries = sorted(target_countries - available)
    for iso3 in sorted(target_countries & available):
        countries[iso3] = {'scenarios': {}}
        for scenario in SCENARIOS:
            countries[iso3]['scenarios'][scenario] = {}
            for period in PERIODS:
                values = {p: scalar(results[(scenario, period, p)].get(iso3)) for p in PERCENTILES}
                if not all(v is not None for v in values.values()):
                    raise ValueError(f'Missing CCKP value: {iso3} {scenario} {period} {values}')
                if not values['p10'] <= values['median'] <= values['p90']:
                    raise ValueError(f'Invalid percentile order: {iso3} {scenario} {period}')
                countries[iso3]['scenarios'][scenario][period] = values
    output = {
        'metadata': {
            'institution': 'World Bank Climate Change Knowledge Portal',
            'source_dataset': 'CCKP CMIP6 0.25-degree, bias-corrected multi-model ensemble',
            'variable': 'hd35',
            'definition': 'Number of days per year with daily maximum temperature >= 35 degrees Celsius',
            'unit': 'days/year',
            'scenarios': SCENARIOS,
            'periods': PERIODS,
            'ensemble_statistics': ['p10', 'median', 'p90'],
            'historical_reference_period': '1995-2014',
            'license': 'CC BY 4.0 (World Bank derived products; model terms remain applicable)',
            'retrieved_at': date.today().isoformat(),
            'api_template': endpoint('{scenario}', '{period}', '{percentile}').replace('all_countries', '{geocode}'),
            'request_count': len(tasks),
            'country_count': len(countries),
            'target_country_count': len(target_countries),
            'missing_target_countries': missing_countries,
            'method_note': 'Spatially aggregated country climatologies. P10-P90 describes model-ensemble spread, not a full probability interval.'
        },
        'countries': countries
    }
    encoded = json.dumps(output, ensure_ascii=False, separators=(',', ':')).encode()
    output['metadata']['content_sha256_without_hash_field'] = hashlib.sha256(encoded).hexdigest()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(json.dumps({'output': str(OUTPUT), 'bytes': OUTPUT.stat().st_size,
                      'countries': len(countries), 'requests': len(tasks)}, indent=2))


if __name__ == '__main__':
    main()
