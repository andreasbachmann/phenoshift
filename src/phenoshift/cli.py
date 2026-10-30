import click

from phenoshift.gbif import GBIFError, resolve_name, fetch_occurrences
from phenoshift.pheno import get_yearly_emergence_day_reports

@click.command()
@click.option("--name", type=str, required=True, help="The scientific name of the species of interest (e.g. 'Lutra lutra')")
@click.option("--country", type=str, required=True, help="The two-letter ISO country code to bound the search to (e.g. 'DE')")
@click.option("--start-year", type=int, required=True, help="The starting year for the search range")
@click.option("--end-year", type=int, required=True, help="The ending year for the search range")
def main(name, country, start_year, end_year) -> None:
    try:
        taxon = resolve_name(name=name)
        report = fetch_occurrences(taxon=taxon, country=country,
                                      start_year=start_year, end_year=end_year)
        click.echo(f"Fetched {len(report.occurrences)} occurrences for {taxon.canonical_name} "
                    f"in {country} between the years {start_year} and {end_year}:")

        year_reports = get_yearly_emergence_day_reports(occurrences=report.occurrences)
        for report in year_reports:
            emergence_text = "not enough data" if report.emergence_day is None else f"{report.emergence_day:<4.0f}"
            click.echo(f"{report.year:<4}: {emergence_text} (n={report.observation_count:<8})")
        
    except GBIFError as err:
        raise click.ClickException(str(err))
