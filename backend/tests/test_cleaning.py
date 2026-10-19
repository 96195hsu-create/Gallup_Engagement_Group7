"""Cleaned layer v1.0 (docs/data/cleaned_layer_v1.0.md): the pipeline's own checks, plus its stop rules."""

import importlib.util
from pathlib import Path

import pytest

from pipeline import run_all

spec = importlib.util.spec_from_file_location("clean01", Path(run_all.HERE) / "01_clean.py")
step1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step1)


def test_pipeline_checks_pass(built_db):
    # build_app_db ran run_all.main(); rerunning proves it is repeatable and every check still passes
    done = run_all.main()
    assert "cleaning log 731 = 222 dates + 509 names" in done and len(done) == 6


@pytest.mark.parametrize("value,expected", [("2025-03-04", "2025-03-04"), ("2025/03/04", "2025-03-04"),
                                            ("03/04/2025", "2025-03-04"), ("2024/10/08 09:47:00", "2024-10-08 09:47:00")])
def test_dates_month_first(value, expected):
    assert step1.iso_date(value, "t") == expected


@pytest.mark.parametrize("value", ["04.03.2025", "2025-13-01", "March 4, 2025"])
def test_unknown_date_stops(value):
    with pytest.raises(step1.CleaningError):
        step1.iso_date(value, "t")


def test_names_canonical_or_stop():
    assert step1.canonical("hr BUSINESS partner", step1.OWNER_ROLES, "t") == "HR business partner"  # not .title()
    with pytest.raises(step1.CleaningError):
        step1.canonical("Team captain", step1.OWNER_ROLES, "t")
