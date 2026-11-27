"""Config loading, schema validation and dataset facts quoted in the docs."""

import pandas as pd
import pytest

from purchase_intent.config import ConfigError, load_settings
from purchase_intent.data import DataValidationError, load_sessions, validate_sessions


def test_settings_loaded(settings):
    assert settings.seed == 42
    assert settings.target == "Converted"
    assert "Region" in settings.categorical_columns
    assert settings.paths["model"].name == "final_model.joblib"


def test_missing_config_raises(tmp_path):
    with pytest.raises(ConfigError):
        load_settings(str(tmp_path / "nope.yaml"))


def test_missing_file_raises_clear_error(tmp_path, settings):
    with pytest.raises(FileNotFoundError, match="not found"):
        load_sessions(tmp_path / "missing.csv", settings)


def test_missing_column_rejected(settings):
    df = load_sessions(settings=settings).drop(columns=["ExitRates"])
    with pytest.raises(DataValidationError, match="ExitRates"):
        validate_sessions(df, settings)


def test_bad_target_rejected(settings):
    df = load_sessions(settings=settings)
    df.loc[0, "Converted"] = 2
    with pytest.raises(DataValidationError, match="0/1"):
        validate_sessions(df, settings)


def test_unknown_month_rejected(settings):
    df = load_sessions(settings=settings)
    df.loc[0, "Month"] = "Smarch"
    with pytest.raises(DataValidationError, match="Month"):
        validate_sessions(df, settings)


def test_headline_numbers_match_docs(settings):
    df = load_sessions(settings=settings)
    assert len(df) == 12000
    assert int(df.Converted.sum()) == 1886
    assert round(df.Converted.mean(), 4) == 0.1572
    assert df.session_id.is_unique


def test_split_is_stratified_and_disjoint(settings):
    train = pd.read_csv(settings.paths["train"])
    test = pd.read_csv(settings.paths["test"])
    assert (len(train), len(test)) == (9600, 2400)
    assert int(train.Converted.sum()) == 1509 and int(test.Converted.sum()) == 377
    assert set(train.session_id).isdisjoint(test.session_id)


def test_pagevalues_zero_never_converts(settings):
    df = load_sessions(settings=settings)
    assert df.loc[df.PageValues == 0, "Converted"].sum() == 0
