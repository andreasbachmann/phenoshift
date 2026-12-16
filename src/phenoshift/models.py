from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class Taxon:
    taxon_key: int
    scientific_name: str
    canonical_name: str
    rank: str
    match_type: str
    confidence: int


@dataclass(frozen=True)
class SpeciesOccurrences:
    sighting_days_by_year: dict[int, list[int]]
    coordinates: set[tuple[float, float]]

    @property
    def mean_coordinates(self) -> tuple[float, float]:
        latitude_values = [lat for lat, _ in self.coordinates]
        longitude_values = [lon for _, lon in self.coordinates]
        return round(mean(latitude_values), 1), round(mean(longitude_values), 1)

    @property
    def total_count(self) -> int:
        return sum(len(sightings) for sightings in self.sighting_days_by_year.values())


@dataclass(frozen=True)
class AnnualEmergence:
    year: int
    emergence_day: float | None
    observation_count: int


@dataclass(frozen=True)
class PhenologyShift:
    temperatures: list[float]
    emergence_days: list[float]
    slope: float
    intercept: float
    correlation: float
    n_years: int
