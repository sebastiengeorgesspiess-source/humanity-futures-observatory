#!/usr/bin/env python3
"""Fetch multidimensional observed country indicators from World Bank WDI."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
import json
import time
import urllib.request

OUTPUT = Path('/var/www/worldmonitor/hfo/raw_data/observed/human_systems.json')
COUNTRIES = ['CHE','DEU','USA','IND','EGY','CHN','NGA','BRA','UKR','SOM','SDN','AFG']
INDICATORS = {
    'age_0_14': ('SP.POP.0014.TO.ZS', 'Population ages 0-14', '% of total', 'World Bank staff estimates / UN WPP'),
    'age_65_plus': ('SP.POP.65UP.TO.ZS', 'Population ages 65+', '% of total', 'World Bank staff estimates / UN WPP'),
    'urban_share': ('SP.URB.TOTL.IN.ZS', 'Urban population', '% of total', 'UN World Urbanization Prospects'),
    'water_per_capita': ('ER.H2O.INTR.PC', 'Renewable internal freshwater resources per capita', 'm3/person/year', 'FAO AQUASTAT'),
    'pm25': ('EN.ATM.PM25.MC.M3', 'PM2.5 air pollution, mean annual exposure', 'micrograms/m3', 'World Bank / IHME-derived exposure estimates'),
    'life_expectancy': ('SP.DYN.LE00.IN', 'Life expectancy at birth', 'years', 'UN Population Division and national statistics'),
    'under5_mortality': ('SH.DYN.MORT', 'Mortality rate, under-5', 'per 1,000 live births', 'UN Inter-agency Group for Child Mortality Estimation'),
    'gdp_per_capita_ppp': ('NY.GDP.PCAP.PP.KD', 'GDP per capita, PPP', 'constant 2021 international $', 'World Bank ICP and national accounts'),
    'electricity_access': ('EG.ELC.ACCS.ZS', 'Access to electricity', '% of population', 'World Bank / IEA / WHO'),
    'school_life': ('SE.SCH.LIFE', 'School life expectancy, primary to tertiary', 'years', 'UNESCO Institute for Statistics'),
    'forest_share': ('AG.LND.FRST.ZS', 'Forest area', '% of land area', 'FAO'),
    'protected_land': ('ER.LND.PTLD.ZS', 'Terrestrial protected areas', '% of land area', 'UNEP-WCMC / Protected Planet'),
    'co2_per_capita': ('EN.ATM.CO2E.PC', 'CO2 emissions per capita', 't CO2/person', 'Climate Watch / national inventories'),
    'renewable_energy': ('EG.FEC.RNEW.ZS', 'Renewable energy consumption', '% of total final energy consumption', 'IEA / UN Statistics Division')
}


def fetch(task):
    iso3, key, (code, label, unit, origin) = task
    url = f'https://api.worldbank.org/v2/country/{iso3}/indicator/{code}?format=json&per_page=200'
    request = urllib.request.Request(url, headers={'User-Agent': 'HFO scientific data pipeline/1.0'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.load(response)
            rows = payload[1] or []
            timeline = {str(r['date']): round(float(r['value']), 5) for r in rows if r['value'] is not None}
            timeline = dict(sorted(timeline.items(), key=lambda item: int(item[0])))
            return iso3, key, {'code': code, 'label': label, 'unit': unit, 'origin': origin,
                               'source_url': f'https://data.worldbank.org/indicator/{code}', 'timeline': timeline}
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def main():
    output = {'metadata': {'institution': 'World Bank World Development Indicators',
                           'retrieved_at': date.today().isoformat(), 'license': 'CC BY 4.0',
                           'data_class': 'observed/contextual; not future projections',
                           'country_count': len(COUNTRIES), 'indicator_count': len(INDICATORS)},
              'countries': {iso: {} for iso in COUNTRIES}}
    tasks = [(iso, key, meta) for iso in COUNTRIES for key, meta in INDICATORS.items()]
    errors = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(fetch, task) for task in tasks]
        for future in as_completed(futures):
            try:
                iso3, key, record = future.result()
                output['countries'][iso3][key] = record
            except Exception as error:
                errors.append(str(error))
    output['metadata']['series_count'] = len(tasks)
    output['metadata']['non_empty_series'] = sum(bool(r['timeline']) for c in output['countries'].values() for r in c.values())
    output['metadata']['failed_series'] = len(errors)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(json.dumps({'output': str(OUTPUT), 'bytes': OUTPUT.stat().st_size,
                      'series': len(tasks), 'non_empty': output['metadata']['non_empty_series']}, indent=2))


if __name__ == '__main__':
    main()
