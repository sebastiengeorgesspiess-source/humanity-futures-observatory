import urllib.request
import json
import os
import time

COUNTRIES = {"CHE": "Schweiz", "DEU": "Deutschland", "USA": "USA", "IND": "Indien", "EGY": "Ägypten"}
OUTPUT_FILE = '/var/www/worldmonitor/hfo/raw_data/food_water/modul_c.json'

def fetch_metric(iso3, indicator_code):
    url = f"https://api.worldbank.org/v2/country/{iso3}/indicator/{indicator_code}?format=json&per_page=5"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            if len(data) > 1 and data[1]:
                valid_vals = [item['value'] for item in data[1] if item['value'] is not None]
                if valid_vals: return round(valid_vals[0], 1)
    except Exception as e:
        pass
    return "N/A"

def fetch_food_water_data():
    print(">>> Lade Modul C (Mit Anti-Spam Verzögerung)...")
    hfo_modul_c = {"countries": {}}

    for iso3, name in COUNTRIES.items():
        print(f" -> Lade {name}...", end="", flush=True)
        crop_val = fetch_metric(iso3, 'AG.YLD.CREL.KG')
        time.sleep(1) # WICHTIG: 1 Sekunde Pause für die API
        water_val = fetch_metric(iso3, 'ER.H2O.INTR.PC')
        time.sleep(1) # WICHTIG: 1 Sekunde Pause für die API

        hfo_modul_c["countries"][iso3] = {
            "name": name,
            "cereal_yield_kg_per_ha": crop_val,
            "freshwater_per_capita_m3": water_val
        }
        print(f" Ertrag: {crop_val} kg | Wasser: {water_val} m³")

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(hfo_modul_c, f, indent=2, ensure_ascii=False)

if __name__ == '__main__':
    fetch_food_water_data()
