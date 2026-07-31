"""
Launcher całej aplikacji - jeden proces, jeden port, otwiera przeglądarkę.

Ten plik jest punktem wejścia zarówno dla skrótu na pulpicie Linuksa, jak
i dla spakowanego .exe (PyInstaller) - patrz README, sekcja "Uruchomienie
z jednego pliku".

Wymaga zbudowanego frontendu (frontend/dist - patrz `npm run build`
w katalogu frontend/), inaczej serwowane jest samo API bez interfejsu.
"""
import threading
import time
import webbrowser

import uvicorn

from app.main import app

HOST = "127.0.0.1"
PORT = 8000


def _open_browser() -> None:
    time.sleep(1.5)  # daj uvicornowi chwilę na start, zanim otworzymy kartę
    webbrowser.open(f"http://{HOST}:{PORT}")


if __name__ == "__main__":
    threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run(app, host=HOST, port=PORT)
