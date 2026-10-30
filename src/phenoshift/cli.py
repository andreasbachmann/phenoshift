import click
from rich.console import Console
from rich.table import Table
from rich import box

from phenoshift.models import YearReport
from phenoshift.gbif import GBIFError, resolve_name, fetch_occurrences
from phenoshift.pheno import get_yearly_emergence_day_reports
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
            console.print(f"> received {len(report.occurrences)} occurrences for {taxon.canonical_name} "
                      f"in {country} between the years {start_year} and {end_year}")

            status.update("calculating emergence days")
            year_reports = get_yearly_emergence_day_reports(occurrences=report.occurrences)
            console.print(f"> calculated annual emergence days (10-th percentile)")

            status.update("fetching weather data")
            latitude, longitude = report.mean_coordinates
            spring_temperatures = fetch_spring_temperatures(latitude=latitude, longitude=longitude,
                                                        start_year=start_year, end_year=end_year)
            console.print(f"> received weather data\n")
            
        print_year_reports(year_reports=year_reports, console=console, temperatures=spring_temperatures)

    except GBIFError as err:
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
