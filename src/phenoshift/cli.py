import click
from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich import box
from matplotlib import pyplot as plt
from statistics import mean, StatisticsError
from datetime import date, timedelta
from pathlib import Path
import requests

from phenoshift.models import AnnualEmergence, PhenologyShift, Taxon
from phenoshift.gbif import GBIFError, resolve_name, fetch_occurrences
from phenoshift.pheno import (
    calculate_annual_emergences,
    calculate_phenology_shift,
    TooFewValidYearsError,
)
from phenoshift.weather import fetch_spring_temperatures

PLOTS_DIR = Path("plots")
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


@click.command()
@click.option(
    "--name",
    type=str,
    required=True,
    help="The scientific name of the species of interest (e.g. 'Lutra lutra')",
)
@click.option(
    "--country",
    type=str,
    required=True,
    help="The two-letter ISO country code to bound the search to (e.g. 'DE')",
)
@click.option(
    "--start-year",
    type=int,
    required=True,
    help="The starting year for the search range",
)
@click.option(
    "--end-year", type=int, required=True, help="The ending year for the search range"
)
@click.option("--plot", is_flag=True, help="Whether to also generate a plot")
def main(name, country, start_year, end_year, plot) -> None:
    console = Console()
    try:
        country = validate_inputs(country, start_year, end_year)
        with console.status("resolving name", spinner="earth") as status:
            taxon = resolve_name(name=name)
            console.print(
                f"> resolved name: {taxon.canonical_name}, confidence: {taxon.confidence},"
                f" match type: {taxon.match_type}"
            )
            status.update("fetching occurrences")
            occurrences = fetch_occurrences(
                taxon=taxon, country=country, start_year=start_year, end_year=end_year
            )
            console.print(
                f"> received {occurrences.total_count} occurrences for {taxon.canonical_name} "
                f"in {country} between the years {start_year} and {end_year}"
            )

            status.update("calculating emergence days")
            annual_emergences = calculate_annual_emergences(
                sighting_days_by_year=occurrences.sighting_days_by_year
            )

            status.update("fetching weather data")
            latitude, longitude = occurrences.mean_coordinates
            spring_temperatures = fetch_spring_temperatures(
                latitude=latitude,
                longitude=longitude,
                start_year=start_year,
                end_year=end_year,
            )
            console.print(
                f"> fetched spring temperatures from Mar 01 to Apr 15 at {latitude}, {longitude} (lat, lon)"
            )
            phenology_shift = calculate_phenology_shift(
                annual_emergences=annual_emergences,
                spring_temperatures=spring_temperatures,
            )
            display_results(
                console=console,
                taxon=taxon,
                annual_emergences=annual_emergences,
                temperatures=spring_temperatures,
                phenology_shift=phenology_shift,
            )
        if plot:
            filepath = plot_results(taxon=taxon, phenology_shift=phenology_shift)
            console.print(f"> saved the plot at {filepath}")

    except (GBIFError, TooFewValidYearsError) as err:
        raise click.ClickException(str(err))
    except StatisticsError as err:
        raise click.ClickException(f"Couldn't calculate statistics: {err}")
    except requests.HTTPError as err:
        if err.response is not None and err.response.status_code == 400:
            raise click.ClickException(f"Incorrect country code: {err}")    
        raise click.ClickException(f"API request failed: {err}")
    except requests.RequestException as err:
        raise click.ClickException(f"Network error: {err}") 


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
        row_timeline = f"[dim]{' ' * 20}no data[/dim]"
        if annual_emergence.emergence_day is not None:
            if max_day == min_day:
                position = 20
            else:
                position = round(
                    (annual_emergence.emergence_day - min_day)
                    / (max_day - min_day)
                    * 40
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
        return WARMING_COLORS[4]
    normalized = (offset / max_offset + 1) / 2
    index = round(normalized * (len(WARMING_COLORS) - 1))
    return WARMING_COLORS[index]


def format_day_of_year(year: int, day_of_year: float) -> str:
    day = date(year, 1, 1) + timedelta(days=round(day_of_year) - 1)
    return day.strftime("%b %d")


def plot_results(taxon: Taxon, phenology_shift: PhenologyShift) -> Path:

    sorted_temps = sorted(phenology_shift.temperatures)
    predicted_days = [
        phenology_shift.slope * t + phenology_shift.intercept for t in sorted_temps
    ]
    plt.scatter(
        phenology_shift.temperatures,
        phenology_shift.emergence_days,
        c=phenology_shift.temperatures,
        cmap="RdBu_r",
        s=80,
        edgecolors="black",
        linewidths=0.8,
        zorder=3,
    )
    label = f"Shift: {phenology_shift.slope:+.1f} days/°C\nR² = {phenology_shift.correlation**2:.2f} (r = {phenology_shift.correlation:.2f})"
    plt.plot(sorted_temps, predicted_days, color="crimson", linestyle="--", label=label)
    plt.legend()
    plt.grid(True, linestyle=":", alpha=0.5)
    plt.xlabel("Spring Temp (°C)")
    plt.ylabel("Emergence Day")
    plt.title(f"PhenoShift for {taxon.canonical_name}")
    PLOTS_DIR.mkdir(exist_ok=True)
    filename = f"{taxon.canonical_name.lower().replace(' ', '_')}_phenoshift.png"
    filepath = PLOTS_DIR / filename
    plt.savefig(filepath, dpi=300, bbox_inches="tight")
    plt.close()
    return filepath


def validate_inputs(country: str, start_year: int, end_year:  int) -> str:
    country = country.strip().upper()
    if len(country) != 2 or not country.isalpha():
        raise click.ClickException(
            f"Invalid country code: {country}. Please provide a valid two-letter ISO country code like 'DE'"
        )
    if start_year > end_year:
        raise click.ClickException(
            f"Start year {start_year} cannot be later than end year {end_year}"
        )
    if end_year > date.today().year:
        raise click.ClickException(f"End year {end_year} cannot be in the future")
    return country
