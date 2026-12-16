from datetime import date
from statistics import StatisticsError

import click
import requests
from rich.console import Console

from phenoshift.config import MIN_YEARS, SPRING_END, SPRING_START
from phenoshift.display import display_results
from phenoshift.gbif import GBIFError, fetch_occurrences, resolve_name
from phenoshift.pheno import (
    TooFewValidYearsError,
    calculate_annual_emergences,
    calculate_phenology_shift,
)
from phenoshift.plot import plot_results
from phenoshift.weather import WeatherDataError, fetch_spring_temperatures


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
def main(name: str, country: str, start_year: int, end_year: int, plot: bool) -> None:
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
                f"> fetched spring temperatures from {SPRING_START} to {SPRING_END} at {latitude}, {longitude} (lat, lon)"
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
            filepath = plot_results(
                country=country,
                start_year=start_year,
                end_year=end_year,
                taxon=taxon,
                phenology_shift=phenology_shift,
            )
            console.print(f"> saved the plot at {filepath}")

    except (GBIFError, TooFewValidYearsError, WeatherDataError) as err:
        raise click.ClickException(str(err))
    except StatisticsError as err:
        raise click.ClickException(f"Couldn't calculate statistics: {err}")
    except requests.HTTPError as err:
        raise click.ClickException(f"API request failed: {err}")
    except requests.RequestException as err:
        raise click.ClickException(f"Network error: {err}")


def validate_inputs(country: str, start_year: int, end_year: int) -> str:
    country = country.strip().upper()
    if len(country) != 2 or not country.isalpha():
        raise click.ClickException(
            f"Invalid country code: {country}. Please provide a valid two-letter ISO country code like 'DE'"
        )
    if start_year > end_year:
        raise click.ClickException(
            f"Start year {start_year} cannot be later than end year {end_year}"
        )
    if (end_year - start_year) + 1 < MIN_YEARS:
        raise click.ClickException(f"Minimum range is {MIN_YEARS}")

    if end_year >= date.today().year:
        raise click.ClickException(
            f"Invalid end year was provided: {end_year}. Only completed years are allowed."
        )
    return country
