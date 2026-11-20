from pathlib import Path
import json

def save_cache(data: dict, cache_file: Path):
    """Saves cache to disk"""
    with open(cache_file, mode="w", encoding="UTF-8") as file:
        json.dump(data, file, indent=2, sort_keys=True)
    

def load_cache(cache_file: Path) -> dict:
    """Load cache if already existing, otherwise return empty cache"""
    if not cache_file.exists():
        return {}
        
    with open(cache_file, mode="r", encoding="UTF-8") as file:
        cache = json.load(file)     
    return cache