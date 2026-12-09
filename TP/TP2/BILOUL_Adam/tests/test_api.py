import pytest
from fastapi.testclient import TestClient

from maintai.api.main import app
from maintai.predict import Predictor

READING = dict(temperature_c=72.5, vibration_mm_s=6.1, load_pct=85, runtime_hours=15000)
HEADERS = {"X-API-Key": "test-key"}


class TestPredictor:
    __test__ = False

    def predict(self, reading):
        assert reading == READING
        return dict(failure_probability=0.7, alert=True, threshold=0.5, model_version="test")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("MAINTAI_API_KEY", "test-key")
    monkeypatch.setattr(Predictor, "load", lambda: TestPredictor())
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "model_loaded": True}


def test_prediction(client):
    response = client.post("/v1/predict", json=READING, headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["alert"] is True


def test_key_required(client):
    assert client.post("/v1/predict", json=READING).status_code == 401


def test_validation(client):
    reading = {**READING, "load_pct": 120}
    assert client.post("/v1/predict", json=reading, headers=HEADERS).status_code == 422


def test_no_model(monkeypatch):
    def missing_model():
        raise FileNotFoundError

    monkeypatch.setenv("MAINTAI_API_KEY", "test-key")
    monkeypatch.setattr(Predictor, "load", missing_model)
    with TestClient(app) as client:
        assert client.get("/health").json()["model_loaded"] is False
        assert client.post("/v1/predict", json=READING, headers=HEADERS).status_code == 503
