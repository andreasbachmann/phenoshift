import pytest

from phenoshift.weather import WeatherDataError, parse_mean_spring_temperature


def make_weather_data(temperatures: list | None = None):
    if temperatures is None:
        temperatures = [15.3, 14.9]
    weather_data = {"daily": {"temperature_2m_mean": temperatures}}
    return weather_data


def test_parse_mean_spring_temperature_excludes_none():
    weather_data = make_weather_data(temperatures=[10.0, None, 20.0])
    mean_temperature = parse_mean_spring_temperature(data=weather_data)
    assert mean_temperature == 15.0


def test_parse_mean_spring_temperatures_rejects_empty_daily_temperatures():
    weather_data = make_weather_data(temperatures=[])
    with pytest.raises(WeatherDataError):
        parse_mean_spring_temperature(data=weather_data)


def test_parse_mean_spring_temperatures_rejects_only_none_values():
    weather_data = make_weather_data(temperatures=[None, None])
    with pytest.raises(WeatherDataError):
        parse_mean_spring_temperature(data=weather_data)
