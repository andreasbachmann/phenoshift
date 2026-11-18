import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from matplotlib import pyplot as plt

from phenoshift.models import YearReport, ShiftReport, Taxon
from phenoshift.gbif import GBIFError, resolve_name, fetch_occurrences
from phenoshift.pheno import get_yearly_emergence_day_reports, get_shift_report, TooFewValidYearsError
from phenoshift.weather import fetch_spring_temperatures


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
            print_year_reports(console=console, year_reports=year_reports, temperatures=spring_temperatures)

        shift_report = get_shift_report(year_reports=year_reports,
                                        spring_temperatures=spring_temperatures)
        console.print(print_shift_report(taxon=taxon, shift_report=shift_report))
        plot_results(shift_report=shift_report)
        

    except (GBIFError, TooFewValidYearsError) as err:
        raise click.ClickException(str(err))
    
def print_year_reports(console: Console, year_reports: list[YearReport], temperatures: dict[int, float]):
    table = Table(title="[blue]Annual Emergence Day", box=box.SIMPLE_HEAD,
                  row_styles=["none", "dim"])
    table.add_column("Year")
    table.add_column("Emergence Day")
    table.add_column("Spring Temp (°C)")
    table.add_column("Sample Size")
    for report in year_reports:
        emergence_text = "none" if report.emergence_day is None else f"{report.emergence_day:.0f}"
        table.add_row(str(report.year), emergence_text, str(temperatures[report.year]), str(report.observation_count))
    console.print(table)
    
def print_shift_report(taxon: Taxon, shift_report: ShiftReport) -> Panel:
    shift_rate = f"{shift_report.slope:+.1f} days / °C"
    correlation = f"r = {shift_report.correlation:.2f} (R² = {shift_report.correlation ** 2:.2f}, n = {shift_report.n_years} years)"
    
    
    msg = ""
    if shift_report.slope < -1.0:
        msg = f"[bold green]Advancing phenology:[/] {taxon.canonical_name} emerges {abs(shift_report.slope):.1f} days earlier per +1°C of spring warming."
    elif shift_report.slope > 1.0:
        msg = f"[bold yellow]Delayed phenology:[/] {taxon.canonical_name} emerges {shift_report.slope:.1f} days later per +1°C of spring warming."
    else:
        msg = f"[dim]Stable phenology:[/] {taxon.canonical_name} shows minimal sensitivity to spring temperature."
    
    content = f"Shift rate: {shift_rate}\nCorrelation: {correlation}\n\n{msg}"
    panel = Panel(content, title="PhenoShift")
    return panel


def plot_results(shift_report: ShiftReport):

    predicted_days = [shift_report.slope * t + shift_report.intercept for t in shift_report.temperatures]
    plt.scatter(shift_report.temperatures, shift_report.emergence_days)
    plt.plot(shift_report.temperatures, predicted_days, color="crimson", linestyle="--")
    plt.xlabel("Spring Temp (°C)")
    plt.ylabel("Emergence Day")
    plt.title(f"Phenological Shift: ({shift_report.slope:+.1f} days/°C, r={shift_report.correlation:.2f})")
    plt.show()

