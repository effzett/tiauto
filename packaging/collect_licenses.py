#!/usr/bin/env python3
"""Erzeugt THIRD_PARTY_LICENSES.txt aus den tatsächlich installierten Paketen.

Wird in der CI vor PyInstaller aufgerufen, damit Versionen und Lizenztexte
immer zum gebauten Paket passen:

    python packaging/collect_licenses.py > THIRD_PARTY_LICENSES.txt
"""
import platform
import re
import sys
import sysconfig
from importlib import metadata
from pathlib import Path

# Laufzeit-Abhängigkeiten, die im fertigen Programm stecken
ROOTS = ['PySide6-Essentials', 'numpy', 'scipy', 'reportlab']
REPO = 'https://github.com/effzett/tiauto'


def closure(names):
    """Alle Pakete inkl. Abhängigkeiten (ohne optionale Extras)."""
    seen, todo = {}, list(names)
    while todo:
        n = todo.pop()
        try:
            d = metadata.distribution(n)
        except metadata.PackageNotFoundError:
            continue
        key = re.sub(r'[-_.]+', '-', d.metadata['Name']).lower()
        if key in seen:
            continue
        seen[key] = d
        for req in d.requires or []:
            if 'extra ==' in req:
                continue
            todo.append(req.split(';')[0].split('[')[0].split('<')[0].split('>')[0]
                        .split('=')[0].split('!')[0].split('~')[0].strip())
    return dict(sorted(seen.items()))


def license_files(d):
    for f in d.files or []:
        s = str(f).lower()
        name = Path(s).name
        if ('.dist-info/' in s) and ('licen' in name or 'copying' in name or 'notice' in name
                                     or '/licenses/' in s):
            p = Path(d.locate_file(f))
            if p.is_file():
                yield str(f), p.read_text(encoding='utf-8', errors='replace')


def main():
    dists = closure(ROOTS)
    qt_ver = dists['pyside6-essentials'].version if 'pyside6-essentials' in dists else '?'
    out = []
    w = out.append
    w('Toleranzintervall-Rechner – Lizenzen von Drittsoftware')
    w('=' * 60)
    w('')
    w('Der Toleranzintervall-Rechner selbst steht unter der MIT-Lizenz (siehe LICENSE).')
    w('')
    w('HINWEIS NACH LGPL-3.0, Abschnitt 4: Dieses Programm verwendet die Bibliotheken')
    w(f'Qt 6 und Qt for Python (PySide6, Shiboken6) in Version {qt_ver}. Sie stehen')
    w('unter der GNU Lesser General Public License Version 3 (LGPL-3.0). Kopien der')
    w('LGPL-3.0 und der GNU GPL Version 3 liegen bei (LGPL-3.0.txt, GPL-3.0.txt).')
    w('')
    w('Qt und PySide6 sind unverändert und dynamisch eingebunden (eigene Dateien im')
    w('Programmordner bzw. im App-Bundle). Sie können durch eine eigene, schnitt-')
    w('stellenkompatible Version ersetzt werden, indem die entsprechenden Dateien')
    w('ausgetauscht werden (Ordner "_internal/PySide6" bzw. unter macOS')
    w('"Contents/Frameworks/PySide6").')
    w('')
    w('Den vollständigen Quellcode der mitgelieferten Qt- und PySide6-Version stellen')
    w(f'wir bereit unter: {REPO}/releases/tag/qt-src-{qt_ver}')
    w('Er bleibt dort verfügbar, solange diese Programmversion verteilt wird.')
    w('')
    w(f'Erstellt für: {platform.system()} {platform.machine()}, Python {platform.python_version()}')
    w('')
    w('Enthaltene Pakete:')
    for d in dists.values():
        lic = d.metadata.get('License-Expression') or (d.metadata.get('License') or '').splitlines()[0:1]
        lic = lic if isinstance(lic, str) else (lic[0] if lic else 'siehe unten')
        w(f'  - {d.metadata["Name"]} {d.version}: {lic[:70]}')
    w(f'  - Python {platform.python_version()}: PSF-2.0')
    w('  - PyInstaller-Bootloader: GPL mit Bootloader-Ausnahme (erlaubt Programme unter beliebiger Lizenz)')
    w('')

    for d in dists.values():
        w('')
        w('#' * 72)
        w(f'# {d.metadata["Name"]} {d.version}')
        w('#' * 72)
        found = False
        for name, text in license_files(d):
            found = True
            w(f'--- {name} ---')
            w(text.rstrip())
            w('')
        if not found:
            lic = d.metadata.get('License-Expression') or d.metadata.get('License') or '?'
            w(f'Lizenz laut Paket-Metadaten: {lic}')
            if 'LGPL' in lic or 'GPL' in lic:
                w('Lizenztext: siehe LGPL-3.0.txt und GPL-3.0.txt.')

    try:
        pyi = metadata.distribution('pyinstaller')
        w('')
        w('#' * 72)
        w(f'# PyInstaller {pyi.version} (nur der mitgelieferte Bootloader)')
        w('#' * 72)
        for name, text in license_files(pyi):
            w(f'--- {name} ---')
            w(text.rstrip())
            w('')
    except metadata.PackageNotFoundError:
        pass

    py_lic = Path(sysconfig.get_paths()['stdlib']) / 'LICENSE.txt'
    w('')
    w('#' * 72)
    w(f'# Python {platform.python_version()}')
    w('#' * 72)
    w(py_lic.read_text(encoding='utf-8', errors='replace') if py_lic.exists()
      else 'PSF License Version 2, siehe https://docs.python.org/3/license.html')

    sys.stdout.reconfigure(encoding='utf-8')
    print('\n'.join(out))


if __name__ == '__main__':
    main()
