"""STL-Lotse als Windows-Programm: Server auf 127.0.0.1, eigenes Fenster und Symbol neben der Uhr.

    pythonw windows/start.py             startet oder holt das laufende Fenster nach vorn
    pythonw windows/start.py --beenden   beendet das laufende Exemplar (benutzt das Setup)

STL_COPILOT_DATEN legt für Tests einen anderen Datenordner fest; damit läuft ein eigenes Exemplar.
"""
import hashlib
import logging
import mimetypes
import os
import socket
import subprocess
import sys
import threading
import time
import winreg
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from windows import symbol  # noqa: E402

NAME = "STL-Lotse"
FOLDER = "STL-Copilot"  # Datenordner heißt weiter wie vor 1.12.0, sonst fehlen nach dem Update alle Einstellungen und Favoriten
PORT = 47815  # fester Wunschport, damit sich das Fenster Slicer-Freigaben merkt; ist er belegt, gilt ein freier
OTHER = os.environ.get("STL_COPILOT_DATEN")
DATA = Path(OTHER or Path(os.environ["LOCALAPPDATA"], FOLDER))
TAG = "-" + hashlib.sha256(str(DATA).lower().encode()).hexdigest()[:8] if OTHER else ""
TITLE, MUTEX = NAME + TAG, "Local\\STL-Copilot-laeuft" + TAG
TEXTS = {
    "open": ("Öffnen", "Open"), "quit": ("Beenden", "Quit"),
    "runs": ("STL-Lotse läuft hier weiter. Klicke auf das Symbol, um das Fenster wieder zu öffnen. Mit der rechten "
             "Maustaste beendest du es.",
             "STL-Lotse keeps running here. Click the icon to open the window again, right-click to quit."),
    "failed": ("STL-Lotse konnte nicht starten. Einzelheiten stehen in dieser Datei:\n\n",
               "STL-Lotse could not start. Details are in this file:\n\n"),
}
log = logging.getLogger("stl-copilot.windows")


def text(key):
    german = symbol.kernel32.GetUserDefaultUILanguage() & 0x3FF == 7
    return TEXTS[key][0 if german else 1]


def open_log():
    """pythonw hat keine Konsole, alle Meldungen landen in einer Datei."""
    path = DATA / "protokoll.txt"
    if path.exists() and path.stat().st_size > 1_000_000:
        path.replace(DATA / "protokoll-alt.txt")
    sys.stdout = sys.stderr = open(path, "a", encoding="utf-8", buffering=1)
    return path


def listen():
    for port in (PORT, 0):
        s = socket.socket()
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            s.bind(("127.0.0.1", port))
            return s
        except OSError:
            s.close()
    raise OSError("Kein freier Port auf 127.0.0.1")


class Server:
    def __init__(self):
        os.environ.update(DATA_DIR=str(DATA), LIBRARY_ROOT=str(DATA / "-"), NAS_ROOT=str(DATA / "-"))
        for name in ("ADMIN_USER", "ADMIN_PASSWORD"):
            os.environ.pop(name, None)
        # Dateitypen nicht aus der Registry, dort tragen andere Programme gern Falsches ein
        mimetypes.init([])
        import uvicorn

        from app import desktop, main, previews
        self.desktop, self.previews = desktop, previews
        desktop.activate()
        self.sock = listen()
        self.port = self.sock.getsockname()[1]
        self.uv = uvicorn.Server(uvicorn.Config(
            desktop.Guard(main.app, self.port), proxy_headers=False, server_header=False, access_log=False,
            log_config=None, timeout_graceful_shutdown=2))
        self.thread = threading.Thread(target=self.uv.run, kwargs={"sockets": [self.sock]}, daemon=True)

    def start(self):
        self.thread.start()
        end = time.time() + 60
        while not self.uv.started:
            if not self.thread.is_alive() or time.time() > end:
                raise RuntimeError("Der Server ist nicht gestartet")
            time.sleep(0.05)
        log.info("Bereit auf 127.0.0.1:%s", self.port)

    def url(self):
        return f"http://127.0.0.1:{self.port}/start?key={self.desktop.new_key()}"

    def stop(self):
        self.previews.stop_jobs()
        self.uv.should_exit = True
        self.thread.join(6)


