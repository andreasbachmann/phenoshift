from collections import defaultdict
import statistics

from phenoshift.models import Occurrence, YearReport

MIN_OBSERVATIONS = 10


def get_yearly_emergence_day_reports(occurrences: list[Occurrence]) -> list[YearReport]:
    """Returns YearReports containing 10th-percentile emergence day"""
    days_by_year = defaultdict(list)
    for occ in occurrences:
        days_by_year[occ.year].append(occ.day_of_year)
        
    year_reports = []
    for year, days in sorted(days_by_year.items()):

        if len(days) < MIN_OBSERVATIONS:
            year_reports.append(YearReport(year=year,
                                           emergence_day=None,
                                           observation_count=len(days),
                                           low_resolution=True))
            continue

        emergence_day = statistics.quantiles(days, n=10)[0]
        year_reports.append(YearReport(year=year,
                                       emergence_day=emergence_day,
                                       observation_count=len(days),
                                       low_resolution=False))
    return year_reports
