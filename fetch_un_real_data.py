import urllib.request
import json
import os
import time

# Erweiterte Länderliste aus deiner Spezifikation
COUNTRIES = {
    "CHE": {"code": 756, "name": "Schweiz"}, "DEU": {"code": 276, "name": "Deutschland"},
    "AUT": {"code": 40, "name": "Österreich"}, "FRA": {"code": 250, "name": "Frankreich"},
    "ITA": {"code": 380, "name": "Italien"}, "GBR": {"code": 826, "name": "Großbritannien"},
    "ESP": {"code": 724, "name": "Spanien"}, "SWE": {"code": 752, "name": "Schweden"},
    "USA": {"code": 840, "name": "USA"}, "CAN": {"code": 124, "name": "Kanada"},
    "MEX": {"code": 484, "name": "Mexiko"}, "BRA": {"code": 76, "name": "Brasilien"},
    "ARG": {"code": 32, "name": "Argentinien"}, "COL": {"code": 170, "name": "Kolumbien"},
    "CHL": {"code": 152, "name": "Chile"}, "CHN": {"code": 156, "name": "China"},
    "IND": {"code": 356, "name": "Indien"}, "JPN": {"code": 392, "name": "Japan"},
    "KOR": {"code": 410, "name": "Südkorea"}, "IDN": {"code": 360, "name": "Indonesien"},
    "EGY": {"code": 818, "name": "Ägypten"}, "ZAF": {"code": 710, "name": "Südafrika"}
}

OUTPUT_FILE = '/var/www/worldmonitor/hfo/raw_data/un_wpp/un_real_population.json'

def fetch_un_data():
    print(">>> Starte Modul A: Download UN WPP 2024 Realdaten (Mit Anti-Spam-Pause)...")
    
    hfo_database = {
        "metadata": {
            "institution": "United Nations Population Division",
            "dataset": "World Population Prospects 2024",
            "data_class": "observed_and_projected",
            "retrieved_at": "2026-08-22"
        },
        "countries": {}
    }

    for iso3, info in COUNTRIES.items():
        print(f" -> Lade UN-Realdaten für {info['name']}... ", end="", flush=True)
        # Indicator 49 = Total Population (thousands)
        url = f"https://population.un.org/dataportalapi/api/v1/data/indicators/49/locations/{info['code']}?format=json"
        
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'HFO-Data-Collector/2.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                raw_json = json.loads(response.read().decode())
                records = raw_json.get('data', [])
                
                country_timeline = {}
                for rec in records:
                    year = rec.get('timeLabel')
                    pop_thousands = rec.get('value')
                    variant = rec.get('variantLabel', 'Median')
                    
                    if year and pop_thousands is not None:
                        # Wir laden historische Daten und Prognosen bis 2100
                        if year not in country_timeline:
                            country_timeline[year] = {}
                        country_timeline[year][variant] = round(pop_thousands / 1000.0, 3)

                hfo_database["countries"][iso3] = {
                    "name": info['name'],
                    "timeline": country_timeline
                }
                print("Erfolg!")
        except Exception as e:
            print(f"Fehler: {e}")
            
        # 1 Sekunde Pause für die UN API
        time.sleep(1)

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(hfo_database, f, indent=2, ensure_ascii=False)
        
    print(f"\n✓ MODUL A FERTIG: Realdaten unter {OUTPUT_FILE} gespeichert!")

if __name__ == '__main__':
    fetch_un_data()
