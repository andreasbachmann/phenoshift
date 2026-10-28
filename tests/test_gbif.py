import pytest
import requests

from phenoshift.gbif import SpeciesNotFoundError, LowConfidenceMatchError, InvalidNameError, create_taxon, build_parameters, resolve_name
from phenoshift.models import Taxon

def test_create_taxon_raises_species_not_found_error_match_type():
    data = {
        "diagnostics": {
            "matchType": "NONE",
            "issues": [],
            "confidence": 100,
            "timeTaken": 0,
            "timings": {
                "sciNameMatch": 0
            }
        },
        "synonym": "false"
    }
    with pytest.raises(SpeciesNotFoundError):
        create_taxon(data=data)

def test_create_taxon_raises_species_not_found_error_rank():
    data = {
        "usage": {
            "key": "8226627",
            "name": "Lutra Brisson, 1762",
            "canonicalName": "Lutra",
            "authorship": "Brisson, 1762",
            "rank": "GENUS",
            "code": "ZOOLOGICAL",
            "status": "ACCEPTED",
            "type": "SCIENTIFIC",
            "formattedName": "<i>Lutra</i> Brisson, 1762"
        },
        "classification": [
            {
                "key": "1",
                "name": "Animalia",
                "rank": "KINGDOM"
            },
            {
                "key": "44",
                "name": "Chordata",
                "rank": "PHYLUM"
            },
            {
                "key": "359",
                "name": "Mammalia",
                "rank": "CLASS"
            },
            {
                "key": "732",
                "name": "Carnivora",
                "rank": "ORDER"
            },
            {
                "key": "5307",
                "name": "Mustelidae",
                "rank": "FAMILY"
            },
            {
                "key": "8226627",
                "name": "Lutra",
                "rank": "GENUS"
            }
        ],
        "diagnostics": {
            "matchType": "HIGHERRANK",
            "confidence": 92,
            "timeTaken": 4,
            "timings": {
                "sciNameMatch": 5
            }
        },
        "synonym": "false",
        "left": 1126700,
        "right": 1126730
    }

    with pytest.raises(SpeciesNotFoundError):
        create_taxon(data=data)

def test_create_taxon_raises_low_confidence_match_error():
    data = {
        "usage": {
            "key": "2433753",
            "name": "Lutra lutra (Linnaeus, 1758)",
            "canonicalName": "Lutra lutra",
            "authorship": "(Linnaeus, 1758)",
            "rank": "SPECIES",
            "code": "ZOOLOGICAL",
            "status": "ACCEPTED",
            "genericName": "Lutra",
            "specificEpithet": "lutra",
            "type": "SCIENTIFIC",
            "formattedName": "<i>Lutra</i> <i>lutra</i> (Linnaeus, 1758)"
        },
        "classification": [
            {
                "key": "1",
                "name": "Animalia",
                "rank": "KINGDOM"
            },
            {
                "key": "44",
                "name": "Chordata",
                "rank": "PHYLUM"
            },
            {
                "key": "359",
                "name": "Mammalia",
                "rank": "CLASS"
            },
            {
                "key": "732",
                "name": "Carnivora",
                "rank": "ORDER"
            },
            {
                "key": "5307",
                "name": "Mustelidae",
                "rank": "FAMILY"
            },
            {
                "key": "8226627",
                "name": "Lutra",
                "rank": "GENUS"
            },
            {
                "key": "2433753",
                "name": "Lutra lutra",
                "rank": "SPECIES"
            }
        ],
        "diagnostics": {
            "matchType": "EXACT",
            "confidence": 79,
            "timeTaken": 5,
            "timings": {
                "nameNRank": 0,
                "sciNameMatch": 6,
                "nameParse": 0,
                "luceneMatch": 6
            }
        },
        "additionalStatus": [
            {
                "clbDatasetKey": "53131",
                "datasetAlias": "IUCN",
                "datasetKey": "19491596-35ae-4a91-9a98-85cf505f1bd3",
                "status": "NEAR_THREATENED",
                "statusCode": "NT",
                "sourceId": "12419"
            }
        ],
        "synonym": "false",
        "left": 1126716,
        "right": 1126729
    }

    with pytest.raises(LowConfidenceMatchError):
        create_taxon(data=data)

