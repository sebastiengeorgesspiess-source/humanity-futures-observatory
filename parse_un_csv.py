import csv
import json
import os
import gzip
import glob

DIR_PATH = '/var/www/worldmonitor/hfo/raw_data/un_wpp/'
OUTPUT_FILE = '/var/www/worldmonitor/hfo/raw_data/un_wpp/un_real_population.json'

TARGET_COUNTRIES = {
    "CHE": "Schweiz", "DEU": "Deutschland", "USA": "USA", "IND": "Indien", 
    "EGY": "Ägypten", "CHN": "China", "NGA": "Nigeria", "BRA": "Brasilien",
    "UKR": "Ukraine", "SOM": "Somalia", "SDN": "Sudan", "AFG": "Afghanistan"
}

def parse_un_data():
    print(">>> Suche nach UN-Daten im Verzeichnis...")
    # Sucht nach .gz oder .csv Dateien im Ordner
    files = glob.glob(os.path.join(DIR_PATH, '*.csv*'))
    
    if not files:
        print(f"[!] FEHLER: Keine Datei im Ordner {DIR_PATH} gefunden.")
        return

    target_file = files[0]
    print(f">>> Verarbeite gefundene Datei: {target_file}")
    
    # Automatische Erkennung, ob die Datei gezippt ist
    if target_file.endswith('.gz'):
        f = gzip.open(target_file, 'rt', encoding='utf-8')
    else:
        f = open(target_file, 'r', encoding='utf-8-sig')
        
    hfo_database = {
        "metadata": {
            "institution": "United Nations Population Division",
            "dataset": "World Population Prospects 2024 (Demographic Indicators)",
            "data_class": "observed_and_projected",
            "retrieved_at": "2026-08-22"
        },
        "countries": {iso: {"name": name, "timeline": {}} for iso, name in TARGET_COUNTRIES.items()}
    }

    reader = csv.DictReader(f)
    inserted = 0
    
    for row in reader:
        iso3 = row.get('ISO3_code')
        if iso3 in TARGET_COUNTRIES:
            year = row.get('Time')
            
            # Die UN-Dateien benennen die Spalte oft unterschiedlich, wir fangen alle Varianten ab
            pop_str = row.get('TPopulation1Jan') or row.get('TPopulation1July') or row.get('Total Population, as of 1 January (thousands)')
            
            if year and pop_str:
                try:
                    pop_millions = round(float(pop_str) / 1000.0, 3)
                    
                    if year not in hfo_database["countries"][iso3]["timeline"]:
                        hfo_database["countries"][iso3]["timeline"][year] = {}
                        
                    hfo_database["countries"][iso3]["timeline"][year]['Medium'] = pop_millions
                    inserted += 1
                except ValueError:
                    pass
                    
    f.close()
    
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as out:
        json.dump(hfo_database, out, indent=2, ensure_ascii=False)
        
    print(f"✓ ERFOLG: {inserted} historische und prognostizierte Datenpunkte bis 2100 wurden in {OUTPUT_FILE} gespeichert!")

if __name__ == '__main__':
    parse_un_data()
