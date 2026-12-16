from pathlib import Path
from statistics import mean

import requests

from phenoshift.cache import load_cache, save_cache
from phenoshift.config import SPRING_END, SPRING_START, USER_AGENT

OPEN_METEO_ARCHIVE_API_URL = "https://archive-api.open-meteo.com/v1/archive"
CACHE_FILE = Path(".cache/weather_cache.json")


class WeatherDataError(Exception):
    pass


def fetch_spring_temperatures(
    latitude: float, longitude: float, start_year: int, end_year: int
) -> dict[int, float]:
    """Fetching average spring temperature per year from open meteo"""
    with requests.Session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        mean_spring_temperature_by_year = {}
        cache = load_cache(CACHE_FILE)
        try:
            for year in range(start_year, end_year + 1):
                cache_key = f"{year},{latitude},{longitude}"
                if cache.get(cache_key) is not None:
                    mean_spring_temperature_by_year[year] = cache[cache_key]
                    continue

                params = build_meteo_archive_parameters(
                    latitude=latitude,
                    longitude=longitude,
                    start_date=f"{year}-{SPRING_START}",
                    end_date=f"{year}-{SPRING_END}",
                )
                response = session.get(
                    url=OPEN_METEO_ARCHIVE_API_URL, params=params, timeout=30
                )
                response.raise_for_status()
                weather_data = response.json()
                mean_spring_temperature = parse_mean_spring_temperature(
                    data=weather_data
                )
                mean_spring_temperature_by_year[year] = mean_spring_temperature

                cache[cache_key] = mean_spring_temperature
        finally:
            save_cache(data=cache, cache_file=CACHE_FILE)

    return mean_spring_temperature_by_year


def build_meteo_archive_parameters(
    latitude: float, longitude: float, start_date: str, end_date: str
) -> dict:
    """Build params for the request to OpenMeteo to query historic weather data"""
    return {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "daily": "temperature_2m_mean",
    }


def parse_mean_spring_temperature(data: dict) -> float:
    """Return valid rounded mean temperature value"""
    temperatures = data["daily"].get("temperature_2m_mean")
    if not temperatures:
        raise WeatherDataError("Missing daily temperature weather data from OpenMeteo")
    valid_temperatures = [temp for temp in temperatures if temp is not None]
    if not valid_temperatures:
        raise WeatherDataError("No valid temperature data available")
    return round(mean(valid_temperatures), 1)
