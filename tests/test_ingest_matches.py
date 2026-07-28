"""
Test modułu ingest_matches.

Celowo NIE wywołujemy tu prawdziwego API football-data.org (testy muszą być
szybkie, deterministyczne i działać bez klucza API / internetu w CI).
Zamiast tego testujemy `save_matches` na przykładowym fragmencie JSON-a,
który ma dokładnie taki kształt, jaki zwraca prawdziwe API.

Używamy tymczasowego pliku SQLite (nie `:memory:`) - `:memory:` tworzy
osobną, świeżą bazę dla każdego nowego połączenia, więc zapis i odczyt
w dwóch różnych funkcjach nie widziałyby tych samych danych.
"""
import os
import tempfile

import pytest

os.environ.setdefault("FOOTBALL_DATA_API_KEY", "test-key")

SAMPLE_MATCH = {
    "id": 12345,
    "competition": {"name": "Primera Division"},
    "matchday": 10,
    "utcDate": "2026-01-15T20:00:00Z",
    "status": "FINISHED",
    "homeTeam": {"name": "FC Barcelona"},
    "awayTeam": {"name": "Real Madrid CF"},
    "score": {"fullTime": {"home": 2, "away": 1}},
}


@pytest.fixture()
def temp_db(monkeypatch):
    """Podmienia DATABASE_URL na tymczasowy plik na czas jednego testu."""
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "test.db")
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"

    # settings jest importowany gdzie indziej jako singleton, więc trzeba go
    # przeładować, żeby zobaczył nowy DATABASE_URL
    from app import config
    monkeypatch.setattr(config, "settings", config.Settings())
    import app.data.ingest_matches as ingest_module
    monkeypatch.setattr(ingest_module, "settings", config.settings)

    yield config.settings


def test_save_matches_inserts_record(temp_db):
    from app.data.ingest_matches import save_matches

    saved_count = save_matches([SAMPLE_MATCH])
    assert saved_count == 1


def test_save_matches_detects_barca_as_home(temp_db):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.data.ingest_matches import save_matches
    from app.data.models import Match

    save_matches([SAMPLE_MATCH])

    engine = create_engine(temp_db.database_url)
    with Session(engine) as session:
        match = session.get(Match, 12345)
        assert match is not None
        assert match.barca_is_home is True
        assert match.home_score == 2
