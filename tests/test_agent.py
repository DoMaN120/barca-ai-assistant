"""
Testy modułu agent (narzędzia + pętla tool use / function calling).

Bez prawdziwego serwera LM Studio - klient OpenAI jest zamockowany, więc testy
są szybkie, deterministyczne i nie wymagają uruchomionego lokalnego modelu ani
internetu w CI (ten sam wymóg co w test_ingest_matches.py i test_ingest_news.py).
"""
import json
import os
import tempfile
import types

import pytest

os.environ.setdefault("FOOTBALL_DATA_API_KEY", "test-key")

SAMPLE_MATCH_CLASICO = {
    "id": 1,
    "competition": {"name": "Primera Division"},
    "matchday": 10,
    "utcDate": "2026-01-15T20:00:00Z",
    "status": "FINISHED",
    "homeTeam": {"name": "FC Barcelona"},
    "awayTeam": {"name": "Real Madrid CF"},
    "score": {"fullTime": {"home": 2, "away": 1}},
}

SAMPLE_MATCH_SEVILLA = {
    "id": 2,
    "competition": {"name": "Primera Division"},
    "matchday": 11,
    "utcDate": "2026-01-22T20:00:00Z",
    "status": "FINISHED",
    "homeTeam": {"name": "Sevilla FC"},
    "awayTeam": {"name": "FC Barcelona"},
    "score": {"fullTime": {"home": 0, "away": 3}},
}


@pytest.fixture()
def temp_db(monkeypatch):
    """Podmienia DATABASE_URL na tymczasowy plik i wypełnia go przykładowymi meczami."""
    tmp_dir = tempfile.mkdtemp()
    db_path = os.path.join(tmp_dir, "test.db")
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"

    from app import config
    monkeypatch.setattr(config, "settings", config.Settings())

    import app.data.ingest_matches as ingest_module
    monkeypatch.setattr(ingest_module, "settings", config.settings)
    import app.agent.tools as tools_module
    monkeypatch.setattr(tools_module, "settings", config.settings)

    from app.data.ingest_matches import save_matches
    save_matches([SAMPLE_MATCH_CLASICO, SAMPLE_MATCH_SEVILLA])

    yield config.settings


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


def fake_embed_texts(texts: list[str]) -> list[list[float]]:
    return [[0.1, 0.2, 0.3] for _ in texts]


def make_message(content=None, tool_calls=None):
    return types.SimpleNamespace(content=content, tool_calls=tool_calls)


def make_tool_call(name: str, arguments: dict, call_id: str = "call_1"):
    return types.SimpleNamespace(
        id=call_id,
        function=types.SimpleNamespace(name=name, arguments=json.dumps(arguments)),
    )


def make_response(message):
    return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)])


class FakeChatCompletions:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self._responses.pop(0)


class FakeOpenAIClient:
    """Podszywa się pod `openai.OpenAI(...)` - wywołanie konstruktora zwraca ten sam obiekt."""

    def __init__(self, responses):
        self.chat = types.SimpleNamespace(completions=FakeChatCompletions(responses))

    def __call__(self, *args, **kwargs):
        return self


# --- Narzędzia ---


def test_get_matches_filters_by_opponent(temp_db):
    from app.agent.tools import get_matches

    results = get_matches(opponent="Real Madrid")

    assert len(results) == 1
    assert results[0]["away_team"] == "Real Madrid CF"
    assert results[0]["home_score"] == 2


def test_get_matches_returns_all_when_no_filter(temp_db):
    from app.agent.tools import get_matches

    results = get_matches()

    assert len(results) == 2


def test_get_matches_clamps_limit(temp_db):
    from app.agent.tools import get_matches, MAX_MATCHES_LIMIT

    results = get_matches(limit=999)

    # tylko 2 przykładowe mecze w bazie, ale limit i tak nie powinien przekroczyć MAX_MATCHES_LIMIT
    assert len(results) <= MAX_MATCHES_LIMIT


