"""The saved artifact reproduces the documented metrics; the API behaves."""

import json

import pytest
from fastapi.testclient import TestClient
from sklearn.metrics import average_precision_score, confusion_matrix

import helpers
from purchase_intent.scoring import Scorer


@pytest.fixture(scope="module")
def scorer(settings):
    return Scorer.load(settings)


@pytest.fixture(scope="module")
def client():
    from app import app

    with TestClient(app) as c:
        yield c


def test_saved_model_reproduces_documented_test_metrics(scorer):
    _, _, x_test, y_test = helpers.load_train_test()
    proba = scorer.pipeline.predict_proba(x_test)[:, 1]
    pred = (proba >= scorer.threshold).astype(int)
    assert round(average_precision_score(y_test, proba), 4) == 0.5447
    assert confusion_matrix(y_test, pred).tolist() == [[1933, 90], [223, 154]]


def test_model_info_consistent(settings):
    info = json.loads(settings.paths["model_info"].read_text())
    assert info["threshold"] == 0.72 and info["uses_PageValues"] is False
    assert info["confusion_matrix"] == [[1933, 90], [223, 154]]


def test_score_shape_and_bounds(scorer, sample_session):
    out = scorer.score(sample_session)
    assert 0 <= out["probability"] <= 1
    assert out["will_convert"] == (out["probability"] >= 0.72)
    assert out["confidence"] in {"high", "medium", "low"}
    assert 1 <= len(out["top_contributors"]) <= scorer.settings.top_k


def test_unseen_category_is_handled(scorer, sample_session):
    out = scorer.score({**sample_session, "Region": 99, "Browser": 77}, explain=False)
    assert 0 <= out["probability"] <= 1


def test_high_engagement_scores_above_idle(scorer, sample_session):
    idle = {
        **sample_session,
        "ProductRelated": 0,
        "ProductRelated_Duration": 0.0,
        "Administrative": 0,
        "Administrative_Duration": 0.0,
        "ExitRates": 0.2,
        "BounceRates": 0.2,
    }
    engaged = {
        **sample_session,
        "ProductRelated": 120,
        "ProductRelated_Duration": 5000.0,
        "ExitRates": 0.01,
        "BounceRates": 0.0,
    }
    assert (
        scorer.score(engaged, explain=False)["probability"]
        > scorer.score(idle, explain=False)["probability"]
    )


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["model"] == "Random Forest"


def test_predict_ok_and_fields(client, sample_session):
    r = client.post("/predict", json=sample_session)
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {
        "probability",
        "will_convert",
        "threshold",
        "confidence",
        "risk_band",
        "top_contributors",
    }


@pytest.mark.parametrize(
    "patch",
    [
        {"Month": "Smarch"},
        {"VisitorType": "Robot"},
        {"ExitRates": -0.1},
        {"BounceRates": 1.5},
        {"Region": -1},
        {"Unexpected": 1},
    ],
)
def test_invalid_input_returns_422(client, sample_session, patch):
    assert client.post("/predict", json={**sample_session, **patch}).status_code == 422


def test_missing_required_field_returns_422(client, sample_session):
    bad = {k: v for k, v in sample_session.items() if k != "Region"}
    assert client.post("/predict", json=bad).status_code == 422


def test_unknown_region_via_api(client, sample_session):
    assert client.post("/predict", json={**sample_session, "Region": 99}).status_code == 200


def test_docs_render(client):
    assert client.get("/docs").status_code == 200


def test_client_without_lifespan_still_scores(sample_session):
    """Notebook-style ``TestClient(app)`` (no ``with``) must not crash."""
    from app import app

    r = TestClient(app).post("/predict", json=sample_session)
    assert r.status_code == 200
