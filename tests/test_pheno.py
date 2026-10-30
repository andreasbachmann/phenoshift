from phenoshift.models import Occurrence
from phenoshift.pheno import get_yearly_emergence_day_reports

def make_occurrence(
    taxon_key: int = 2433753,
    country: str = "DE",
    decimal_latitude: float = 62.130396,
    decimal_longitude: float = 24.511324,
    year: int = 2026,
    month: int = 1,
    day: int = 1,
    issues: list = []
):

    return Occurrence(taxon_key=taxon_key,
                      country=country,
                      latitude=decimal_latitude,
                      longitude=decimal_longitude,
                      year=year, month=month, day=day,
                      issues=issues)
    
def test_get_yearly_emergence_low_resolution_flag():
    
    occurrences = [make_occurrence(day=day) for day in range(1, 11)]
    reports = get_yearly_emergence_day_reports(occurrences=occurrences)
    
    assert len(reports) == 1
    assert isinstance(reports[0].emergence_day, float)
    assert reports[0].low_resolution == False
        
def test_get_yearly_emergence_low_resolution_flag_off():
    
    occurrences = [make_occurrence(day=day) for day in range(1, 5)]
    reports = get_yearly_emergence_day_reports(occurrences=occurrences)
    
    assert reports[0].low_resolution == True
        
