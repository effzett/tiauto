#!/usr/bin/env python3
"""
Lokaler Build (gleich wie in der CI): erzeugt das Programm für das aktuelle System.

    pip install -r requirements-dev.txt
    python build.py

Ergebnis:
    macOS:   dist/Toleranzintervall-Rechner.app
    Windows: dist/Toleranzintervall-Rechner/Toleranzintervall-Rechner.exe
    Linux:   dist/Toleranzintervall-Rechner/Toleranzintervall-Rechner

Releases für alle Plattformen baut GitHub Actions (.github/workflows/release.yml),
ausgelöst durch einen Tag wie v1.4.0.
"""
import subprocess
import sys
from pathlib import Path

with open('THIRD_PARTY_LICENSES.txt', 'w', encoding='utf-8') as f:
    subprocess.run([sys.executable, 'packaging/collect_licenses.py'], stdout=f, check=True)

subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                'Toleranzintervall-Rechner.spec'], check=True)

exe = Path('dist/Toleranzintervall-Rechner.app' if sys.platform == 'darwin'
           else 'dist/Toleranzintervall-Rechner')
print(f'\n✓ Build fertig: {exe}')
print('  Selbsttest:  ' + ('dist/Toleranzintervall-Rechner.app/Contents/MacOS/Toleranzintervall-Rechner'
                          if sys.platform == 'darwin' else str(exe / 'Toleranzintervall-Rechner'))
      + ' --selftest')
