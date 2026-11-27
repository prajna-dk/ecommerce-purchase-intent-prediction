"""Runs sql/02 and sql/03 against the clean CSV in SQLite and checks docs/02_sql_findings.md.

MySQL-only syntax (USE, CREATE OR REPLACE VIEW, FIELD) is adapted; the query logic is unchanged.
"""

import re
import sqlite3

import pandas as pd
import pytest

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "June", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _field(value, *options):
    return options.index(value) + 1 if value in options else 0


@pytest.fixture(scope="module")
def db(settings):
    conn = sqlite3.connect(":memory:")
    conn.create_function("FIELD", -1, _field)
    pd.read_csv(settings.paths["clean_sessions"]).to_sql("raw_sessions", conn, index=False)
    yield conn
    conn.close()


def _statements(path):
    text = (path).read_text()
    text = re.sub(r"--[^\n]*", "", text)
    text = text.replace("CREATE OR REPLACE VIEW", "CREATE VIEW")
    text = re.sub(r"USE\s+\w+;", "", text)
    return [s.strip() for s in text.split(";") if s.strip()]


def test_questions_match_findings(db, settings):
    stmts = _statements(settings.root / "sql" / "02_questions.sql")
    assert len(stmts) == 6
    q1 = db.execute(stmts[0]).fetchone()
    assert q1 == (12000, 1886, 0.1572)
    q2 = db.execute(stmts[1]).fetchall()
    assert q2 == [(0, 6612, 0, 0.0), (1, 5388, 1886, 0.35)]
    q3 = db.execute(stmts[2]).fetchall()
    assert q3[0][:3] == ("Nov", 2235, 447) and q3[-1][:3] == ("June", 598, 59)
    q4 = {r[0]: r[1:3] for r in db.execute(stmts[3]).fetchall()}
    assert q4 == {
        "Returning_Visitor": (10303, 1707),
        "New_Visitor": (1564, 159),
        "Other": (133, 20),
    }
    q5 = {r[0]: r[1:] for r in db.execute(stmts[4]).fetchall()}
    assert q5[0] == (5.08, 17.1, 0.0584) and q5[1] == (50.56, 34.4, 0.0309)
    q6 = db.execute(stmts[5]).fetchall()
    assert q6[0][:3] == (18, 625, 134)


def test_views_return_documented_row_counts(db, settings):
    for stmt in _statements(settings.root / "sql" / "03_views.sql"):
        if stmt.upper().startswith("CREATE"):
            db.execute(stmt)
    counts = {
        v: db.execute(f"SELECT COUNT(*) FROM {v}").fetchone()[0]
        for v in ("v_by_month", "v_by_visitor", "v_by_traffic", "v_funnel")
    }
    assert counts == {"v_by_month": 10, "v_by_visitor": 3, "v_by_traffic": 20, "v_funnel": 4}
