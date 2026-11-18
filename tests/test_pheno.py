import pytest

from phenoshift.pheno import get_yearly_emergence_day_reports, get_shift_report, MIN_OBSERVATIONS, TooFewValidYearsError
from phenoshift.models import YearReport

def make_year_report(
    year: int = 2026,
    emergence_day: int = 100,
    observation_count: int = 50
    ) -> YearReport:
    report = YearReport(
        year=year,
        emergence_day=emergence_day,
        observation_count=observation_count)
    return report

def test_yearly_emergence_day_reports_too_few_observations():
    sighting_day_by_years = {2026: [1] * (MIN_OBSERVATIONS - 1)}
    report = get_yearly_emergence_day_reports(sighting_days_by_year=sighting_day_by_years)
    assert report[0].emergence_day is None
 
def test_yearly_emergence_day_reports_valid():
    sighting_day_by_year = {2026: [1] * MIN_OBSERVATIONS}
    report = get_yearly_emergence_day_reports(sighting_days_by_year=sighting_day_by_year)
    assert isinstance(report[0].emergence_day, float)

def test_get_shift_report():
    year_reports = [make_year_report(year=2024),
                    make_year_report(year=2025),
                    make_year_report(year=2026, emergence_day=None)]
    spring_temperatures = {2024: 4.0, 2025: 5.0, 2026: 6.0}
    with pytest.raises(TooFewValidYearsError):
        shift_report = get_shift_report(year_reports=year_reports,
                                        spring_temperatures=spring_temperatures)