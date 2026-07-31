#!/usr/bin/env bash
# Wrapper używany przez skrót na pulpicie - bez okna terminala (Terminal=true
# w plikach .desktop bywa zawodne pod GNOME/Wayland, więc tego unikamy).
# Logi lądują w pliku, żeby dało się zdiagnozować problem bez terminala.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$HOME/.local/share/barca-ai-assistant"
mkdir -p "$LOG_DIR"

exec "$PROJECT_DIR/scripts/start.sh" >> "$LOG_DIR/run.log" 2>&1
