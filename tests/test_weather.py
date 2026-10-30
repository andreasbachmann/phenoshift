from phenoshift.weather import fetch_spring_temperatures, build_meteo_archive_parameters, load_cache, save_cache, parse_mean_spring_temperature

def make_weather_data(temperatures: list = [15.3, 14.9]):
    weather_data = {"daily":
        {
            "temperature_2m_mean": temperatures
        }
    }
    return weather_data
    
def test_parse_mean_spring_temperature_excludes_none():
    weather_data = make_weather_data(temperatures=[10.0, None, 20.0])
    mean_temperature = parse_mean_spring_temperature(data=weather_data)
    assert mean_temperature == 15.0
    
def test_load_cache_missing_file_returns_empty_dict(tmp_path):
    assert load_cache(cache_file=tmp_path / "missing.json") == {}
    
def test_save_and_load_cache(tmp_path):
    test_file = tmp_path / "cache.json"
    save_cache(data={"2022,51.1,10.4": 9.6}, cache_file=test_file)
    assert load_cache(cache_file=test_file) == {"2022,51.1,10.4": 9.6}