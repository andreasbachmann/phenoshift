from collections import defaultdict

import requests

from phenoshift.models import Taxon, Occurrence, OccurrenceReport

GBIF_MATCH_SPECIES_API_URL = "https://api.gbif.org/v2/species/match"
GBIF_SEARCH_OCCURRENCE_API_URL = "https://api.gbif.org/v1/occurrence/search"
MIN_CONFIDENCE = 80
PAGE_SIZE = 300
MAX_RECORDS_PER_YEAR = 300
USER_AGENT = "phenoshift/0.1.0 (contact: github.prolonged@turinturambar.com)"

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

def fetch_occurrences(taxon: Taxon, country: str,
                    start_year: int, end_year: int) -> OccurrenceReport:
    
    records = []
    with requests.session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        for year in range(start_year, end_year + 1):
            offset = 0
            while offset < MAX_RECORDS_PER_YEAR:
                params = build_occurrences_search_parameters(
                    taxon_key=taxon.taxon_key,
                    country=country,
                    year=year,
                    offset=offset)
                response = session.get(url=GBIF_SEARCH_OCCURRENCE_API_URL, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()
                
                records.extend(data["results"])
                offset += len(data["results"])

                if data["endOfRecords"]:
                    break

    return parse_occurrences(records=records)

def parse_occurrences(records: list[dict]) -> OccurrenceReport:
    """Filter occurrences based on principles"""
    valid_occurrences = []
    invalid_occurrence_stats = defaultdict(int)

    for record in records:
        if not record.get("year"):
            invalid_occurrence_stats["year"] += 1
            continue
        if not record.get("month"):
            invalid_occurrence_stats["month"] += 1
            continue
        if not record.get("day"):
            invalid_occurrence_stats["day"] += 1
            continue

        issues = []
        if record.get("issues") is not None:
            issues = record["issues"]

        year, month, day = record["year"], record["month"], record["day"]

        valid_occurrence = Occurrence(taxon_key=record["taxonKey"],
                                      country=record["countryCode"],
                                      latitude=record["decimalLatitude"],
                                      longitude=record["decimalLongitude"],
                                      year=year, month=month, day=day,
                                      issues=issues)
        valid_occurrences.append(valid_occurrence)
        
    if len(valid_occurrences) == 0:
        raise NoOccurrencesFoundError("No available occurrences for this search found")

    report = OccurrenceReport(occurrences=valid_occurrences,
                              invalid_stats=invalid_occurrence_stats)
    return report
    

def resolve_name(name: str) -> Taxon:
    """Resolves the name of a particular species,
    saves key data inside the Taxon dataclass"""
    params = build_species_match_parameters(name=name)
    headers = {"USER-AGENT": USER_AGENT}
    response = requests.get(headers=headers, url=GBIF_MATCH_SPECIES_API_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    return parse_taxon(data=data)

def build_occurrences_search_parameters(taxon_key: int, country: str,
                                        year: int, offset: int,) -> dict:
    """Builds the params dict to hand off to requests.get,
        with all necessary filters for the occurrences search"""
    parameters = {}
    parameters["taxonKey"]          = taxon_key
    parameters["country"]           = country
    parameters["year"]              = year
    parameters["occurrenceStatus"]  = "PRESENT"
    parameters["basisOfRecord"]     = ["OBSERVATION", "HUMAN_OBSERVATION", "MACHINE_OBSERVATION"]
    parameters["hasCoordinate"]     = True
    parameters["offset"]            = offset
    parameters["limit"]             = PAGE_SIZE
    return parameters

def build_species_match_parameters(name: str) -> dict:
    """Builds the params dict to hand off to requests.get,
    with all necessary filters for the species match"""
    parameters = {}

    if not isinstance(name, str):
        raise InvalidNameError("Invalid species name was given. Please provide a valid species name.")

    name = name.strip()

    if name == "":
        raise InvalidNameError("Invalid species name was given. Please provide a valid species name.")
    
    parameters["scientificName"] = name
    return parameters

def parse_taxon(data: dict) -> Taxon:
    """Creates and returns a valid Taxon dataclass for the matched species"""
    match_type = data["diagnostics"]["matchType"]
    if match_type == "NONE":
        raise SpeciesNotFoundError("No species found with given name. Are you sure it's spelled correctly?")

    taxon_key = int(data["usage"]["key"])
    scientific_name = data["usage"]["name"]
    canonical_name = data["usage"]["canonicalName"]
    rank = data["usage"]["rank"]
    confidence = int(data["diagnostics"]["confidence"])

    if rank not in ["SPECIES", "SUBSPECIES"]:
        raise SpeciesNotFoundError(f"Only found {rank} {canonical_name}, not a species.")

    if confidence < MIN_CONFIDENCE:
        raise LowConfidenceMatchError(f"Confidence of match not high enough. Found {canonical_name}")

    taxon = Taxon(taxon_key=taxon_key,
                  scientific_name=scientific_name,
                  canonical_name=canonical_name,
                  rank=rank,
                  match_type=match_type,
                  confidence=confidence)
    return taxon