#!/usr/bin/env python3
"""
Baut die Webversion nach web/dist/ (nur statische Dateien).

    python3 web/build.py              bauen
    python3 web/build.py --serve      bauen und unter http://localhost:8765 zeigen
    python3 web/build.py --zip        zusätzlich ZIP zum Hochladen
    python3 web/build.py --test       bauen und alle Tests unter Pyodide ausführen (braucht Node)

Der Rechenkern wird Byte für Byte aus ../src kopiert, nie angepasst.
Pyodide (Python für den Browser) samt numpy und scipy wird in fester Version
geladen, per Prüfsumme kontrolliert und in web/vendor/ aufgehoben. Der Bau braucht
nur die Python-Standardbibliothek und curl.
"""

import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

WEB = Path(__file__).resolve().parent
REPO = WEB.parent
DIST = WEB / 'dist'

PYODIDE = '314.0.8'
PYODIDE_SHA512 = '74Wq1kXOC+CCEzAfxuRAO701nAcCMLjf8NrwvWpu8S41dVMXwXmLQ05dYB+F4e46AdnGo0oq7YHSVUpHsoarLQ=='
NPM = f'https://registry.npmjs.org/pyodide/-/pyodide-{PYODIDE}.tgz'
CDN = f'https://cdn.jsdelivr.net/pyodide/v{PYODIDE}/full/'
GITHUB = f'https://github.com/pyodide/pyodide/releases/download/{PYODIDE}/pyodide-{PYODIDE}.tar.bz2'
VENDOR = WEB / 'vendor' / PYODIDE
LAUFZEIT = ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm',
            'python_stdlib.zip', 'pyodide-lock.json']
KERN = ['src/__init__.py', 'src/tolerance_intervals.py', 'src/data_input.py']


def sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    with open(pfad, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def lade(url: str, ziel: Path) -> bool:
    teil = ziel.with_name(ziel.name + '.teil')
    print(f'  lade {url}')
    ok = subprocess.run(['curl', '-fsSL', '--retry', '2', '-o', str(teil), url]).returncode == 0
    if ok:
        teil.replace(ziel)
    return ok


def hole_laufzeit():
    VENDOR.mkdir(parents=True, exist_ok=True)
    if all((VENDOR / d).exists() for d in LAUFZEIT):
        return
    tgz = VENDOR / 'pyodide.tgz'
    if not tgz.exists() and not lade(NPM, tgz):
        sys.exit('Pyodide ließ sich nicht laden (registry.npmjs.org).')
    ist = base64.b64encode(hashlib.sha512(tgz.read_bytes()).digest()).decode()
    if ist != PYODIDE_SHA512:
        sys.exit(f'Prüfsumme von {tgz} stimmt nicht. Datei löschen und neu bauen.')
    with tarfile.open(tgz) as t:
        for d in LAUFZEIT:
            (VENDOR / d).write_bytes(t.extractfile(f'package/{d}').read())


def hole_pakete(namen) -> list:
    """Lädt Pakete samt Abhängigkeiten; die Prüfsummen stehen in pyodide-lock.json."""
    lock = json.loads((VENDOR / 'pyodide-lock.json').read_text(encoding='utf-8'))['packages']
    offen, dateien = list(namen), {}
    while offen:
        p = lock[offen.pop()]
        if p['file_name'] not in dateien:
            dateien[p['file_name']] = p['sha256']
            offen += p['depends']

    def fehlt():
        return [d for d, s in dateien.items()
                if not (VENDOR / d).exists() or sha256(VENDOR / d) != s]

    for d in fehlt():
        if not lade(CDN + d, VENDOR / d):
            break
    rest = fehlt()
    if rest:      # Ausweichweg: vollständiges Archiv (rund 340 MB) von GitHub
        archiv = VENDOR / 'voll.tar.bz2'
        if not archiv.exists() and not lade(GITHUB, archiv):
            sys.exit('Pakete ließen sich weder von jsDelivr noch von GitHub laden.')
        with tarfile.open(archiv) as t:
            for m in t:
                name = m.name.rsplit('/', 1)[-1]
                if name in rest:
                    (VENDOR / name).write_bytes(t.extractfile(m).read())
    if fehlt():
        sys.exit('Prüfsumme falsch oder Datei fehlt: ' + ', '.join(fehlt()))
    return sorted(dateien)


def zip_schreiben(ziel: Path, eintraege):
    """ZIP mit festen Zeitstempeln: gleicher Inhalt ergibt gleiche Datei."""
    with zipfile.ZipFile(ziel, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, daten in eintraege:
            info = zipfile.ZipInfo(name, (2027, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, daten)


def baue():
    version = (WEB / 'VERSION').read_text(encoding='utf-8').strip()
    kern = re.search(r'__version__ = "([^"]+)"',
                     (REPO / 'src/__init__.py').read_text(encoding='utf-8')).group(1)
    kern_sha = sha256(REPO / 'src/tolerance_intervals.py')

    print(f'Webversion {version}, Rechenkern {kern}, Pyodide {PYODIDE}')
    hole_laufzeit()
    pakete = hole_pakete(['numpy', 'scipy'])

    # Bestehende Dateien werden überschrieben statt gelöscht
    py = DIST / f'pyodide-{PYODIDE}'
    py.mkdir(parents=True, exist_ok=True)
    for d in LAUFZEIT + pakete:
        if not (py / d).exists() or sha256(py / d) != sha256(VENDOR / d):
            shutil.copyfile(VENDOR / d, py / d)

    # Als ZIP, weil manche Webserver .py-Dateien ausführen statt ausliefern
    zip_schreiben(DIST / 'kern.zip',
                  [(d, (REPO / d).read_bytes()) for d in KERN]
                  + [('bridge.py', (WEB / 'bridge.py').read_bytes())])

    app = sorted((WEB / 'app').iterdir())
    stand = hashlib.sha256((DIST / 'kern.zip').read_bytes()
                           + b''.join(p.read_bytes() for p in app if p.is_file())).hexdigest()[:10]
    ersetze = {'@WEB@': version, '@KERN@': kern, '@KERNSHA@': kern_sha, '@KERNSHA8@': kern_sha[:8],
               '@PYODIDE@': PYODIDE, '@STAND@': stand}
    for p in app:
        if not p.is_file() or p.name == '.DS_Store':
            continue
        text = p.read_text(encoding='utf-8')
        for alt, neu in ersetze.items():
            text = text.replace(alt, neu)
        ziel = '.htaccess' if p.name == 'htaccess' else p.name
        (DIST / ziel).write_text(text, encoding='utf-8')
    shutil.copyfile(REPO / 'toleranzintervalle.pdf', DIST / 'toleranzintervalle.pdf')
    (DIST / 'version.json').write_text(json.dumps(
        {'web': version, 'kern': kern, 'kern_sha256': kern_sha, 'pyodide': PYODIDE},
        indent=2) + '\n', encoding='utf-8')
    mb = sum(p.stat().st_size for p in DIST.rglob('*') if p.is_file()) / 1e6
    print(f'Fertig: {DIST} ({mb:.0f} MB)')
    return version


def packe(version: str):
    ziel = WEB / f'tiauto-web-{version}.zip'
    zip_schreiben(ziel, [(f'tiauto/{p.relative_to(DIST).as_posix()}', p.read_bytes())
                         for p in sorted(DIST.rglob('*'))
                         if p.is_file() and p.name != '.DS_Store'])
    print(f'ZIP: {ziel}')


def serviere(port=8765):
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class H(SimpleHTTPRequestHandler):
        extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                          '.mjs': 'text/javascript', '.js': 'text/javascript',
                          '.wasm': 'application/wasm'}

        def end_headers(self):
            self.send_header('Cache-Control', 'no-cache')
            super().end_headers()

        def log_message(self, *a):
            pass

    print(f'http://localhost:{port}  (Ende mit Strg+C)', flush=True)
    try:
        ThreadingHTTPServer(('127.0.0.1', port), partial(H, directory=str(DIST))).serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == '__main__':
    unbekannt = set(sys.argv[1:]) - {'--serve', '--zip', '--test'}
    if unbekannt:
        sys.exit(__doc__)
    v = baue()
    if '--test' in sys.argv:
        hole_pakete(['pytest'])
        code = subprocess.run(['node', str(WEB / 'tests/pyodide.mjs')]).returncode
        if code:
            sys.exit(code)
    if '--zip' in sys.argv:
        packe(v)
    if '--serve' in sys.argv:
        serviere()
