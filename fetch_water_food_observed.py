#!/usr/bin/env python3
"""Fetch observed FAO-origin indicators from the World Bank API for HFO."""
from datetime import date
from pathlib import Path
import json
import urllib.request

OUTPUT = Path('/var/www/worldmonitor/hfo/raw_data/observed/water_food_observed.json')
COUNTRIES = ['CHE','DEU','USA','IND','EGY','CHN','NGA','BRA','UKR','SOM','SDN','AFG']
INDICATORS = {
    'water_stress': {
        'code': 'ER.H2O.FWST.ZS',
        'label': 'Level of water stress',
        'unit': '% of available freshwater resources',
        'origin': 'FAO AQUASTAT'
    },
    'undernourishment': {
        'code': 'SN.ITK.DEFC.ZS',
        'label': 'Prevalence of undernourishment',
        'unit': '% of population',
        'origin': 'FAOSTAT'
    },
    'food_production': {
        'code': 'AG.PRD.FOOD.XD',
        'label': 'Food production index',
        'unit': 'index, 2014-2016 = 100',
        'origin': 'FAOSTAT'
    }
}


def fetch(iso3, code):
    url = f'https://api.worldbank.org/v2/country/{iso3}/indicator/{code}?format=json&per_page=200'
    request = urllib.request.Request(url, headers={'User-Agent': 'HFO scientific data pipeline/1.0'})
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = json.load(response)
    rows = payload[1] or []
    values = {str(row['date']): round(float(row['value']), 4) for row in rows if row['value'] is not None}
    return url, dict(sorted(values.items(), key=lambda item: int(item[0])))


def main():
    output = {'metadata': {
        'institution': 'World Bank World Development Indicators',
        'primary_data_provider': 'Food and Agriculture Organization of the United Nations',
        'license': 'CC BY 4.0',
        'retrieved_at': date.today().isoformat(),
        'data_class': 'observed; not a future projection',
        'indicators': INDICATORS
    }, 'countries': {}}
    urls = []
    for iso3 in COUNTRIES:
        output['countries'][iso3] = {}
        for key, meta in INDICATORS.items():
            url, timeline = fetch(iso3, meta['code'])
            urls.append(url)
            output['countries'][iso3][key] = {'timeline': timeline}
    output['metadata']['request_count'] = len(urls)
    output['metadata']['non_empty_series'] = sum(
        bool(series['timeline']) for country in output['countries'].values() for series in country.values())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(json.dumps({'output': str(OUTPUT), 'bytes': OUTPUT.stat().st_size,
                      'non_empty_series': output['metadata']['non_empty_series']}, indent=2))


if __name__ == '__main__':
    main()
