from dataclasses import dataclass
import datetime


@dataclass(frozen=True)
class Taxon:
    taxon_key:          int
    scientific_name:    str
    canonical_name:     str
    rank:               str
    match_type:         str
    confidence:         int


@dataclass(frozen=True)
class Occurrence:
    taxon_key:          int
    country:            str
    latitude:           float
    longitude:          float
    year:               int
    month:              int
    day:                int
    issues:             list[str]

    @property
    def day_of_year(self) -> int:
        return datetime.date(year=self.year, month=self.month, day=self.day).timetuple().tm_yday


@dataclass(frozen=True)
class OccurrenceReport:
    occurrences:        list[Occurrence]
    invalid_stats:      dict


@dataclass(frozen=True)
class YearReport:
    year:               int
    emergence_day:      float | None
    observation_count:  int
    low_resolution:     bool
