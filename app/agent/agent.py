"""
Agent gadający z lokalnym modelem LLM przez LM Studio (API kompatybilne z OpenAI).

Zero kosztów i zero danych wysyłanych na zewnątrz - wszystko liczy się lokalnie.
Wymaga uruchomionego LM Studio z załadowanym modelem oraz włączonym
"Local Server" (domyślnie http://localhost:1234/v1) - patrz README.

Agent sam decyduje, czy odpowiedzieć wprost, czy sięgnąć po dane meczowe
(SQLite) i/lub semantyczne wyszukiwanie newsów (ChromaDB) - i w jakiej kolejności.

Uruchomienie (przykładowe pytanie z linii poleceń):
    python -m app.agent.agent "Jaki był wynik ostatniego El Clasico?"
"""
import json
import sys

from openai import OpenAI

from app.agent.tools import TOOLS, execute_tool
from app.config import settings

SYSTEM_PROMPT = (
    "Jesteś asystentem AI kibica FC Barcelony. Odpowiadasz po polsku, rzeczowo "
    "i zwięźle. Masz dostęp do dwóch narzędzi: `get_matches` (wyniki meczów z "
    "bazy danych) i `search_news` (semantyczne wyszukiwanie newsów). Sam "
    "zdecyduj, z którego skorzystać - a jeśli pytanie tego wymaga, użyj obu. "
    "Jeśli żadne narzędzie nie zwróci przydatnych informacji, powiedz to wprost "
    "zamiast zgadywać."
)

MAX_TOOL_ITERATIONS = 5


def ask(question: str, max_tool_iterations: int = MAX_TOOL_ITERATIONS) -> str:
    """Zadaje agentowi pytanie i zwraca jego finalną odpowiedź tekstową."""
    client = OpenAI(base_url=settings.llm_base_url, api_key="lm-studio")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for _ in range(max_tool_iterations):
        response = client.chat.completions.create(
            model=settings.llm_model,
            messages=messages,
            tools=TOOLS,
        )
        message = response.choices[0].message

        if not message.tool_calls:
            return message.content or ""

        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in message.tool_calls
            ],
        })

        for tc in message.tool_calls:
            try:
                tool_input = json.loads(tc.function.arguments) if tc.function.arguments else {}
                result = execute_tool(tc.function.name, tool_input)
                content = json.dumps(result, ensure_ascii=False)
            except Exception as exc:
                content = f"Błąd narzędzia {tc.function.name}: {exc}"

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": content,
            })

    return "Nie udało się uzyskać odpowiedzi w limicie iteracji narzędzi."


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Jaki był wynik ostatniego meczu Barcelony?"
    print(ask(question))
