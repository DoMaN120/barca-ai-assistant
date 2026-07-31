"""
Backend FastAPI - warstwa HTTP nad agentem (Tydzień 4).

Uruchomienie (dev):
    uvicorn app.main:app --reload

Endpointy:
    GET  /api/health  - healthcheck (przydatny w Dockerze / CI)
    POST /api/ask     - zadaje agentowi pytanie o Barcelonę

Jeśli zbudowany frontend istnieje (frontend/dist przy uruchomieniu ze źródeł,
albo frontend_dist wewnątrz spakowanego .exe), jest serwowany pod "/" - dzięki
temu cała appka to jeden proces na jednym porcie (patrz run_app.py).
"""
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.agent.agent import ask
from app.config import settings

app = FastAPI(title="Barca AI Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/ask")
def ask_agent(request: AskRequest) -> AskResponse:
    """Endpoint jest synchroniczny (nie `async def`) celowo - FastAPI odpala
    taką funkcję w osobnym wątku, więc wolne, blokujące zapytanie do LM Studio
    nie zamraża pętli zdarzeń serwera."""
    try:
        answer = ask(request.question)
    except Exception as exc:
        # Niezłapany wyjątek dostałby 500 bez nagłówków CORS (Starlette nie
        # przepuszcza ich przez CORSMiddleware dla odpowiedzi błędu), więc
        # przeglądarka pokazałaby mylące "Failed to fetch" zamiast realnego
        # powodu (np. LM Studio nieuruchomione). HTTPException idzie normalną
        # ścieżką odpowiedzi, więc CORS działa i frontend dostaje czytelny komunikat.
        raise HTTPException(
            status_code=503,
            detail=f"Nie udało się połączyć z lokalnym modelem LLM: {exc}",
        ) from exc

    return AskResponse(answer=answer)


def _frontend_dist_path() -> Path | None:
    """Znajduje zbudowany frontend - inna ścieżka gdy kod działa jako spakowany
    .exe (PyInstaller wypakowuje dane do sys._MEIPASS), inna gdy ze źródeł."""
    if getattr(sys, "frozen", False):
        candidate = Path(sys._MEIPASS) / "frontend_dist"
    else:
        candidate = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    return candidate if candidate.exists() else None


_frontend_dist = _frontend_dist_path()
if _frontend_dist is not None:
    # Zamontowane na końcu (po endpointach /api/*) - Starlette dopasowuje trasy
    # w kolejności rejestracji, więc /api/... nadal trafia do funkcji wyżej,
    # a wszystko inne (w tym "/") do plików statycznych React-a.
    app.mount("/", StaticFiles(directory=_frontend_dist, html=True), name="frontend")
