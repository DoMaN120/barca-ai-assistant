"""
Narzędzia (tool use / function calling) dostępne dla agenta.

Dwa źródła danych, między którymi agent sam wybiera:
- `get_matches`    - dane strukturalne o meczach (SQLite, Tydzień 1)
- `search_news`    - wyszukiwanie semantyczne po newsach (ChromaDB, Tydzień 2)

`TOOLS` jest w formacie function calling zgodnym z OpenAI API (używa go
lokalny serwer LM Studio, którym gada agent - patrz app/agent/agent.py).
"""
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import settings
from app.data.chroma_client import get_news_collection
from app.data.embeddings import embed_texts
from app.data.models import Match

MAX_MATCHES_LIMIT = 20

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_matches",
            "description": (
                "Zwraca wyniki meczów FC Barcelony z lokalnej bazy danych, posortowane "
                "od najnowszego. Użyj tego narzędzia do pytań o konkretne wyniki, daty "
                "meczów, przeciwników albo statystyki (np. 'jaki był wynik ostatniego "
                "El Clasico', 'jak Barca radzi sobie z Realem Madryt')."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "opponent": {
                        "type": "string",
                        "description": "Nazwa (lub część nazwy) przeciwnika, np. 'Real Madrid'. Opcjonalne.",
                    },
                    "competition": {
                        "type": "string",
                        "description": "Nazwa (lub część nazwy) rozgrywek, np. 'Champions League'. Opcjonalne.",
                    },
                    "limit": {
                        "type": "integer",
                        "description": f"Maksymalna liczba meczów do zwrócenia (domyślnie 5, maks {MAX_MATCHES_LIMIT}).",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_news",
            "description": (
                "Przeszukuje semantycznie najnowsze newsy o FC Barcelonie (transfery, "
                "kontuzje, wypowiedzi, plotki). Użyj tego narzędzia do pytań, na które "
                "nie da się odpowiedzieć samymi wynikami meczów, np. 'czy Barca kogoś "
                "podpisała ostatnio', 'co mówi się o kontuzji Lewandowskiego'."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Pytanie lub temat do wyszukania semantycznego w newsach.",
                    },
                    "n_results": {
                        "type": "integer",
                        "description": "Liczba fragmentów artykułów do zwrócenia (domyślnie 5).",
                    },
                },
                "required": ["query"],
            },
        },
    },
]


def get_matches(opponent: str | None = None, competition: str | None = None, limit: int = 5) -> list[dict]:
    """Zwraca ostatnie mecze Barcelony, opcjonalnie filtrowane po przeciwniku/rozgrywkach."""
    limit = min(limit, MAX_MATCHES_LIMIT)

    engine = create_engine(settings.database_url)
    stmt = select(Match).order_by(Match.utc_date.desc())

    if opponent:
        like = f"%{opponent}%"
        stmt = stmt.where((Match.home_team.ilike(like)) | (Match.away_team.ilike(like)))
    if competition:
        stmt = stmt.where(Match.competition.ilike(f"%{competition}%"))

    stmt = stmt.limit(limit)

    with Session(engine) as session:
        matches = session.scalars(stmt).all()
        return [
            {
                "date": m.utc_date.isoformat(),
                "competition": m.competition,
                "home_team": m.home_team,
                "away_team": m.away_team,
                "home_score": m.home_score,
                "away_score": m.away_score,
            }
            for m in matches
        ]


def search_news(query: str, n_results: int = 5) -> list[dict]:
    """Zwraca najbardziej trafne fragmenty newsów dla danego zapytania."""
    collection = get_news_collection()
    query_embedding = embed_texts([query])

    results = collection.query(query_embeddings=query_embedding, n_results=n_results)
    documents = results["documents"][0] if results["documents"] else []
    metadatas = results["metadatas"][0] if results["metadatas"] else []

    return [
        {
            "title": meta.get("title"),
            "source": meta.get("source"),
            "published": meta.get("published"),
            "url": meta.get("url"),
            "snippet": doc,
        }
        for doc, meta in zip(documents, metadatas)
    ]


def execute_tool(name: str, tool_input: dict):
    """Wywołuje narzędzie po nazwie (tak jak zwraca je model w wywołaniu funkcji)."""
    if name == "get_matches":
        return get_matches(**tool_input)
    if name == "search_news":
        return search_news(**tool_input)
    raise ValueError(f"Nieznane narzędzie: {name}")
