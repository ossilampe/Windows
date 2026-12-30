"""Baut die Setup-Datei für Windows. Braucht Python 3.12 (64 Bit) und Inno Setup 6.

    python windows/bauen.py             fertiges Setup in windows/ausgabe
    python windows/bauen.py --ohne-setup   nur den Programmordner windows/bau/programm
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD, OUT = HERE / "bau", HERE / "ausgabe"
PROG = BUILD / "programm"
PYTHON = "3.12.10"  # letzte Ausgabe von 3.12 mit fertigen Windows-Dateien
URL = f"https://www.python.org/ftp/python/{PYTHON}/python-{PYTHON}-embed-amd64.zip"
SHA256 = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"
# Teile, die nur zum Entwickeln da sind
SPARE = ("numpy/tests", "numpy/*/tests", "numpy/f2py", "numpy/_core/include", "numpy/_core/lib", "pypdfium2_cli", "bin")


def fetch():
    target = BUILD / URL.rsplit("/", 1)[1]
    if not target.exists():
        BUILD.mkdir(exist_ok=True)
        print("Lade", URL, flush=True)
        with urllib.request.urlopen(URL, timeout=60) as r:
            target.write_bytes(r.read())
    found = hashlib.sha256(target.read_bytes()).hexdigest()
    if found != SHA256:
        target.unlink()
        sys.exit(f"Prüfsumme von {target.name} stimmt nicht: {found}")
    return target


def licences(site):
    """Lizenztexte aller mitgelieferten Bausteine einsammeln; fehlt einer, bricht der Bau ab."""
    out = PROG / "lizenzen"
    out.mkdir()
    shutil.copy(ROOT / "LICENSE", out / "STL-Copilot.txt")
    shutil.copy(PROG / "python" / "LICENSE.txt", out / "Python.txt")
    shutil.copy(ROOT / "app/static/vendor/three-LICENSE.txt", out / "three.js.txt")
    missing, table = [], [f"Python {PYTHON}", "three.js"]
    for info in sorted(site.glob("*.dist-info")):
        meta = (info / "METADATA").read_text("utf-8").split("\n\n")[0]
        name, version = (re.search(rf"^{k}: (.+)$", meta, re.M)[1].strip() for k in ("Name", "Version"))
        files = [f for f in info.rglob("*") if f.is_file() and (
            "licenses" in f.relative_to(info).parts or re.search(r"licen[cs]e|copying|notice|authors", f.name, re.I))]
        extra = HERE / "lizenzen" / f"{name}.txt"
        if extra.exists():
            files.append(extra)
        if not files:
            missing.append(name)
        for f in files:
            tail = "" if len(files) == 1 else " - Zusatz" if f == extra else " - " + "_".join(p for p in f.relative_to(info).parts if p != "licenses")
            label = name + tail
            shutil.copy(f, out / (label if label.endswith((".txt", ".md")) else label + ".txt"))
        kind = re.search(r"^License-Expression: (.+)$", meta, re.M) or re.search(r"^License: (.{1,80})$", meta, re.M)
        table.append(f"{name} {version}" + (f" ({kind[1].strip()})" if kind else ""))
    if missing:
        sys.exit("Ohne Lizenztext: " + ", ".join(missing))
    (out / "Übersicht.txt").write_text(
        "STL-Copilot steht unter der GNU AGPL-3.0 (STL-Copilot.txt). Quellcode: https://github.com/ossilampe/Docker und\n"
        "https://github.com/ossilampe/Windows\n\n"
        "STL-Copilot für Windows enthält außerdem diese Bausteine. Ihre Lizenztexte liegen in diesem Ordner.\n\n"
        + "\n".join(table) + "\n", "utf-8")


def programme():
    if sys.version_info[:2] != (3, 12) or sysconfig.get_platform() != "win-amd64":
        sys.exit("Bitte mit Python 3.12 (64 Bit) unter Windows ausführen")
    archive = fetch()
    if PROG.exists():
        shutil.rmtree(PROG)
    py, site = PROG / "python", PROG / "python" / "Lib" / "site-packages"
    with zipfile.ZipFile(archive) as z:
        z.extractall(py)
    # Nur diese Ordner werden durchsucht, ein auf dem PC installiertes Python bleibt außen vor
    (py / "python312._pth").write_text("python312.zip\n.\nLib\\site-packages\n..\n", "ascii")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--only-binary", ":all:",
                    "--no-compile", "--target", str(site), "-r", str(ROOT / "requirements.txt")], check=True)
    licences(site)
    for pattern in SPARE:
        for p in site.glob(pattern):
            shutil.rmtree(p)
    skip = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(ROOT / "app", PROG / "app", ignore=skip)
    (PROG / "windows").mkdir()
    for name in ("__init__.py", "start.py", "symbol.py", "stl-copilot.ico"):
        shutil.copy(HERE / name, PROG / "windows")
    # Fertig übersetzt, damit im Programmordner später nichts mehr geschrieben wird
    subprocess.run([sys.executable, "-m", "compileall", "-q", "-j", "0", "--invalidation-mode", "unchecked-hash",
                    str(site), str(PROG / "app"), str(PROG / "windows")], check=True)
    # Gegenprobe mit dem mitgelieferten Python: alle Bausteine laden
    subprocess.run([str(py / "python.exe"), "-B", "-c", "import app.main, app.mesh, cascadio, fast_simplification, "
                    "pypdfium2, lxml.etree, windows.start"], check=True, cwd=BUILD,
                   env={**os.environ, "DATA_DIR": str(BUILD / "probe")})


def compiler():
    places = [shutil.which("ISCC")] + [Path(os.environ[v], *sub, "Inno Setup 6", "ISCC.exe") for v, sub in (
        ("ProgramFiles(x86)", ()), ("ProgramFiles", ()), ("LOCALAPPDATA", ("Programs",))) if v in os.environ]
    return next((str(p) for p in places if p and Path(p).is_file()), None) or sys.exit("Inno Setup 6 fehlt")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--ohne-setup", action="store_true")
    a = a.parse_args()
    version = re.search(r'VERSION = "([\d.]+)"', (ROOT / "app/__init__.py").read_text("utf-8"))[1]
    programme()
    size = sum(f.stat().st_size for f in PROG.rglob("*") if f.is_file())
    print(f"Programmordner fertig, {size / 1e6:.0f} MB", flush=True)
    if a.ohne_setup:
        return
    OUT.mkdir(exist_ok=True)
    subprocess.run([compiler(), "/Qp", f"/DVersion={version}", str(HERE / "setup.iss")], check=True)
    setup = OUT / f"STL-Copilot-Setup-{version}.exe"
    print(f"{setup}  {setup.stat().st_size / 1e6:.1f} MB\nSHA256 {hashlib.sha256(setup.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
