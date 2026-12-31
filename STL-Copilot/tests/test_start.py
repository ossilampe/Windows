"""Startprogramm für Windows (Ordner windows/)."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

H = {"x-stl-copilot": "1"}


@pytest.mark.skipif(os.name != "nt", reason="nur unter Windows")
def test_program_starts_once_and_quits(tmp_path):
    """Echter Start ohne Fenster: Server, Symbol, zweites Exemplar, Beenden."""
    code = ("import sys, os; sys.path.insert(0, r'%s'); from windows import start; start.browsers = lambda: iter([sys.executable]); "
            "c = start.run(); os._exit(c)" % Path(__file__).parent.parent)
    env = {**os.environ, "STL_COPILOT_DATEN": str(tmp_path / "daten"), "PYTHONUTF8": "1", "ADMIN_USER": "x",
           "ADMIN_PASSWORD": "nur-ein-testwert"}
    p = subprocess.Popen([sys.executable, "-c", code], env=env)
    log = tmp_path / "daten" / "protokoll.txt"
    try:
        end = time.time() + 40
        while time.time() < end and not (log.exists() and "Bereit auf" in log.read_text("utf-8")):
            time.sleep(.1)
        port = re.search(r"Bereit auf 127\.0\.0\.1:(\d+)", log.read_text("utf-8"))[1]
        import httpx
        st = httpx.get(f"http://127.0.0.1:{port}/api/v1/status").json()
        assert st["desktop"] and not st["setup"]
        r = httpx.post(f"http://127.0.0.1:{port}/api/v1/login", json={"name": "x", "password": "nur-ein-testwert"}, headers=H)
        assert r.status_code == 401
        start = [sys.executable, str(Path(__file__).parent.parent / "windows" / "start.py")]
        assert subprocess.run(start, env=env, timeout=30).returncode == 0 and p.poll() is None
        assert subprocess.run([*start, "--beenden"], env=env, timeout=40).returncode == 0
        assert p.wait(10) == 0
        assert "Beendet" in log.read_text("utf-8")
        assert subprocess.run([*start, "--beenden"], env=env, timeout=40).returncode == 0
    finally:
        if p.poll() is None:
            p.kill()


@pytest.mark.skipif(os.name != "nt", reason="nur unter Windows")
def test_new_name_keeps_old_data(monkeypatch):
    """Seit 1.12.0 heißt das Programm STL-Lotse. Datenordner und Setup-Datei müssen den alten Namen behalten."""
    monkeypatch.syspath_prepend(str(Path(__file__).parent.parent))
    monkeypatch.delenv("STL_COPILOT_DATEN", raising=False)
    from windows import start
    assert start.NAME == "STL-Lotse" and start.DATA == Path(os.environ["LOCALAPPDATA"], "STL-Copilot")
    iss = Path(start.__file__).with_name("setup.iss").read_text("utf-8-sig")
    for part in ("AppId={{7C0B1E52-3D0E-4C55-9C57-5D1C0E6B8A41}", "OutputBaseFilename=STL-Copilot-Setup-{#Version}",
                 r"{localappdata}\STL-Copilot'", r"{autodesktop}\STL-Copilot.lnk", r"{autoprograms}\STL-Copilot.lnk"):
        assert part in iss
