# Barca AI Assistant

Asystent AI odpowiadający na pytania o FC Barcelonę, łączący:
- **dane strukturalne** (wyniki meczów z [football-data.org](https://www.football-data.org/)) w SQLite,
- **wyszukiwanie semantyczne (RAG)** po artykułach/newsach w ChromaDB,
- **lokalny model LLM (LM Studio)** jako agenta, który sam decyduje, z którego źródła danych skorzystać (tool use / function calling) - zero kosztów API, wszystko liczy się na Twoim komputerze.

Projekt portfolio pokazujący pełny stack Software Engineera pracującego z LLM: API, integracje, bazy danych, testy, konteneryzacja.

> Agent gada z modelem przez lokalny serwer LM Studio (API kompatybilne z OpenAI), a nie przez płatne API Anthropic/OpenAI - patrz sekcja "Uruchomienie (Tydzień 3)" niżej.

## Status: ✅ 4/4 tygodni ukończone

- [x] Szkielet projektu i konfiguracja
- [x] Pobieranie wyników meczów z football-data.org → SQLite
- [x] Ingestion newsów + ChromaDB (Tydzień 2)
- [x] Agent z tool use (Tydzień 3)
- [x] Frontend, testy end-to-end, Docker, CI/CD (Tydzień 4)

## Uruchomienie (Tydzień 1)

1. Sklonuj repo i wejdź do katalogu.
2. Utwórz środowisko wirtualne:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```
3. Zainstaluj zależności:
   ```bash
   pip install -r requirements.txt
   ```
4. Skopiuj `.env.example` do `.env` i uzupełnij klucze:
   ```bash
   cp .env.example .env
   ```
   - `FOOTBALL_DATA_API_KEY` — darmowa rejestracja na https://www.football-data.org/client/register
5. Uruchom testy:
   ```bash
   pytest -v
   ```
6. Pobierz dane meczowe Barcelony:
   ```bash
   python -m app.data.ingest_matches
   ```
   Powinno powstać `barca.db` z tabelą `matches`.

## Uruchomienie (Tydzień 2)

Pobierz newsy o Barcelonie ze skonfigurowanych RSS feedów i zaindeksuj je w ChromaDB
(wektory liczone modelem `sentence-transformers`, do wyszukiwania semantycznego):

```bash
python -m app.data.ingest_news
```

Powinien powstać katalog `chroma_store/` z kolekcją `barca_news`. Skrypt jest
idempotentny (upsert po hashu URL-a artykułu + numerze fragmentu) - można go
odpalać cyklicznie, tak jak `ingest_matches.py`.

Domyślne źródła RSS (skonfigurowane w `app/config.py`, pole `news_rss_feeds`):
BarcaUniversal, BarcaBlog, BarcaNewsNetwork - wybrane ręcznie spośród dostępnych
feedów, bo jako jedyne z przetestowanych zwracają pełną treść artykułu
(`content:encoded`), a nie tylko krótki skrót.

## Uruchomienie (Tydzień 3)

Agent gada z modelem LLM działającym **lokalnie w [LM Studio](https://lmstudio.ai/)**
przez jego "Local Server" (API kompatybilne z OpenAI) - zero kosztów, zero
danych wysyłanych na zewnątrz. Wymaga jednorazowego przygotowania:

1. Zainstaluj [LM Studio](https://lmstudio.ai/) (desktopowa apka, macOS/Windows/Linux).
2. W LM Studio pobierz model wspierający wywoływanie narzędzi (tool/function calling).
   Przy braku dedykowanego GPU (samo CPU) polecany **Qwen3 4B** - dobry balans
   szybkości i jakości; mniejsze modele (np. Llama 3.2 3B) będą szybsze kosztem jakości.
3. W zakładce "Developer" / "Local Server" wczytaj model i uruchom serwer
   (domyślny port `1234`). Sprawdź dokładny identyfikator wczytanego modelu -
   musi się zgadzać z `LLM_MODEL` w `.env` (domyślnie `qwen3-4b`).
4. Jeśli używasz innego portu/modelu, ustaw w `.env`:
   ```
   LLM_BASE_URL=http://localhost:1234/v1
   LLM_MODEL=<identyfikator-modelu-z-lm-studio>
   ```

Zadaj agentowi pytanie o Barcelonę - sam zdecyduje, czy sięgnąć po wyniki
meczów (SQLite), wyszukać newsy (ChromaDB), czy jedno i drugie:

```bash
python -m app.agent.agent "Jaki był wynik ostatniego El Clasico?"
```

Wymaga uzupełnionych baz z Tygodnia 1 i 2 (`barca.db`, `chroma_store/`) oraz
działającego serwera LM Studio (patrz wyżej).

## Uruchomienie (Tydzień 4)

### Backend + frontend lokalnie (dev)

Backend (FastAPI, port 8000):
```bash
uvicorn app.main:app --reload
```

Frontend (React + Vite, port 5173) w osobnym terminalu:
```bash
cd frontend
npm install
npm run dev
```

Otwórz `http://localhost:5173` - prosty czat wysyła pytania do agenta przez
`POST /api/ask`. Wymaga uruchomionego LM Studio (patrz Tydzień 3) oraz baz
z Tygodnia 1/2.

### Docker

```bash
docker compose up --build
```

Uruchamia dwa kontenery: backend (`localhost:8000`) i frontend zbudowany
statycznie i serwowany przez nginx (`localhost:3000`). `barca.db` i
`chroma_store/` są montowane z hosta (bind mount), więc kontener widzi te same
dane co Ty lokalnie.

**Ważne:** LM Studio to aplikacja desktopowa z GUI - nie da się jej uruchomić
w kontenerze. Musi działać na hoście (tak jak w Tygodniu 3). LM Studio domyślnie
nasłuchuje tylko na `127.0.0.1` (loopback), a taki ruch nie przechodzi przez
zwykły mostek sieciowy Dockera - nawet przez `host.docker.internal` (sprawdzone:
connection refused). Dlatego serwis `backend` w `docker-compose.yml` używa
`network_mode: host` - wtedy `127.0.0.1:1234` w kontenerze to naprawdę loopback
Twojego komputera. Efekt uboczny: `ports:` dla backendu jest w tym trybie
ignorowane, ale i tak nasłuchuje na porcie 8000 hosta bezpośrednio.

Jeśli po przeładowaniu modelu w LM Studio odpowiedzi zaczną wyglądać jak bełkot
(a nie błąd) - sprawdź w ustawieniach ładowania modelu, czy "GPU Offload" nie
wrócił do wartości domyślnej. Na słabszych zintegrowanych GPU (np. Intel HD 620)
backend Vulkan potrafi się crashować (`ErrorDeviceLost`) albo cicho generować
uszkodzony tekst zamiast błędu - wymuszenie CPU (GPU Offload = 0) rozwiązuje oba.

### Testy

```bash
pytest -v                    # backend
cd frontend && npm test      # frontend
```

### CI/CD

`.github/workflows/ci.yml` uruchamia na push/PR do `main`: testy backendu
(pytest), testy frontendu (vitest) i próbne budowanie obu obrazów Dockera.
Repo jest już na GitHubie: https://github.com/DoMaN120/barca-ai-assistant

## Uruchomienie z jednego pliku

Backend serwuje zbudowany frontend sam - cała appka to jeden proces na
`http://localhost:8000`, bez osobnego serwera Node/nginx. Wymaga tego samego
co Tydzień 1-3 (`barca.db`, `chroma_store/`, uruchomione LM Studio).

### Linux - skrót na pulpicie

Jednorazowo:
```bash
cd frontend && npm install && npm run build && cd ..
bash scripts/install_desktop_shortcut.sh
```

Utworzy to skrót `.desktop` na Twoim pulpicie (wykrywanym przez `xdg-user-dir`,
więc działa niezależnie od języka systemu - np. `~/Pulpit` po polsku). Kliknięcie
odpala (bez okna terminala - `Terminal=true` w plikach `.desktop` bywa zawodne
pod GNOME/Wayland, więc go unikamy) `scripts/start.sh`, który buduje frontend
(jeśli trzeba), sprawdza czy LM Studio odpowiada, uruchamia `run_app.py`
i otwiera przeglądarkę. Logi lądują w `~/.local/share/barca-ai-assistant/run.log`
- przydatne, jeśli przeglądarka się nie otworzy.

### Windows - gotowy .exe

Gotowy plik `BarcaAIAssistant.exe` jest dołączony do
[GitHub Release](https://github.com/DoMaN120/barca-ai-assistant/releases) -
zbudowany automatycznie na `windows-latest` przez
`.github/workflows/build-windows-exe.yml` (PyInstaller + `--collect-all` dla
torch/chromadb/transformers, które dynamicznie importują własne submoduły).
Uruchom, poczekaj aż otworzy przeglądarkę. Wymaga zainstalowanego i
uruchomionego LM Studio na tym samym komputerze.

**Uwaga:** ten `.exe` jest budowany i publikowany automatycznie, ale nie był
przetestowany na prawdziwym Windows (budowany z Linuksa - Wine daje
niejednoznaczne wyniki dla aplikacji konsolowych, więc nie stanowi wiarygodnego
testu). Jeśli coś nie zadziała, daj znać z dokładnym komunikatem błędu.

## Struktura projektu

```
app/
  main.py               # FastAPI - endpointy /api/ask, /api/health
  config.py             # konfiguracja (zmienne środowiskowe)
  data/
    models.py           # model SQLAlchemy (tabela `matches`)
    ingest_matches.py    # pobieranie meczów z football-data.org
    ingest_news.py       # pobieranie newsów z RSS + zapis do ChromaDB
    embeddings.py        # liczenie embeddingów (sentence-transformers)
    chroma_client.py     # wspólny klient ChromaDB (ingestion + agent)
  agent/
    tools.py             # narzędzia agenta: get_matches, search_news
    agent.py             # pętla tool use / function calling (klient openai -> LM Studio)
frontend/                # React + Vite - prosty czat z agentem
  src/App.jsx
  src/api.js
tests/
  test_ingest_matches.py
  test_ingest_news.py
  test_agent.py
  test_api.py
run_app.py                # punkt wejścia dla skrótu z pulpitu i .exe (jeden proces, jeden port)
scripts/
  start.sh                 # buduje frontend (jeśli trzeba), sprawdza LM Studio, odpala run_app.py
  launch_silent.sh          # wrapper bez terminala (przekierowuje logi do pliku) - to woła skrót .desktop
  install_desktop_shortcut.sh
Dockerfile               # obraz backendu
frontend/Dockerfile      # obraz frontendu (build + nginx)
docker-compose.yml
.github/workflows/ci.yml
.github/workflows/build-windows-exe.yml   # buduje BarcaAIAssistant.exe na windows-latest
```
