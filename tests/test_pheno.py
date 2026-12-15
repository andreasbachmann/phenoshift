import pytest

from phenoshift.pheno import (
    calculate_annual_emergences,
    calculate_phenology_shift,
    MIN_OBSERVATIONS,
    TooFewValidYearsError,
)
from phenoshift.models import AnnualEmergence


def create_annual_emergence(
    year: int = 2026, emergence_day: float = 100.0, observation_count: int = 50
) -> AnnualEmergence:
    annual_emergence = AnnualEmergence(
        year=year, emergence_day=emergence_day, observation_count=observation_count
    )
    return annual_emergence


def test_annual_emergence_handles_too_few_observations():
    sighting_day_by_years = {2026: [1] * (MIN_OBSERVATIONS - 1)}
    annual_emergences = calculate_annual_emergences(
        sighting_days_by_year=sighting_day_by_years
    )
    assert annual_emergences[0].emergence_day is None


def test_annual_emergence_reports_valid_emergence_day():
    sighting_day_by_year = {2026: [1] * MIN_OBSERVATIONS}
    annual_emergences = calculate_annual_emergences(
        sighting_days_by_year=sighting_day_by_year
    )
    assert isinstance(annual_emergences[0].emergence_day, float)


def test_calculate_phenology_shift_raises_on_too_few_valid_years():
    annual_emergences = [
        create_annual_emergence(year=2024),
        create_annual_emergence(year=2025),
        create_annual_emergence(year=2026, emergence_day=None),
    ]
    spring_temperatures = {2024: 4.0, 2025: 5.0, 2026: 6.0}
    with pytest.raises(TooFewValidYearsError):
        calculate_phenology_shift(
            annual_emergences=annual_emergences, spring_temperatures=spring_temperatures
        )
