from datetime import date

import click
import pytest

from phenoshift.cli import validate_inputs


def test_validate_inputs_only_allows_completed_years():
    with pytest.raises(click.ClickException, match="Only completed years"):
        validate_inputs(country="DE", start_year=2020, end_year=date.today().year)


def test_validate_inputs_rejects_switched_years():
    with pytest.raises(click.ClickException, match="cannot be later than"):
        validate_inputs(
            country="DE",
            start_year=2020,
            end_year=2018,
        )


def test_validate_inputs_rejects_too_short_range():
    with pytest.raises(click.ClickException, match="Minimum range is"):
        validate_inputs(country="DE", start_year=2020, end_year=2021)


def test_validate_inputs_accepts_minimum_range():
    country = validate_inputs(country="DE", start_year=2020, end_year=2022)
    assert country == "DE"


def test_validate_inputs_normalizes_country_code():
    country = validate_inputs(country=" ch ", start_year=2020, end_year=2024)
    assert country == "CH"


def test_validate_inputs_rejects_invalid_country_code():
    with pytest.raises(click.ClickException, match="Invalid country code"):
        validate_inputs(country="CHH", start_year=2020, end_year=2024)
