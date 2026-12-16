from statistics import mean
from datetime import timedelta, date

from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich import box

from phenoshift.models import Taxon, AnnualEmergence, PhenologyShift

WARMING_COLORS = [
    "#1d6fb8",
    "#3b8fd9",
    "#6baed6",
    "#abd0e6",
    "#e8e8e8",
    "#fcbba1",
    "#fb6a4a",
    "#e6392e",
    "#c1121f",
]
TIMELINE_WIDTH = 40


def display_results(
    console: Console,
    taxon: Taxon,
    annual_emergences: list[AnnualEmergence],
    temperatures: dict[int, float],
    phenology_shift: PhenologyShift,
) -> None:

    mean_temperature = mean(temperatures.values())
    max_temperature_offset = max(
        abs(t - mean_temperature) for t in temperatures.values()
    )

    days = [e.emergence_day for e in annual_emergences if e.emergence_day is not None]
    min_day = min(days)
    max_day = max(days)
    table = Table(box=box.SIMPLE_HEAD)
    table.add_column("year")
    table.add_column("spring temp °C (offset)")
    table.add_column("emergence day timeline")
    table.add_column("occurrence count", justify="right")

    for annual_emergence in annual_emergences:
        temperature = temperatures[annual_emergence.year]
        temperature_offset = temperatures[annual_emergence.year] - mean_temperature
        color = get_warming_stripe_color(
            offset=temperature_offset, max_offset=max_temperature_offset
        )

        row_year = f"{annual_emergence.year}"
        row_temp = f"[{color}]█[/{color}]   {temperature:5.1f}   ({round(temperature_offset, 1) + 0.0:+5.1f})"
        row_timeline = f"[dim]{' ' * (TIMELINE_WIDTH // 2)}no data[/dim]"
        if annual_emergence.emergence_day is not None:
            if max_day == min_day:
                position = TIMELINE_WIDTH // 2
            else:
                position = round(
                    (annual_emergence.emergence_day - min_day)
                    / (max_day - min_day)
                    * TIMELINE_WIDTH
                )
            row_timeline = f"{' ' * position}[{color}]●[/{color}] {format_day_of_year(annual_emergence.year, annual_emergence.emergence_day)}"
        row_count = f"{annual_emergence.observation_count:,}"
        table.add_row(row_year, row_temp, row_timeline, row_count)

    shift_rate = f"{phenology_shift.slope:+.1f} days / °C"
    correlation = f"r = {phenology_shift.correlation:.2f} (R² = {phenology_shift.correlation**2:.2f}, n = {phenology_shift.n_years} years)"
    content = f"Shift rate: {shift_rate}\nCorrelation: {correlation}\n"
    panel = Panel(
        Group(table, content), title=f"PhenoShift: {taxon.canonical_name}", expand=False
    )
    console.print(panel)


def get_warming_stripe_color(offset: float, max_offset: float) -> str:
    if max_offset == 0:
        return WARMING_COLORS[len(WARMING_COLORS) // 2]
    normalized = (offset / max_offset + 1) / 2
    index = round(normalized * (len(WARMING_COLORS) - 1))
    return WARMING_COLORS[index]


def format_day_of_year(year: int, day_of_year: float) -> str:
    day = date(year, 1, 1) + timedelta(days=round(day_of_year) - 1)
    return day.strftime("%b %d")
