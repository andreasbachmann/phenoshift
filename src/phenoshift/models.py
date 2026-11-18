from dataclasses import dataclass
from statistics import mean

@dataclass(frozen=True)
class Taxon:
    taxon_key:          int
    scientific_name:    str
    canonical_name:     str
    rank:               str
    match_type:         str
    confidence:         int


@dataclass(frozen=True)
class OccurrenceReport:
    sighting_days_by_year: dict[int, list[int]]
    coordinates: set[tuple[float, float]]
    
    @property
    def mean_coordinates(self) -> tuple[float, float]:
        latitude_values = [coord[0] for coord in self.coordinates]
        longitude_values = [coord[1] for coord in self.coordinates]
        return round(mean(latitude_values), 1), round(mean(longitude_values), 1)
    
    @property
    def total_occurrences(self) -> int:
        total = []
        for days in self.sighting_days_by_year.values():
            total.extend(days)
        return len(total)


@dataclass(frozen=True)
class YearReport:
    year:               int
    emergence_day:      float | None
    observation_count:  int
    
@dataclass(frozen=True)
class ShiftReport:
    temperatures:       list[float]
    emergence_days:     list[int]
    slope:              float
    intercept:          float
    correlation:        float
    n_years:            int
