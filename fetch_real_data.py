import urllib.request
import json
import os

# Globale Liste: Breite Auswahl an Ländern
COUNTRIES = {
    "CHE": "Schweiz", "DEU": "Deutschland", "AUT": "Österreich", "FRA": "Frankreich", 
    "ITA": "Italien", "GBR": "Großbritannien", "ESP": "Spanien", "SWE": "Schweden",
    "USA": "USA", "CAN": "Kanada", "MEX": "Mexiko", 
    "BRA": "Brasilien", "ARG": "Argentinien", "COL": "Kolumbien", "CHL": "Chile",
    "CHN": "China", "IND": "Indien", "JPN": "Japan", "KOR": "Südkorea", "IDN": "Indonesien", 
    "EGY": "Ägypten", "ZAF": "Südafrika", "NGA": "Nigeria", "KEN": "Kenia",
    "AUS": "Australien", "NZL": "Neuseeland", "RUS": "Russland", "TUR": "Türkei"
}

OUTPUT_FILE = '/var/www/worldmonitor/hfo/raw_data/un_wpp/un_real_population.json'

def fetch_real_wb_data():
    print(">>> Lade historische Bevölkerungsdaten von der World Bank API...")
    
    hfo_database = {
        "metadata": {
            "institution": "World Bank Group",
            "dataset": "World Development Indicators (SP.POP.TOTL)",
            "api_url": "https://api.worldbank.org/v2/",
            "data_class": "observed",
            "retrieved_at": "2026-08-22"
        },
        "countries": {}
    }

    for iso3, name in COUNTRIES.items():
        print(f" -> Lade Realdaten für {name} ({iso3})... ", end="", flush=True)
        url = f"https://api.worldbank.org/v2/country/{iso3}/indicator/SP.POP.TOTL?format=json&per_page=100"
        
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as response:
                raw_data = json.loads(response.read().decode())
                
                if len(raw_data) > 1 and raw_data[1]:
                    country_timeline = {}
                    for rec in raw_data[1]:
                        year = rec.get('date')
                        val = rec.get('value')
                        if year and val:
                            pop_millions = round(val / 1000000.0, 3)
                            country_timeline[year] = {
                                "Median": pop_millions
                            }
                            
                    hfo_database["countries"][iso3] = {
                        "name": name,
                        "timeline": country_timeline
                    }
                    print("Erfolg!")
        except Exception as e:
            print(f"Fehler: {e}")

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(hfo_database, f, indent=2, ensure_ascii=False)
        
    print(f"\n✓ MODUL A FERTIG: Realdaten unter {OUTPUT_FILE} gespeichert!")

if __name__ == '__main__':
    fetch_real_wb_data()