def test_search_news_returns_formatted_results(temp_chroma, monkeypatch):
    import app.agent.tools as tools_module
    from app.data.chroma_client import get_news_collection

    monkeypatch.setattr(tools_module, "embed_texts", fake_embed_texts)

    collection = get_news_collection()
    collection.upsert(
        ids=["abc_0"],
        documents=["Barcelona sign a new winger this summer."],
        metadatas=[{"title": "Sample Article", "source": "Fake Source", "published": "2026-07-28", "url": "https://example.com/a"}],
        embeddings=[[0.1, 0.2, 0.3]],
    )

    results = tools_module.search_news("Kogo podpisała Barcelona?")

    assert len(results) == 1
    assert results[0]["title"] == "Sample Article"
    assert results[0]["source"] == "Fake Source"
    assert "winger" in results[0]["snippet"]


def test_execute_tool_dispatches_by_name(temp_db):
    from app.agent.tools import execute_tool

    results = execute_tool("get_matches", {"opponent": "Sevilla"})

    assert len(results) == 1
    assert results[0]["home_team"] == "Sevilla FC"


def test_execute_tool_raises_on_unknown_name():
    from app.agent.tools import execute_tool

    with pytest.raises(ValueError):
        execute_tool("nonexistent_tool", {})


# --- Pętla agenta ---


def test_ask_returns_text_when_no_tool_use(monkeypatch):
    import app.agent.agent as agent_module

    fake_client = FakeOpenAIClient([make_response(make_message(content="Cześć, jak mogę pomóc?"))])
    monkeypatch.setattr(agent_module, "OpenAI", fake_client)

    answer = agent_module.ask("Cześć")

    assert answer == "Cześć, jak mogę pomóc?"
    assert len(fake_client.chat.completions.calls) == 1


def test_ask_executes_tool_and_returns_final_answer(monkeypatch):
    import app.agent.agent as agent_module

    tool_call = make_tool_call("get_matches", {"opponent": "Real Madrid"}, call_id="call_42")
    tool_response = make_response(make_message(tool_calls=[tool_call]))
    final_response = make_response(make_message(content="Barcelona wygrała 2:1 z Realem Madryt."))
    fake_client = FakeOpenAIClient([tool_response, final_response])
    monkeypatch.setattr(agent_module, "OpenAI", fake_client)

    fake_result = [{"home_team": "FC Barcelona", "away_team": "Real Madrid CF", "home_score": 2, "away_score": 1}]
    monkeypatch.setattr(agent_module, "execute_tool", lambda name, tool_input: fake_result)

    answer = agent_module.ask("Jaki był wynik ostatniego El Clasico?")

    assert answer == "Barcelona wygrała 2:1 z Realem Madryt."
    assert len(fake_client.chat.completions.calls) == 2

    # Drugie wywołanie powinno zawierać wiadomość "tool" z poprawnym tool_call_id i danymi
    second_call_messages = fake_client.chat.completions.calls[1]["messages"]
    tool_result_message = second_call_messages[-1]
    assert tool_result_message["role"] == "tool"
    assert tool_result_message["tool_call_id"] == "call_42"
    assert json.loads(tool_result_message["content"]) == fake_result


def test_ask_reports_tool_error(monkeypatch):
    import app.agent.agent as agent_module

    tool_call = make_tool_call("get_matches", {})
    tool_response = make_response(make_message(tool_calls=[tool_call]))
    final_response = make_response(make_message(content="Coś poszło nie tak z narzędziem."))
    fake_client = FakeOpenAIClient([tool_response, final_response])
    monkeypatch.setattr(agent_module, "OpenAI", fake_client)

    def raise_error(name, tool_input):
        raise RuntimeError("boom")

    monkeypatch.setattr(agent_module, "execute_tool", raise_error)

    agent_module.ask("Zepsuj narzędzie")

    tool_result_message = fake_client.chat.completions.calls[1]["messages"][-1]
    assert tool_result_message["role"] == "tool"
    assert "boom" in tool_result_message["content"]


def test_ask_gives_up_after_max_iterations(monkeypatch):
    import app.agent.agent as agent_module

    always_tool_use = [
        make_response(make_message(tool_calls=[make_tool_call("get_matches", {})]))
        for _ in range(3)
    ]
    fake_client = FakeOpenAIClient(always_tool_use)
    monkeypatch.setattr(agent_module, "OpenAI", fake_client)
    monkeypatch.setattr(agent_module, "execute_tool", lambda name, tool_input: [])

    answer = agent_module.ask("Pytanie bez końca", max_tool_iterations=3)

    assert "limi" in answer.lower()
    assert len(fake_client.chat.completions.calls) == 3
