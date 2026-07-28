"""
Klient ChromaDB (persystentny, zapisujący na dysk w `settings.chroma_persist_dir`).

Wspólny moduł dla ingestion (zapis) i agenta z Tygodnia 3 (odczyt/wyszukiwanie),
żeby obie strony używały tej samej kolekcji w ten sam sposób.
"""
import logging

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings

# anonymized_telemetry=False samo w sobie nie wystarcza: chromadb 0.5.15 wywołuje
# posthog.capture() ze starą (pozycyjną) sygnaturą, niezgodną z nowszym posthog
# zainstalowanym w tym środowisku, więc i tak rzuca (złapany) wyjątek przy każdym
# wywołaniu. Uciszamy więc bezpośrednio ten logger zamiast dotykać globalnej
# wersji posthog, z której mogą korzystać inne projekty na tej maszynie.
logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)


def get_client() -> chromadb.ClientAPI:
    return chromadb.PersistentClient(
        path=settings.chroma_persist_dir,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def get_news_collection(client: chromadb.ClientAPI | None = None):
    """Zwraca (tworząc w razie potrzeby) kolekcję z newsami o Barcelonie.

    Embeddingi liczymy sami (patrz app.data.embeddings) i przekazujemy jawnie
    przy zapisie/odczycie, więc kolekcja nie ma podpiętej embedding_function.
    """
    client = client or get_client()
    return client.get_or_create_collection(name=settings.chroma_news_collection)
