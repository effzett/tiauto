# -*- mode: python ; coding: utf-8 -*-
# Plattformübergreifende PyInstaller-Spec für den Toleranzintervall-Rechner.
# Ersetzt die bisherige, nur für macOS passende Spec.
#
# Aufruf (auf dem jeweiligen Zielsystem, PyInstaller kann nicht cross-kompilieren):
#     pyinstaller --noconfirm --clean Toleranzintervall-Rechner.spec
#
# Ergebnis (immer "onedir", siehe PLAN.md):
#     Windows: dist/Toleranzintervall-Rechner/Toleranzintervall-Rechner.exe
#     Linux:   dist/Toleranzintervall-Rechner/Toleranzintervall-Rechner
#     macOS:   dist/Toleranzintervall-Rechner.app

import re
import sys
from pathlib import Path

APP_NAME = 'Toleranzintervall-Rechner'
BUNDLE_ID = 'de.zenmeister.toleranzintervall'

# Version aus der einzigen Quelle lesen: src/__init__.py (__version__ = "x.y.z")
_init = Path('src/__init__.py').read_text(encoding='utf-8')
VERSION = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', _init).group(1)

# Icon: PyInstaller wandelt PNG mit Pillow selbst in .ico/.icns um.
ICON = 'icon.png' if Path('icon.png').exists() else None

# Mitgelieferte Dateien. Lizenzen: LICENSE (MIT), THIRD_PARTY_LICENSES.txt
# (wird in der CI von packaging/collect_licenses.py erzeugt), LGPL/GPL-Texte für Qt.
DATAS = [('toleranzintervalle.pdf', '.')]
DATAS += [(f, '.') for f in ('LICENSE', 'THIRD_PARTY_LICENSES.txt',
                             'licenses/LGPL-3.0.txt', 'licenses/GPL-3.0.txt') if Path(f).exists()]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=DATAS,
    hiddenimports=[],   # scipy.special._cdflib gibt es in scipy 1.18 nicht mehr
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Nicht benötigte Qt-/Python-Module weglassen (spart Platz)
    excludes=['tkinter', 'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets',
              'PySide6.Qt3DCore', 'PySide6.QtQuick', 'PySide6.QtQml'],
    noarchive=False,
    optimize=0,
)
# Qt-Teile entfernen, die die App nicht braucht. Wichtig: Qt Virtual Keyboard
# ist nur unter GPL-3.0 (nicht LGPL) erhältlich und darf in einer MIT-App mit
# LGPL-Qt nicht mitgeliefert werden. Qml/Quick/Pdf werden nur von diesem bzw.
# vom PDF-Bildformat-Plugin nachgezogen.
_QT_DROP = ('virtualkeyboard', 'qt6quick', 'qt6qml', 'qt6pdf', 'qtquick', 'qtqml', 'qtpdf',
            'imageformats/libqpdf', 'imageformats/qpdf')
def _keep(entry):
    name = entry[0].replace('\\', '/').lower()
    return not any(k in name for k in _QT_DROP)
a.binaries = [b for b in a.binaries if _keep(b)]
a.datas = [d for d in a.datas if _keep(d)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,          # UPX kann Qt-Bibliotheken beschädigen und löst Virenscanner aus
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,   # = Architektur des Build-Rechners (arm64 oder x86_64)
    codesign_identity=None,
    entitlements_file=None,
    icon=ICON,
    version=None,       # Windows-Versionsressource: optional, siehe PLAN.md
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=APP_NAME,
)

if sys.platform == 'darwin':
    app = BUNDLE(
        coll,
        name=f'{APP_NAME}.app',
        icon=ICON,
        bundle_identifier=BUNDLE_ID,
        version=VERSION,
        info_plist={
            'CFBundleShortVersionString': VERSION,
            'CFBundleVersion': VERSION,
            'NSHighResolutionCapable': True,
            'LSMinimumSystemVersion': '14.0',
        },
    )
