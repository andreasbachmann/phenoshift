from datetime import date, timedelta
from statistics import mean

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table

from phenoshift.config import SPRING_END, SPRING_START
from phenoshift.models import AnnualEmergence, PhenologyShift, Taxon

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
TIMELINE_WIDTH = 60


def display_results(
    console: Console,
    taxon: Taxon,
    annual_emergences: list[AnnualEmergence],
    temperatures: dict[int, float],
    phenology_shift: PhenologyShift,
) -> None:

    mean_temperature = mean(temperatures.values())
    max_temperature_anomaly = max(
        abs(t - mean_temperature) for t in temperatures.values()
    )

    days = [e.emergence_day for e in annual_emergences if e.emergence_day is not None]
    min_day = min(days)
    max_day = max(days)
    table = Table(box=box.SIMPLE_HEAD)
    table.add_column("year", justify="right")
    table.add_column("n", justify="right")
    table.add_column("temp °C", justify="right")
    table.add_column("anomaly", justify="right")
    table.add_column("emergence day timeline", no_wrap=True)

    for annual_emergence in annual_emergences:
        temperature = temperatures[annual_emergence.year]
        temperature_anomaly = temperatures[annual_emergence.year] - mean_temperature
        color = get_warming_stripe_color(
            anomaly=temperature_anomaly, max_anomaly=max_temperature_anomaly
        )

        row_year = f"{annual_emergence.year}"
        row_count = f"{annual_emergence.observation_count:,}"
        row_temp = f"[{color}]██[/{color}]  {temperature:4.1f}"
        row_anomaly = f"{round(temperature_anomaly, 1) + 0.0:+5.1f}"
        row_timeline = f"[dim]   —   |{'·' * (TIMELINE_WIDTH)}|[/dim]"
        if annual_emergence.emergence_day is not None:
            if max_day == min_day:
                position = (TIMELINE_WIDTH - 1) // 2
            else:
                position = round(
                    (annual_emergence.emergence_day - min_day)
                    / (max_day - min_day)
                    * (TIMELINE_WIDTH - 1)
                )
            left_dots = f"{'·' * position}"
            dot = f"[{color}]●[/{color}]"
            right_dots = f"{'·' * (TIMELINE_WIDTH - 1 - position)}"
            day_label = format_day_of_year(
                annual_emergence.year, annual_emergence.emergence_day
            )
            row_timeline = (
                f"{day_label} [dim]|{left_dots}[/dim]{dot}[dim]{right_dots}|[/dim]"
            )

        table.add_row(row_year, row_count, row_temp, row_anomaly, row_timeline)

    shift_rate = f"{phenology_shift.slope:+.1f} days / °C"
    correlation = f"r = {phenology_shift.correlation:.2f} (R² = {phenology_shift.correlation**2:.2f}, n = {phenology_shift.n_years} years)"
    content = f"Shift rate: {shift_rate}\nCorrelation: {correlation}"
    note = f"[dim]temp °C: mean of {SPRING_START} to {SPRING_END} · anomaly: diff from period mean {mean_temperature:.1f} °C[/dim]"
    panel = Panel(
        Group(table, content),
        title=f"PhenoShift: {taxon.canonical_name}",
        subtitle=note,
        expand=False,
    )
    console.print(panel)


def get_warming_stripe_color(anomaly: float, max_anomaly: float) -> str:
    if max_anomaly == 0:
        return WARMING_COLORS[len(WARMING_COLORS) // 2]
    normalized = (anomaly / max_anomaly + 1) / 2
    index = round(normalized * (len(WARMING_COLORS) - 1))
    return WARMING_COLORS[index]


def format_day_of_year(year: int, day_of_year: float) -> str:
    day = date(year, 1, 1) + timedelta(days=round(day_of_year) - 1)
    return day.strftime("%b %d")
