#!/usr/bin/env bash
# Uruchamia całą aplikację (backend + frontend, jeden proces) i otwiera przeglądarkę.
# Używane przez skrót na pulpicie - patrz scripts/install_desktop_shortcut.sh.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

# Zbuduj frontend przy pierwszym uruchomieniu (albo po zmianach w src/)
if [ ! -d "frontend/dist" ]; then
    echo "Buduję frontend (pierwsze uruchomienie)..."
    (cd frontend && npm install && npm run build)
fi

# Ostrzeżenie (nieblokujące) jeśli LM Studio nie odpowiada - agent i tak
# spróbuje się połączyć i zwróci czytelny błąd we frontendzie, jeśli się nie uda
if ! curl -s --max-time 2 http://127.0.0.1:1234/v1/models > /dev/null 2>&1; then
    echo "UWAGA: LM Studio nie odpowiada na 127.0.0.1:1234 - uruchom je i włącz Local Server, zanim zadasz pytanie."
fi

python3 run_app.py
