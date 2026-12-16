import json
from pathlib import Path


def save_cache(data: dict, cache_file: Path) -> None:
    """Saves cache to disk"""
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    with open(cache_file, mode="w", encoding="UTF-8") as file:
        json.dump(data, file, indent=2, sort_keys=True)


def load_cache(cache_file: Path) -> dict:
    """Load cache if already existing, otherwise return empty cache"""
    if not cache_file.exists():
        return {}

    with open(cache_file, mode="r", encoding="UTF-8") as file:
        cache = json.load(file)
    return cache
