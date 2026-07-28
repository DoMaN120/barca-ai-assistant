"""
Testy modułu ingest_news.

Tak jak w test_ingest_matches.py: żadnych prawdziwych requestów RSS ani
prawdziwego liczenia embeddingów (sentence-transformers pobierałby ~90MB wag
przy pierwszym użyciu) - testy muszą być szybkie, deterministyczne i działać
bez internetu w CI. `feedparser.parse` i `embed_texts` są więc mockowane,
a Chroma zapisuje do tymczasowego katalogu na dysku.
"""
import os
import tempfile
import types

import pytest

os.environ.setdefault("FOOTBALL_DATA_API_KEY", "test-key")

SAMPLE_HTML_BODY = "<p>Paragraph one.</p><p>Paragraph two.</p>"


def fake_feedparser_parse(feed_url):
    """Podszywa się pod feedparser.parse - zwraca kształt zbliżony do prawdziwego wyniku."""
    return types.SimpleNamespace(
        feed={"title": "Fake Source"},
        entries=[
            {
                "title": "Sample Article",
                "link": "https://example.com/sample-article",
                "published": "Tue, 28 Jul 2026 10:00:00 +0000",
                "content": [{"value": SAMPLE_HTML_BODY}],
            }
        ],
    )


def fake_embed_texts(texts: list[str]) -> list[list[float]]:
    """Deterministyczny, szybki zamiennik prawdziwego modelu embeddingowego."""
    return [[float(len(t)), 0.0, 0.0] for t in texts]


@pytest.fixture()
def temp_chroma(monkeypatch):
    """Podmienia CHROMA_PERSIST_DIR na tymczasowy katalog na czas jednego testu."""
    tmp_dir = tempfile.mkdtemp()
    os.environ["CHROMA_PERSIST_DIR"] = tmp_dir

    from app import config
    monkeypatch.setattr(config, "settings", config.Settings())

    import app.data.chroma_client as chroma_client_module
    monkeypatch.setattr(chroma_client_module, "settings", config.settings)

    yield config.settings


def test_clean_html_strips_tags_and_blank_lines():
    from app.data.ingest_news import clean_html

    text = clean_html(SAMPLE_HTML_BODY)

    assert text == "Paragraph one.\nParagraph two."


def test_chunk_text_returns_single_chunk_when_short():
    from app.data.ingest_news import chunk_text

    chunks = chunk_text("short text", chunk_size=800, overlap=100)

    assert chunks == ["short text"]


def test_chunk_text_splits_long_text_with_overlap():
    from app.data.ingest_news import chunk_text

    text = "".join(str(i % 10) for i in range(1000))  # 1000 znaków
    chunks = chunk_text(text, chunk_size=300, overlap=50)

    assert len(chunks) > 1
    # koniec pierwszego fragmentu pokrywa się z początkiem drugiego (zakładka/overlap)
    assert chunks[0][-50:] == chunks[1][:50]
    assert "".join(chunks)[:300] == text[:300]


def test_fetch_news_entries_parses_feed(monkeypatch):
    import app.data.ingest_news as ingest_news_module
    monkeypatch.setattr(ingest_news_module.feedparser, "parse", fake_feedparser_parse)

    entries = ingest_news_module.fetch_news_entries(["https://fake.example/feed"])

    assert len(entries) == 1
    entry = entries[0]
    assert entry["title"] == "Sample Article"
    assert entry["link"] == "https://example.com/sample-article"
    assert entry["source"] == "Fake Source"
    assert entry["html_body"] == SAMPLE_HTML_BODY


def test_save_news_upserts_into_chroma(temp_chroma, monkeypatch):
    import app.data.ingest_news as ingest_news_module
    monkeypatch.setattr(ingest_news_module, "embed_texts", fake_embed_texts)

    entries = [{
        "title": "Sample Article",
        "link": "https://example.com/sample-article",
        "published": "Tue, 28 Jul 2026 10:00:00 +0000",
        "source": "Fake Source",
        "html_body": SAMPLE_HTML_BODY,
    }]

    saved_count = ingest_news_module.save_news(entries)

    assert saved_count == 1


def test_save_news_is_idempotent(temp_chroma, monkeypatch):
    import app.data.ingest_news as ingest_news_module
    from app.data.chroma_client import get_news_collection
    monkeypatch.setattr(ingest_news_module, "embed_texts", fake_embed_texts)

    entries = [{
        "title": "Sample Article",
        "link": "https://example.com/sample-article",
        "published": "Tue, 28 Jul 2026 10:00:00 +0000",
        "source": "Fake Source",
        "html_body": SAMPLE_HTML_BODY,
    }]

    ingest_news_module.save_news(entries)
    ingest_news_module.save_news(entries)  # ponowne uruchomienie - nie powinno duplikować

    collection = get_news_collection()
    assert collection.count() == 1


def test_save_news_skips_entries_without_body(temp_chroma, monkeypatch):
    import app.data.ingest_news as ingest_news_module
    monkeypatch.setattr(ingest_news_module, "embed_texts", fake_embed_texts)

    entries = [{
        "title": "Empty Article",
        "link": "https://example.com/empty-article",
        "published": "Tue, 28 Jul 2026 10:00:00 +0000",
        "source": "Fake Source",
        "html_body": "",
    }]

    saved_count = ingest_news_module.save_news(entries)

    assert saved_count == 0
