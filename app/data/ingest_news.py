"""
Pobiera newsy o FC Barcelonie ze skonfigurowanych RSS feedów i zapisuje je
(jako wektory) do ChromaDB, żeby agent mógł je później przeszukiwać semantycznie (RAG).

Uruchomienie:
    python -m app.data.ingest_news

Idempotentne: ID fragmentu w Chroma to hash linku artykułu + numer fragmentu,
więc ponowne uruchomienie nadpisze (upsert) te same fragmenty zamiast je duplikować -
można to odpalać cyklicznie, tak jak `ingest_matches.py`.
"""
import hashlib

import feedparser
from bs4 import BeautifulSoup

from app.config import settings
from app.data.chroma_client import get_news_collection
from app.data.embeddings import embed_texts

# sentence-transformers/all-MiniLM-L6-v2 realnie "widzi" ok. 256 tokenów,
# więc tniemy tekst na fragmenty z zapasem i lekkim zakładaniem (overlap),
# żeby zdanie przecięte na granicy fragmentu nie zgubiło kontekstu.
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100


def fetch_news_entries(feed_urls: list[str] | None = None) -> list[dict]:
    """Pobiera i parsuje wpisy ze skonfigurowanych RSS feedów (surowe, nieoczyszczone)."""
    feed_urls = feed_urls if feed_urls is not None else settings.news_rss_feeds
    entries = []

    for feed_url in feed_urls:
        parsed = feedparser.parse(feed_url)
        source = parsed.feed.get("title", feed_url)

        for entry in parsed.entries:
            # `content` (content:encoded) ma pełny tekst artykułu, `summary` to
            # zwykle tylko skrót - bierzemy to, co jest dostępne, w tej kolejności
            if entry.get("content"):
                html_body = entry["content"][0].get("value", "")
            else:
                html_body = entry.get("summary", "")

            entries.append({
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "published": entry.get("published", ""),
                "source": source,
                "html_body": html_body,
            })

    return entries


def clean_html(html: str) -> str:
    """Usuwa tagi HTML i puste linie, zwraca czysty tekst artykułu."""
    text = BeautifulSoup(html, "html.parser").get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Dzieli tekst na nakładające się fragmenty o długości do `chunk_size` znaków."""
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap

    return chunks


def build_chunks(entries: list[dict]) -> list[dict]:
    """Zamienia surowe wpisy RSS na fragmenty gotowe do zapisu w Chroma (id/text/metadata)."""
    chunks = []

    for entry in entries:
        clean_body = clean_html(entry["html_body"])
        if not clean_body:
            continue

        # hash linku zamiast samego URL-a jako ID - Chroma ID musi być stringiem,
        # a linki RSS bywają długie i zawierają znaki (np. `?utm_...`), które wolimy ominąć
        article_id = hashlib.sha1(entry["link"].encode("utf-8")).hexdigest()

        for i, chunk in enumerate(chunk_text(clean_body)):
            chunks.append({
                "id": f"{article_id}_{i}",
                "text": chunk,
                "metadata": {
                    "title": entry["title"],
                    "url": entry["link"],
                    "published": entry["published"],
                    "source": entry["source"],
                },
            })

    return chunks


def save_news(entries: list[dict]) -> int:
    """Embeduje i zapisuje (upsert) fragmenty artykułów w ChromaDB. Zwraca liczbę fragmentów."""
    chunks = build_chunks(entries)
    if not chunks:
        return 0

    collection = get_news_collection()
    embeddings = embed_texts([c["text"] for c in chunks])

    collection.upsert(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c["metadata"] for c in chunks],
        embeddings=embeddings,
    )

    return len(chunks)


if __name__ == "__main__":
    raw_entries = fetch_news_entries()
    count = save_news(raw_entries)
    print(f"Zapisano {count} fragmentów artykułów do Chroma ({settings.chroma_persist_dir})")
