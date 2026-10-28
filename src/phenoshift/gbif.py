import requests

from phenoshift.models import Taxon

GBIF_MATCH_SPECIES_API_URL = "https://api.gbif.org/v2/species/match"
MIN_CONFIDENCE = 80

class GBIFError(Exception):
    pass

class InvalidNameError(GBIFError):
    pass

class SpeciesNotFoundError(GBIFError):
    pass

class LowConfidenceMatchError(GBIFError):
    pass

def get_annual_emergence() -> int:

    return 1

def resolve_name(name: str) -> Taxon:
    """Resolves the name of a particular species,
    saves key data inside the Taxon dataclass"""
    params = build_parameters(name=name)
    response = requests.get(url=GBIF_MATCH_SPECIES_API_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()
    return create_taxon(data=data)

def build_parameters(name: str) -> dict:
    """Builds the params dict to hand off to requests.get with all necessary filters"""
    parameters = {}

    if not isinstance(name, str):
        raise InvalidNameError("Invalid species name was given. Please provide a valid species name.")

    name = name.strip()

    if name == "":
        raise InvalidNameError("Invalid species name was given. Please provide a valid species name.")
    
    parameters["scientificName"] = name
    return parameters

def create_taxon(data: dict) -> Taxon:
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