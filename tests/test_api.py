"""
Testy warstwy HTTP (app/main.py).

`ask()` jest zamockowane - te testy sprawdzają samo API (routing, walidacja,
serializacja), a nie zachowanie agenta czy LM Studio (to już pokrywa
tests/test_agent.py). Bez tego mocka każdy test czekałby minutami na CPU-only
model i wymagał uruchomionego LM Studio, co jest niedopuszczalne w CI.
"""
import os

os.environ.setdefault("FOOTBALL_DATA_API_KEY", "test-key")

from fastapi.testclient import TestClient

import app.main as main_module

client = TestClient(main_module.app)


def test_health_endpoint_returns_ok():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_endpoint_returns_agent_answer(monkeypatch):
    monkeypatch.setattr(main_module, "ask", lambda question: f"Odpowiedź na: {question}")

    response = client.post("/api/ask", json={"question": "Jaki jest wynik ostatniego meczu?"})

    assert response.status_code == 200
    assert response.json() == {"answer": "Odpowiedź na: Jaki jest wynik ostatniego meczu?"}


def test_ask_endpoint_requires_question_field():
    response = client.post("/api/ask", json={})

    assert response.status_code == 422


def test_ask_endpoint_returns_503_with_cors_when_agent_fails(monkeypatch):
    def raise_connection_error(question):
        raise RuntimeError("Connection error.")

    monkeypatch.setattr(main_module, "ask", raise_connection_error)

    response = client.post(
        "/api/ask",
        json={"question": "..."},
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 503
    assert "Connection error." in response.json()["detail"]
    # Zawiesza się mylące "Failed to fetch" w przeglądarce, jeśli błąd nie
    # przechodzi przez CORSMiddleware - stąd sprawdzamy nagłówek wprost.
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
