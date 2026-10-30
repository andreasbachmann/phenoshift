import pytest
import requests

from phenoshift.gbif import SpeciesNotFoundError, LowConfidenceMatchError, InvalidNameError, NoOccurrencesFoundError
from phenoshift.gbif import parse_taxon, build_species_match_parameters, resolve_name, parse_occurrences
from phenoshift.models import Taxon

#   --- helpers ---
def make_taxon_data(taxon_key: int = 2433753,
                    scientific_name: str = "Lutra lutra (Linnaeus, 1758)",
                    canonical_name: str = "Lutra lutra",
                    rank: str = "SPECIES",
                    match_type: str = "EXACT",
                    confidence: int = 99):

    taxon_data = {
        "usage":
        {
            "key":              taxon_key,
            "name":             scientific_name,
            "canonicalName":    canonical_name,
            "rank":             rank
        },
        "diagnostics":
        {
            "matchType":        match_type,
            "confidence":       confidence
        }
    }
    return taxon_data

def make_occurrence_data(taxon_key: int = 2433753,
                         country: str = "DE",
                         decimal_latitude: float = 62.130396,
                         decimal_longitude: float = 24.511324,
                         year: int = 2026,
                         month: int = 1,
                         day: int = 1,
                         issues: list[str] = ["TAXON_CONCEPT_ID_NOT_FOUND"]):
    occurrence_data = [{
        "taxonKey":         taxon_key,
        "countryCode":      country,
        "decimalLatitude":  decimal_latitude,
        "decimalLongitude": decimal_longitude,
        "year":             year,
        "month":            month,
        "day":              day,
        "issues":           issues
        }]
    return occurrence_data

#   --- tests   ---
def test_parse_taxon_raises_species_not_found_error_match_type():
    data = make_taxon_data(match_type="NONE")
    with pytest.raises(SpeciesNotFoundError):
        parse_taxon(data=data)

def test_parse_taxon_raises_species_not_found_error_rank():
    data = make_taxon_data(rank="GENUS")
    with pytest.raises(SpeciesNotFoundError):
        parse_taxon(data=data)

def test_parse_taxon_raises_low_confidence_match_error():
    data = make_taxon_data(confidence=79)
    with pytest.raises(LowConfidenceMatchError):
        parse_taxon(data=data)

def test_parse_taxon_returns_valid_taxon():
    data = make_taxon_data()
    taxon = parse_taxon(data=data)
    assert taxon == Taxon(taxon_key=2433753, scientific_name="Lutra lutra (Linnaeus, 1758)",
                          canonical_name="Lutra lutra", rank="SPECIES", match_type="EXACT",
                          confidence=99)

def test_build_species_match_parameters_strips_name():
    parameters = build_species_match_parameters(" Lutra lutra ")
    assert parameters == {"scientificName": "Lutra lutra"}

def test_build_species_match_parameters_empty_name_raises_invalid_name_error():
    with pytest.raises(InvalidNameError):
        build_species_match_parameters(name="  ")

def test_resolve_name_returns_valid_taxon(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return
        def json(self):
            return make_taxon_data()
        
    def mock_get(*args, **kwargs):
        return FakeResponse()

    monkeypatch.setattr(requests, "get", mock_get)
    taxon = resolve_name("Lutra lutra")

    assert taxon == Taxon(taxon_key=2433753,
                          scientific_name='Lutra lutra (Linnaeus, 1758)',
                          canonical_name='Lutra lutra',
                          rank='SPECIES',
                          match_type='EXACT',
                          confidence=99)

def test_parse_occurrences_returns_one_valid():
    data = make_occurrence_data()
    occurrence_report = parse_occurrences(records=data) 
    assert len(occurrence_report.occurrences) == 1

def test_parse_occurrences_returns_valid_missing_stats():
    data = make_occurrence_data(month=None) + make_occurrence_data()
    occurrence_report = parse_occurrences(records=data)
    assert len(occurrence_report.occurrences) == 1
    assert occurrence_report.invalid_stats["year"] == 0
    assert occurrence_report.invalid_stats["day"] == 0
    assert occurrence_report.invalid_stats["month"] == 1
    
def test_parse_occurrences_raises_no_occurrences_error():
    data = make_occurrence_data(month=None)
    with pytest.raises(NoOccurrencesFoundError):
        parse_occurrences(records=data)

def test_mean_coordinates_per_occurrence_report():
    data = make_occurrence_data()
    report = parse_occurrences(records=data)
    assert report.mean_coordinates == (62.1, 24.5)