"""
Backend FastAPI - warstwa HTTP nad agentem (Tydzień 4).

Uruchomienie (dev):
    uvicorn app.main:app --reload

Endpointy:
    GET  /api/health  - healthcheck (przydatny w Dockerze / CI)
    POST /api/ask     - zadaje agentowi pytanie o Barcelonę
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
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
    answer = ask(request.question)
    return AskResponse(answer=answer)
