from itertools import repeat
from pathlib import Path

import time
import requests

from phenoshift.models import Taxon, SpeciesOccurrences
from phenoshift.cache import load_cache, save_cache

GBIF_MATCH_SPECIES_API_URL = "https://api.gbif.org/v2/species/match"
GBIF_SEARCH_OCCURRENCE_API_URL = "https://api.gbif.org/v1/occurrence/search"
MIN_CONFIDENCE = 80
PAGE_SIZE = 100
MAX_PAGES_PER_YEAR = 5
USER_AGENT = "phenoshift/0.1.0 (contact: github.prolonged@turinturambar.com)"
CACHE_FILE = Path(".occurrence_cache.json")


class GBIFError(Exception):
    pass


class InvalidNameError(GBIFError):
    pass


class SpeciesNotFoundError(GBIFError):
    pass


class LowConfidenceMatchError(GBIFError):
    pass


class NoOccurrencesFoundError(GBIFError):
    pass


def fetch_occurrences(
    taxon: Taxon, country: str, start_year: int, end_year: int
) -> SpeciesOccurrences:

    raw_data_by_year = {}
    cache = load_cache(CACHE_FILE)
    with requests.session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        try:
            for year in range(start_year, end_year + 1):
                cache_key = f"{taxon.taxon_key},{country},{year}"
                if cache.get(cache_key) is not None:
                    raw_data_by_year[year] = cache[cache_key]
                    continue
                data = _fetch_year_occurrences(
                    session=session,
                    taxon_key=taxon.taxon_key,
                    country=country,
                    year=year,
                )
                slim_data = _slim_occurrence_data(data=data)
                raw_data_by_year[year] = slim_data
                cache[cache_key] = slim_data
                time.sleep(0.2)
        finally:
            save_cache(data=cache, cache_file=CACHE_FILE)

    return parse_occurrences(raw_data_by_year=raw_data_by_year)


def _slim_occurrence_data(data: dict) -> dict:
    slim_results = []
    for res in data["results"]:
        slim = {
            "decimalLatitude": res.get("decimalLatitude"),
            "decimalLongitude": res.get("decimalLongitude"),
        }
        if None in slim.values():
            continue
        slim_results.append(slim)
    return {"results": slim_results, "facets": data["facets"]}


def _fetch_year_occurrences(
    session: requests.Session, taxon_key: int, country: str, year: int
) -> dict:
    params = build_occurrences_search_parameters(
        taxon_key=taxon_key, country=country, year=year
    )
    response = session.get(
        url=GBIF_SEARCH_OCCURRENCE_API_URL, params=params, timeout=30
    )
    response.raise_for_status()
    return response.json()


def parse_occurrences(raw_data_by_year: dict[int, dict]) -> SpeciesOccurrences:
    """Filter occurrences based on principles"""
    coordinates: set[tuple[float, float]] = set()
    sighting_days_by_year = {}
    for year, data in raw_data_by_year.items():
        for res in data["results"]:
            decimal_latitude = round(res["decimalLatitude"], 2)
            decimal_longitude = round(res["decimalLongitude"], 2)
            coordinates.add((decimal_latitude, decimal_longitude))

        days = []
        if data["facets"]:
            for counts in data["facets"][0]["counts"]:
                day = int(counts["name"])
                count = counts["count"]
                days.extend(repeat(day, count))

        sighting_days_by_year[year] = days

    if not coordinates:
        raise NoOccurrencesFoundError("No available occurrences for this search found")

    return SpeciesOccurrences(
        sighting_days_by_year=sighting_days_by_year, coordinates=coordinates
    )


def resolve_name(name: str) -> Taxon:
    """Resolves the name of a particular species,
    saves key data inside the Taxon dataclass"""
    params = build_species_match_parameters(name=name)
    headers = {"USER-AGENT": USER_AGENT}
    response = requests.get(
        headers=headers, url=GBIF_MATCH_SPECIES_API_URL, params=params, timeout=30
    )
    response.raise_for_status()
    data = response.json()
    return parse_taxon(data=data)


def build_occurrences_search_parameters(
    taxon_key: int, country: str, year: int
) -> dict:
    """Builds the params dict to hand off to requests.get,
    with all necessary filters for the occurrences search"""
    parameters = {}
    parameters["taxonKey"] = taxon_key
    parameters["country"] = country
    parameters["year"] = year
    parameters["occurrenceStatus"] = "PRESENT"
    parameters["basisOfRecord"] = [
        "OBSERVATION",
        "HUMAN_OBSERVATION",
        "MACHINE_OBSERVATION",
    ]
    parameters["hasCoordinate"] = True
    parameters["hasGeospatialIssue"] = False
    parameters["facet"] = "startDayOfYear"
    parameters["facetLimit"] = 366
    parameters["limit"] = PAGE_SIZE
    return parameters


def build_species_match_parameters(name: str) -> dict:
    """Builds the params dict to hand off to requests.get,
    with all necessary filters for the species match"""
    parameters = {}

    if not isinstance(name, str):
        raise InvalidNameError(
            "Invalid species name was given. Please provide a valid species name."
        )

    name = name.strip()

    if name == "":
        raise InvalidNameError(
            "Invalid species name was given. Please provide a valid species name."
        )

    parameters["scientificName"] = name
    return parameters


def parse_taxon(data: dict) -> Taxon:
    """Creates and returns a valid Taxon dataclass for the matched species"""
    match_type = data["diagnostics"]["matchType"]
    if match_type == "NONE":
        raise SpeciesNotFoundError(
            "No species found with given name. Are you sure it's spelled correctly?"
        )

    taxon_key = int(data["usage"]["key"])
    scientific_name = data["usage"]["name"]
    canonical_name = data["usage"]["canonicalName"]
    rank = data["usage"]["rank"]
    confidence = int(data["diagnostics"]["confidence"])

    if rank not in ["SPECIES", "SUBSPECIES"]:
        raise SpeciesNotFoundError(
            f"Only found {rank} {canonical_name}, not a species."
        )

    if confidence < MIN_CONFIDENCE:
        raise LowConfidenceMatchError(
            f"Confidence of match not high enough. Found {canonical_name}"
        )

    taxon = Taxon(
        taxon_key=taxon_key,
        scientific_name=scientific_name,
        canonical_name=canonical_name,
        rank=rank,
        match_type=match_type,
        confidence=confidence,
    )
    return taxon
