from statistics import mean
from pathlib import Path
import json

import requests

OPEN_METEO_ARCHIVE_API_URL = "https://archive-api.open-meteo.com/v1/archive"
USER_AGENT = "phenoshift/0.1.0 (contact: github.prolonged@turinturambar.com)"
CACHE_FILE = Path(".weather_cache.json")

def fetch_spring_temperatures(latitude: float, longitude: float,
                              start_year: int, end_year: int) -> dict[int, float]:
    """Fetching average spring temperature per year from open meteo"""
    with requests.session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        mean_spring_temperature_by_year = {}
        cache = load_cache()
        for year in range(start_year, end_year + 1):
            cache_key = f"{year},{latitude},{longitude}" 
            if cache.get(cache_key) is not None:
                mean_spring_temperature_by_year[year] = cache[cache_key]
                continue
                
            params = build_meteo_archive_parameters(latitude=latitude,
                                                    longitude=longitude,
                                                    start_date=f"{year}-03-01",
                                                    end_date=f"{year}-04-15")
            response = session.get(url=OPEN_METEO_ARCHIVE_API_URL, params=params, timeout=30)
            response.raise_for_status()
            weather_data = response.json()
            mean_spring_temperature = parse_mean_spring_temperature(data=weather_data)
            mean_spring_temperature_by_year[year] = mean_spring_temperature  
            
            cache[cache_key] = mean_spring_temperature
            
        save_cache(data=cache)
            
    return mean_spring_temperature_by_year


def build_meteo_archive_parameters(latitude: float,
                                   longitude: float,
                                   start_date: str,
                                   end_date: str) -> dict:
    """Build parameters for requests.get call to query historic weahter data"""
    parameters = {}
    parameters["latitude"]      = latitude
    parameters["longitude"]     = longitude
    parameters["start_date"]    = start_date
    parameters["end_date"]      = end_date
    parameters["daily"]         = "temperature_2m_mean"
    return parameters

def parse_mean_spring_temperature(data: dict) -> float:
    """Return valid rounded mean temperature value"""
    temperatures = data["daily"].get("temperature_2m_mean")
    valid_temperatures = [temp for temp in temperatures if temp is not None]
    return round(mean(valid_temperatures), 1)

def save_cache(data: dict, cache_file: Path = CACHE_FILE):
    """Saves cache to disk"""
    with open(cache_file, mode="w", encoding="UTF-8") as file:
        json.dump(data, file, indent=2, sort_keys=True)
    

def load_cache(cache_file: Path = CACHE_FILE) -> dict:
    """Load cache if already existing, otherwise return empty cache"""
    if not cache_file.exists():
        return {}
        
    with open(cache_file, mode="r", encoding="UTF-8") as file:
        weather_cache = json.load(file)     
    return weather_cache