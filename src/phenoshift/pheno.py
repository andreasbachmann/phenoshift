import statistics

from phenoshift.models import YearReport, ShiftReport

MIN_OBSERVATIONS = 10
MIN_YEARS = 3

class TooFewValidYearsError(Exception):
    pass

def get_yearly_emergence_day_reports(sighting_days_by_year: dict[int, list[int]]) -> list[YearReport]:
    """Returns YearReports containing 10th-percentile emergence day"""
    year_reports = []
    for year, days in sorted(sighting_days_by_year.items()):
        if len(days) < MIN_OBSERVATIONS:
            year_reports.append(YearReport(year=year,
                                           emergence_day=None,
                                           observation_count=len(days)))
            continue

        emergence_day = statistics.quantiles(days, n=10)[0]
        year_reports.append(YearReport(year=year,
                                       emergence_day=emergence_day,
                                       observation_count=len(days)))
    return year_reports

def get_shift_report(year_reports: list[YearReport],
                     spring_temperatures: dict[int, float]) -> ShiftReport:
    
    temperatures = []
    emergence_days = []
    for report in year_reports:
        if report.emergence_day is not None:
            temperatures.append(spring_temperatures[report.year])
            emergence_days.append(report.emergence_day)
            
    if len(temperatures) < MIN_YEARS:
        raise TooFewValidYearsError("Not enough valid years to calculate a phenological shift trend.")
    
    regression = statistics.linear_regression(temperatures, emergence_days)
    correlation = statistics.correlation(temperatures, emergence_days)
    
    return ShiftReport(temperatures=temperatures,
                       emergence_days=emergence_days,
                       slope=regression.slope,
                       intercept=regression.intercept,
                       correlation=correlation,
                       n_years=len(temperatures))
