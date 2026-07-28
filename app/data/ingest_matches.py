"""
Pobiera mecze FC Barcelony z football-data.org i zapisuje je do lokalnej bazy SQLite.

Uruchomienie:
    python -m app.data.ingest_matches

Idempotentne: uruchomienie drugi raz nadpisze te same rekordy (po ID meczu),
więc możesz to odpalać cyklicznie (np. cron / GitHub Action), żeby dociągać nowe wyniki.
"""
import time
from datetime import datetime

import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings
from app.data.models import Base, Match

API_BASE = "https://api.football-data.org/v4"


def fetch_barca_matches(limit_seasons: int = 3) -> list[dict]:
    """Pobiera mecze Barcelony z ostatnich `limit_seasons` sezonów.

    football-data.org na darmowym planie ma rate-limit 10 zapytań/minutę,
    stąd małe opóźnienie między requestami.
    """
    headers = {"X-Auth-Token": settings.football_data_api_key}
    all_matches: list[dict] = []

    url = f"{API_BASE}/teams/{settings.fcb_team_id}/matches"
    # status=FINISHED -> tylko rozegrane mecze (mają wynik)
    resp = requests.get(url, headers=headers, params={"status": "FINISHED"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    all_matches.extend(data.get("matches", []))

    time.sleep(6)  # zapas na rate-limit darmowego planu

    return all_matches


def save_matches(raw_matches: list[dict]) -> int:
    """Zapisuje listę meczów (surowy JSON z API) do SQLite. Zwraca liczbę zapisanych rekordów."""
    engine = create_engine(settings.database_url)
    Base.metadata.create_all(engine)

    saved = 0
    with Session(engine) as session:
        for m in raw_matches:
            home_name = m["homeTeam"]["name"]
            away_name = m["awayTeam"]["name"]
            barca_is_home = "Barcelona" in home_name

            # football-data.org zwraca datę jako string ISO 8601 zakończony "Z"
            # (np. "2026-01-15T20:00:00Z"). Kolumna DateTime wymaga obiektu
            # datetime, a nie stringa - stąd parsowanie. `fromisoformat` nie
            # radzi sobie z końcówką "Z", więc podmieniamy ją na "+00:00".
            utc_date = datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00"))

            match = Match(
                id=m["id"],
                competition=m["competition"]["name"],
                matchday=m.get("matchday"),
                utc_date=utc_date,
                status=m["status"],
                home_team=home_name,
                away_team=away_name,
                home_score=m["score"]["fullTime"]["home"],
                away_score=m["score"]["fullTime"]["away"],
                barca_is_home=barca_is_home,
            )
            session.merge(match)  # merge = insert albo update po primary key
            saved += 1

        session.commit()

    return saved


if __name__ == "__main__":
    matches = fetch_barca_matches()
    count = save_matches(matches)
    print(f"Zapisano {count} meczów do bazy {settings.database_url}")
