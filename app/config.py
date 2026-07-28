"""
Centralna konfiguracja aplikacji.

Używamy pydantic-settings, żeby:
- zmienne środowiskowe (.env) automatycznie mapowały się na atrybuty obiektu,
- mieć walidację typów (np. brak klucza API = błąd przy starcie, a nie w środku requestu),
- mieć jedno miejsce, z którego reszta kodu czyta konfigurację (żadnych os.environ w kodzie biznesowym).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    football_data_api_key: str
    database_url: str = "sqlite:///./barca.db"
    chroma_persist_dir: str = "./chroma_store"
    chroma_news_collection: str = "barca_news"

    # RSS feedy z pełną treścią artykułu (content:encoded), nie tylko skrótem -
    # sprawdzone ręcznie przed dodaniem, żeby RAG miał na czym szukać semantycznie
    news_rss_feeds: list[str] = [
        "https://barcauniversal.com/feed/",
        "https://barcablog.com/feed",
        "https://barcanewsnetwork.com/feed/",
    ]
    embedding_model_name: str = "all-MiniLM-L6-v2"

    # Agent (Tydzień 3) gada z lokalnym serwerem LM Studio (API kompatybilne
    # z OpenAI) zamiast płatnego API - zero kosztów, wszystko działa offline.
    # `llm_model` musi się zgadzać z identyfikatorem modelu załadowanego w LM Studio
    # (widoczny w zakładce "Local Server" po wczytaniu modelu).
    llm_base_url: str = "http://localhost:1234/v1"
    llm_model: str = "qwen3-4b"

    # FC Barcelona ma stałe ID w football-data.org = 81
    fcb_team_id: int = 81

    # Skąd frontend (Tydzień 4) może odpytywać backend - dev server Vite (5173)
    # i zbudowany frontend w Dockerze (serwowany przez nginx na porcie 3000)
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


# Singleton - importujemy `settings` w innych modułach zamiast tworzyć nowe instancje
settings = Settings()