def browsers():
    """Edge ist bei Windows dabei, Chrome kann dasselbe."""
    for exe in ("msedge.exe", "chrome.exe"):
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                path = winreg.QueryValue(hive, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe}")
            except OSError:
                continue
            path = path.strip('"')
            if os.path.isfile(path):
                yield path


class Window:
    """Browserfenster ohne Adresszeile mit eigenem Profil, getrennt vom normalen Browser des Benutzers."""

    def __init__(self, server, closed):
        self.server, self.closed, self.proc, self.lock = server, closed, None, threading.Lock()

    def show(self):
        threading.Thread(target=self._show, daemon=True).start()

    def _show(self):
        with self.lock:
            if self.proc and self.proc.poll() is None:
                # Doppelklick: das Fenster ist vielleicht noch im Aufbau
                for _ in range(20):
                    found = symbol.windows_of(self.proc.pid)
                    if found:
                        return symbol.to_front(found[0])
                    if self.proc.poll() is not None:
                        break
                    time.sleep(0.1)
            url = self.server.url()
            exe = next(browsers(), None)
            if not exe:
                log.warning("Weder Edge noch Chrome gefunden, nehme den Standardbrowser")
                os.startfile(url)
                return
            self.proc = subprocess.Popen([
                exe, "--app=" + url, f"--user-data-dir={DATA / 'fenster'}", "--no-first-run", "--no-default-browser-check",
                "--disable-sync", "--disable-background-mode", "--disable-extensions", "--hide-crash-restore-bubble",
                "--window-size=1360,900"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            threading.Thread(target=self._watch, args=(self.proc,), daemon=True).start()

    def _watch(self, proc):
        proc.wait()
        self.closed()

    def close(self):
        p = self.proc
        if not p or p.poll() is not None:
            return
        for hwnd in symbol.windows_of(p.pid):
            symbol.close(hwnd)
        try:
            p.wait(4)
        except subprocess.TimeoutExpired:
            p.kill()


def quit_running():
    """Für das Setup: laufendes Exemplar beenden und warten, bis seine Dateien frei sind."""
    end = time.time() + 25
    while symbol.exists(MUTEX) and time.time() < end:
        symbol.tell(TITLE, symbol.WM_QUIT_APP)
        time.sleep(0.3)
    return int(symbol.exists(MUTEX))


def run():
    if not symbol.claim(MUTEX):
        # Das erste Exemplar ist vielleicht selbst noch beim Starten
        for _ in range(100):
            if symbol.tell(TITLE, symbol.WM_SHOW):
                return 0
            time.sleep(0.2)
        return 1
    DATA.mkdir(parents=True, exist_ok=True)
    path = open_log()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    server = window = None
    ending = threading.Event()

    def finish():
        if ending.is_set():
            return
        ending.set()
        if window:
            window.close()
        if server:
            server.stop()

    try:
        server = Server()
        server.start()
        hint = DATA / "hinweis-gezeigt"

        def closed():
            if not ending.is_set() and not hint.exists():
                hint.touch()
                tray.balloon(text("runs"))
        window = Window(server, closed)
        tray = symbol.Tray(TITLE, Path(__file__).with_name("stl-copilot.ico"), [
            (text("open"), window.show), None, (text("quit"), lambda: tray.quit())], window.show, finish)
        window.show()
        tray.loop()
        finish()
        log.info("Beendet")
    except Exception:
        log.exception("Start fehlgeschlagen")
        finish()
        symbol.message(NAME, text("failed") + str(path))
        return 1
    return 0


if __name__ == "__main__":
    code = quit_running() if "--beenden" in sys.argv else run()
    # Hintergrundarbeiten (Einlesen, Vorschauen) nicht abwarten: SQLite und die Vorschaudateien vertragen das
    logging.shutdown()
    os._exit(code)