def test_create_taxon_returns_valid_taxon():
    data = {
        "usage": {
            "key": "2433753",
            "name": "Lutra lutra (Linnaeus, 1758)",
            "canonicalName": "Lutra lutra",
            "authorship": "(Linnaeus, 1758)",
            "rank": "SPECIES",
            "code": "ZOOLOGICAL",
            "status": "ACCEPTED",
            "genericName": "Lutra",
            "specificEpithet": "lutra",
            "type": "SCIENTIFIC",
            "formattedName": "<i>Lutra</i> <i>lutra</i> (Linnaeus, 1758)"
        },
        "classification": [
            {
                "key": "1",
                "name": "Animalia",
                "rank": "KINGDOM"
            },
            {
                "key": "44",
                "name": "Chordata",
                "rank": "PHYLUM"
            },
            {
                "key": "359",
                "name": "Mammalia",
                "rank": "CLASS"
            },
            {
                "key": "732",
                "name": "Carnivora",
                "rank": "ORDER"
            },
            {
                "key": "5307",
                "name": "Mustelidae",
                "rank": "FAMILY"
            },
            {
                "key": "8226627",
                "name": "Lutra",
                "rank": "GENUS"
            },
            {
                "key": "2433753",
                "name": "Lutra lutra",
                "rank": "SPECIES"
            }
        ],
        "diagnostics": {
            "matchType": "EXACT",
            "confidence": 99,
            "timeTaken": 5,
            "timings": {
                "nameNRank": 0,
                "sciNameMatch": 6,
                "nameParse": 0,
                "luceneMatch": 6
            }
        },
        "additionalStatus": [
            {
                "clbDatasetKey": "53131",
                "datasetAlias": "IUCN",
                "datasetKey": "19491596-35ae-4a91-9a98-85cf505f1bd3",
                "status": "NEAR_THREATENED",
                "statusCode": "NT",
                "sourceId": "12419"
            }
        ],
        "synonym": "false",
        "left": 1126716,
        "right": 1126729
    }

    taxon = create_taxon(data=data)
    assert taxon == Taxon(taxon_key=2433753, scientific_name="Lutra lutra (Linnaeus, 1758)",
                          canonical_name="Lutra lutra", rank="SPECIES", match_type="EXACT",
                          confidence=99)

def test_build_parameters_strips_name():
    parameters = build_parameters(" Lutra lutra ")
    assert parameters == {"scientificName": "Lutra lutra"}

def test_build_parameters_empty_name_raises_invalid_name_error():
    with pytest.raises(InvalidNameError):
        parameters = build_parameters(name="  ")

def test_resolve_name_returns_valid_taxon(monkeypatch):

    class FakeResponse:

        def raise_for_status(self):
            return

        def json(self):
            return {
                    "usage": {
                        "key": "2433753",
                        "name": "Lutra lutra (Linnaeus, 1758)",
                        "canonicalName": "Lutra lutra",
                        "authorship": "(Linnaeus, 1758)",
                        "rank": "SPECIES",
                        "code": "ZOOLOGICAL",
                        "status": "ACCEPTED",
                        "genericName": "Lutra",
                        "specificEpithet": "lutra",
                        "type": "SCIENTIFIC",
                        "formattedName": "<i>Lutra</i> <i>lutra</i> (Linnaeus, 1758)"
                    },
                    "classification": [
                        {
                            "key": "1",
                            "name": "Animalia",
                            "rank": "KINGDOM"
                        },
                        {
                            "key": "44",
                            "name": "Chordata",
                            "rank": "PHYLUM"
                        },
                        {
                            "key": "359",
                            "name": "Mammalia",
                            "rank": "CLASS"
                        },
                        {
                            "key": "732",
                            "name": "Carnivora",
                            "rank": "ORDER"
                        },
                        {
                            "key": "5307",
                            "name": "Mustelidae",
                            "rank": "FAMILY"
                        },
                        {
                            "key": "8226627",
                            "name": "Lutra",
                            "rank": "GENUS"
                        },
                        {
                            "key": "2433753",
                            "name": "Lutra lutra",
                            "rank": "SPECIES"
                        }
                    ],
                    "diagnostics": {
                        "matchType": "EXACT",
                        "confidence": 99,
                        "timeTaken": 7,
                        "timings": {
                            "nameNRank": 0,
                            "sciNameMatch": 8,
                            "nameParse": 1,
                            "luceneMatch": 7
                        }
                    },
                    "additionalStatus": [
                        {
                            "clbDatasetKey": "53131",
                            "datasetAlias": "IUCN",
                            "datasetKey": "19491596-35ae-4a91-9a98-85cf505f1bd3",
                            "status": "NEAR_THREATENED",
                            "statusCode": "NT",
                            "sourceId": "12419"
                        }
                    ],
                    "synonym": "false",
                    "left": 1126716,
                    "right": 1126729
                }
        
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