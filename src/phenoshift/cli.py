import click
from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich import box
from matplotlib import pyplot as plt
from statistics import mean
from datetime import date, timedelta
from pathlib import Path

from phenoshift.models import YearReport, ShiftReport, Taxon
from phenoshift.gbif import GBIFError, resolve_name, fetch_occurrences
from phenoshift.pheno import get_yearly_emergence_day_reports, get_shift_report, TooFewValidYearsError
from phenoshift.weather import fetch_spring_temperatures

PLOTS_DIR = Path("plots")
WARMING_COLORS = [
    "#08306b", "#2171b5", "#6baed6", "#c6dbef",
    "#f7f7f7", "#fcbba1", "#fb6a4a", "#cb181d",
    "#67000d"]

@click.command()
@click.option("--name", type=str,required=True,
              help="The scientific name of the species of interest (e.g. 'Lutra lutra')")
@click.option("--country", type=str, required=True,
              help="The two-letter ISO country code to bound the search to (e.g. 'DE')")
@click.option("--start-year", type=int, required=True,
              help="The starting year for the search range")
@click.option("--end-year", type=int, required=True,
              help="The ending year for the search range")
def main(name, country, start_year, end_year) -> None:
    console = Console()
    try:
        with console.status("resolving name", spinner="earth") as status:
            taxon = resolve_name(name=name)
            console.print(f"> resolved name: {taxon.canonical_name}, confidence: {taxon.confidence},"
                          f" match type: {taxon.match_type}")
            status.update("fetching occurrences")
            report = fetch_occurrences(taxon=taxon, country=country,
                                   start_year=start_year,
                                   end_year=end_year)
            console.print(f"> received {report.total_occurrences} occurrences for {taxon.canonical_name} "
                      f"in {country} between the years {start_year} and {end_year}")

            status.update("calculating emergence days")
            year_reports = get_yearly_emergence_day_reports(sighting_days_by_year=report.sighting_days_by_year)

            status.update("fetching weather data")
            latitude, longitude = report.mean_coordinates
            spring_temperatures = fetch_spring_temperatures(latitude=latitude, longitude=longitude,
                                                        start_year=start_year, end_year=end_year)
            shift_report = get_shift_report(year_reports=year_reports, spring_temperatures=spring_temperatures)
            print_report(console=console, taxon=taxon, year_reports=year_reports,
                         temperatures=spring_temperatures, shift_report=shift_report)
        
        plot_results(taxon=taxon, shift_report=shift_report)
        

    except (GBIFError, TooFewValidYearsError) as err:
        raise click.ClickException(str(err))
    
def print_report(console: Console, taxon: Taxon, year_reports: list[YearReport],
                 temperatures: dict[int, float], shift_report: ShiftReport) -> None:
    
    mean_temperature = mean(temperatures.values())
    max_temperature_offset = max(abs(t - mean_temperature) for t in temperatures.values())
    
    days = [r.emergence_day for r in year_reports if r.emergence_day is not None]
    min_day = min(days)
    max_day = max(days)
    table = Table(box=box.SIMPLE_HEAD)
    table.add_column("year")
    table.add_column("spring temp °C (offset)")
    table.add_column("emergence day timeline")
    table.add_column("occurrence count")
    
    for report in year_reports:
        temperature = temperatures[report.year]
        temperature_offset = temperatures[report.year] - mean_temperature
        color = get_warming_stripe_color(offset=temperature_offset, max_offset=max_temperature_offset)

        row_year = f"{report.year}"
        row_temp = f"[{color}]█[/{color}]   {temperature:.1f}   ({temperature_offset:+.1f})"
        row_timeline = f"[dim]{' ' * 20}no data[/dim]"
        if report.emergence_day is not None:
            position = round((report.emergence_day - min_day) / (max_day - min_day) * 40)
            row_timeline = f"{' ' * position}[{color}]●[/{color}] {format_day_of_year(report.year, report.emergence_day)}"
        row_count = f"{report.observation_count}"
        table.add_row(row_year, row_temp, row_timeline, row_count)
        
    shift_rate = f"{shift_report.slope:+.1f} days / °C"
    correlation = f"r = {shift_report.correlation:.2f} (R² = {shift_report.correlation ** 2:.2f}, n = {shift_report.n_years} years)"
    content = f"Shift rate: {shift_rate}\nCorrelation: {correlation}\n"
    panel = Panel(Group(table, content), title=f"PhenoShift: {taxon.canonical_name}", expand=False)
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

def plot_results(taxon: Taxon, shift_report: ShiftReport):

    sorted_temps = sorted(shift_report.temperatures)
    predicted_days = [shift_report.slope * t + shift_report.intercept for t in sorted_temps]
    plt.scatter(shift_report.temperatures, shift_report.emergence_days,
                c=shift_report.temperatures, cmap="RdBu_r", s=80, edgecolors="black",
                linewidths=0.8, zorder=3)
    label = f"Shift: {shift_report.slope:+.1f} days/°C\nR² = {shift_report.correlation ** 2:.2f} (r = {shift_report.correlation:.2f})"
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
    plt.show()
