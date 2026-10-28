from dataclasses import dataclass

@dataclass(frozen=True)
class Taxon:
    taxon_key:          int
    scientific_name:    str
    canonical_name:     str
    rank:               str
    match_type:         str
    confidence:         int