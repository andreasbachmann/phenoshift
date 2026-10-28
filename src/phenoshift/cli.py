import click

from phenoshift.gbif import GBIFError, resolve_name

@click.command()
@click.option("--name", type=str, required=True, help="The scientific name of the species of interest")
def main(name) -> None:
    try:
        taxon = resolve_name(name=name)
        click.echo(f"Successfully resolved search to:")
        click.echo(taxon)
    except GBIFError as err:
        raise click.ClickException(str(err))
