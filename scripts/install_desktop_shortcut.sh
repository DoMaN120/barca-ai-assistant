#!/usr/bin/env bash
# Instaluje skrót "Barca AI Assistant" na pulpicie (jednorazowo).
# Uruchom: bash scripts/install_desktop_shortcut.sh
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
SHORTCUT_PATH="$DESKTOP_DIR/BarcaAIAssistant.desktop"

mkdir -p "$DESKTOP_DIR"

cat > "$SHORTCUT_PATH" <<EOF
[Desktop Entry]
Type=Application
Name=Barca AI Assistant
Comment=Lokalny asystent AI o FC Barcelonie (SQLite + ChromaDB + LM Studio)
Exec=bash "$PROJECT_DIR/scripts/launch_silent.sh"
Path=$PROJECT_DIR
Terminal=false
Icon=applications-internet
Categories=Utility;
EOF

chmod +x "$SHORTCUT_PATH"

# Nautilus (pliki GNOME) traktuje nowe skróty .desktop jako niezaufane, dopóki
# nie zostaną oznaczone jako "trusted" w swoich metadanych - bez tego trzeba by
# kliknąć prawym -> "Zezwól na uruchomienie" ręcznie przy pierwszym użyciu.
if command -v gio > /dev/null 2>&1; then
    gio set "$SHORTCUT_PATH" metadata::trusted true 2>/dev/null || true
fi

echo "Gotowe: $SHORTCUT_PATH"
echo "Jeśli podwójne kliknięcie nie uruchamia appki, kliknij prawym na ikonie i wybierz 'Zezwól na uruchomienie' / 'Allow Launching'."
echo "Logi (jeśli coś nie zadziała, przeglądarka się nie otworzy itp.): $HOME/.local/share/barca-ai-assistant/run.log"
