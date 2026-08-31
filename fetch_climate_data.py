import urllib.request
import json
import os
import time

# Komplette, erweiterte Länderliste für alle Kontinente
COUNTRIES = {
    "CHE": {"name": "Schweiz", "lat": 46.8, "lon": 8.2},
    "DEU": {"name": "Deutschland", "lat": 51.1, "lon": 10.4},
    "AUT": {"name": "Österreich", "lat": 47.5, "lon": 14.5},
    "FRA": {"name": "Frankreich", "lat": 46.2, "lon": 2.2},
    "ITA": {"name": "Italien", "lat": 41.8, "lon": 12.5},
    "GBR": {"name": "Großbritannien", "lat": 55.3, "lon": -3.4},
    "ESP": {"name": "Spanien", "lat": 40.4, "lon": -3.7},
    "SWE": {"name": "Schweden", "lat": 60.1, "lon": 18.6},
    "USA": {"name": "USA", "lat": 37.0, "lon": -95.7},
    "CAN": {"name": "Kanada", "lat": 56.1, "lon": -106.3},
    "MEX": {"name": "Mexiko", "lat": 23.6, "lon": -102.5},
    "BRA": {"name": "Brasilien", "lat": -14.2, "lon": -51.9},
    "ARG": {"name": "Argentinien", "lat": -38.4, "lon": -63.6},
    "COL": {"name": "Kolumbien", "lat": 4.5, "lon": -74.2},
    "CHL": {"name": "Chile", "lat": -35.6, "lon": -71.5},
    "CHN": {"name": "China", "lat": 35.8, "lon": 104.1},
    "IND": {"name": "Indien", "lat": 20.5, "lon": 78.9},
    "JPN": {"name": "Japan", "lat": 36.2, "lon": 138.2},
    "KOR": {"name": "Südkorea", "lat": 35.9, "lon": 127.7},
    "IDN": {"name": "Indonesien", "lat": -0.7, "lon": 113.9},
    "EGY": {"name": "Ägypten", "lat": 26.8, "lon": 30.8},
    "ZAF": {"name": "Südafrika", "lat": -30.5, "lon": 22.9}
}

OUTPUT_FILE = '/var/www/worldmonitor/hfo/raw_data/climate_cmip6/cmip6_heat_exposure.json'

def fetch_cmip6_climate_data():
    print(">>> Lade CMIP6 Klimadaten (Geduldigere Verbindung & 3s Pause)...")
    
    hfo_climate = {"countries": {}}

    for iso3, info in COUNTRIES.items():
        print(f" -> Lade {info['name']}... ", end="", flush=True)
        
        url = (f"https://climate-api.open-meteo.com/v1/climate?"
               f"latitude={info['lat']}&longitude={info['lon']}"
               f"&start_date=2025-01-01&end_date=2050-12-31"
               f"&models=MPI_ESM1_2_XR"
               f"&daily=temperature_2m_max"
               f"&format=json")
        
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'HFO-Climate/1.3'})
            # WICHTIG: Timeout auf 15 Sekunden erhöht, da CMIP6-Berechnungen lange dauern können
            with urllib.request.urlopen(req, timeout=15) as response:
                data = json.loads(response.read().decode())
                
                daily = data.get('daily', {})
                temp_keys = [k for k in daily.keys() if 'temperature_2m_max' in k]
                
                if temp_keys and len(daily[temp_keys[0]]) > 0:
                    temps = daily[temp_keys[0]]
                    
                    # Werte für die Zukunft (ca. 2030 und 2050)
                    val_2030 = temps[5 * 365]
                    val_2050 = temps[24 * 365]
                    
                    hfo_climate["countries"][iso3] = {
                        "name": info['name'],
                        "ssp245_sample_2030": round(val_2030, 1) if val_2030 else "N/A",
                        "ssp245_sample_2050": round(val_2050, 1) if val_2050 else "N/A"
                    }
                    print("Erfolg!")
                else:
                    hfo_climate["countries"][iso3] = {"ssp245_sample_2030": "N/A", "ssp245_sample_2050": "N/A"}
                    print("Keine Daten im API-Format")
                    
        except Exception as e:
            hfo_climate["countries"][iso3] = {"ssp245_sample_2030": "N/A", "ssp245_sample_2050": "N/A"}
            print(f"Fehler/Timeout: {e}")

        # WICHTIG: 3 Sekunden Pause nach jedem Land, um die API absolut zu schonen
        time.sleep(3)

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(hfo_climate, f, indent=2, ensure_ascii=False)
        
    print(f"\n✓ ERFOLG: Alle Hitzedaten gespeichert!")

if __name__ == '__main__':
    fetch_cmip6_climate_data()
