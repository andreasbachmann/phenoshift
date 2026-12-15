import pytest
import requests

from phenoshift.gbif import (
    SpeciesNotFoundError,
    LowConfidenceMatchError,
    InvalidNameError,
    NoOccurrencesFoundError,
)
from phenoshift.gbif import (
    parse_taxon,
    build_species_match_parameters,
    resolve_name,
    parse_occurrences,
    _slim_occurrence_data,
)
from phenoshift.models import Taxon


#   --- helpers ---
def make_taxon_data(
    taxon_key: int = 2433753,
    scientific_name: str = "Lutra lutra (Linnaeus, 1758)",
    canonical_name: str = "Lutra lutra",
    rank: str = "SPECIES",
    match_type: str = "EXACT",
    confidence: int = 99,
):

    taxon_data = {
        "usage": {
            "key": taxon_key,
            "name": scientific_name,
            "canonicalName": canonical_name,
            "rank": rank,
        },
        "diagnostics": {"matchType": match_type, "confidence": confidence},
    }
    return taxon_data


def make_gbif_data_by_year(
    start_year: int = 2020,
    end_year: int = 2026,
    decimal_latitude: float = 51.82,
    decimal_longitude: float = 7.16,
    day: int = 20,
    count: int = 5,
) -> dict[int, dict]:
    gbif_data = {}
    for year in range(start_year, end_year + 1):
        gbif_data[year] = {
            "results": [
                {
                    "decimalLatitude": decimal_latitude,
                    "decimalLongitude": decimal_longitude,
                }
            ],
            "facets": [
                {
                    "field": "START_DAY_OF_YEAR",
                    "counts": [{"name": str(day), "count": count}],
                }
            ],
        }
    return gbif_data


def create_year_data(
    results: list[dict] | None = None, facets: list[dict] | None = None
) -> dict:
    if results is None:
        results = [{"decimalLatitude": 51.8, "decimalLongitude": 7.2}]
    if facets is None:
        facets = [{"field": "START_DAY_OF_YEAR", "counts": []}]
    return {"results": results, "facets": facets}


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
    assert taxon == Taxon(
        taxon_key=2433753,
        scientific_name="Lutra lutra (Linnaeus, 1758)",
        canonical_name="Lutra lutra",
        rank="SPECIES",
        match_type="EXACT",
        confidence=99,
    )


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

    assert taxon == Taxon(
        taxon_key=2433753,
        scientific_name="Lutra lutra (Linnaeus, 1758)",
        canonical_name="Lutra lutra",
        rank="SPECIES",
        match_type="EXACT",
        confidence=99,
    )


def test_parse_occurrences_returns_one_valid():
    data = make_gbif_data_by_year()
    report = parse_occurrences(raw_data_by_year=data)
    assert report.sighting_days_by_year[2026] == [20, 20, 20, 20, 20]
    assert report.total_count == 35


def test_parse_occurrences_raises_no_occurrences_error():
    data = {2026: {"results": [], "facets": []}}
    with pytest.raises(NoOccurrencesFoundError):
        parse_occurrences(raw_data_by_year=data)


def test_mean_coordinates_per_occurrence_report():
    data = make_gbif_data_by_year()
    report = parse_occurrences(raw_data_by_year=data)
    assert report.mean_coordinates == (51.8, 7.2)


def test_slim_occurrence_data():
    raw = create_year_data()
    raw["results"][0]["recordedBy"] = "Joe"

    result = _slim_occurrence_data(data=raw)
    assert result["facets"] == raw["facets"]
    assert result["results"] == [
        {
            "decimalLatitude": 51.8,
            "decimalLongitude": 7.2,
        }
    ]


def test_slim_occurrence_data_skips_missing_coordinates():
    raw = create_year_data()
    raw["results"].append({"decimalLatitude": 52.8})
    result = _slim_occurrence_data(data=raw)
    assert result["results"] == [raw["results"][0]]
