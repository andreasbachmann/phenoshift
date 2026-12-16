import statistics

from phenoshift.config import MIN_OBSERVATIONS, MIN_YEARS
from phenoshift.models import AnnualEmergence, PhenologyShift


class TooFewValidYearsError(Exception):
    pass


def calculate_annual_emergences(
    sighting_days_by_year: dict[int, list[int]],
) -> list[AnnualEmergence]:
    """Returns a list of AnnualEmergence containing 10th-percentile emergence day"""
    annual_emergences = []
    for year, days in sorted(sighting_days_by_year.items()):
        if len(days) < MIN_OBSERVATIONS:
            annual_emergences.append(
                AnnualEmergence(
                    year=year, emergence_day=None, observation_count=len(days)
                )
            )
            continue

        emergence_day = statistics.quantiles(days, n=10)[0]
        annual_emergences.append(
            AnnualEmergence(
                year=year, emergence_day=emergence_day, observation_count=len(days)
            )
        )
    return annual_emergences


def calculate_phenology_shift(
    annual_emergences: list[AnnualEmergence], spring_temperatures: dict[int, float]
) -> PhenologyShift:

    temperatures = []
    emergence_days = []
    for annual_emergence in annual_emergences:
        if annual_emergence.emergence_day is not None:
            temperatures.append(spring_temperatures[annual_emergence.year])
            emergence_days.append(annual_emergence.emergence_day)

    if len(temperatures) < MIN_YEARS:
        raise TooFewValidYearsError(
            "Not enough valid years to calculate a phenological shift trend."
        )

    regression = statistics.linear_regression(temperatures, emergence_days)
    correlation = statistics.correlation(temperatures, emergence_days)

    return PhenologyShift(
        temperatures=temperatures,
        emergence_days=emergence_days,
        slope=regression.slope,
        intercept=regression.intercept,
        correlation=correlation,
        n_years=len(temperatures),
    )
