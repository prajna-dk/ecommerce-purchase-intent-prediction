"""Headless run of every Streamlit section and the live-scoring form."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parents[1] / "dashboard" / "streamlit_app.py")


@pytest.fixture(scope="module")
def sections():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    return list(at.sidebar.radio[0].options)


def test_six_sections_exist(sections):
    assert len(sections) == 6


@pytest.mark.parametrize("index", range(6))
def test_each_section_renders(sections, index):
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.sidebar.radio[0].set_value(sections[index]).run()
    assert not at.exception


def test_live_scoring_returns_result_with_explanation(sections):
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.sidebar.radio[0].set_value(sections[1]).run()
    at.button[0].click().run()
    assert not at.exception
    labels = {m.label for m in at.metric}
    assert {"Purchase score", "Decision", "Confidence", "Risk band"} <= labels
