#!/usr/bin/env python3
"""
Toleranzintervall-Rechner – Hauptprogramm.

Aufruf:
    Toleranzintervall-Rechner             startet die GUI
    Toleranzintervall-Rechner --version   gibt die Version aus (Exit-Code 0)
    Toleranzintervall-Rechner --selftest  prüft das fertige Paket ohne Fenster
                                          (Exit-Code 0 = OK, 1 = Fehler)
"""

import sys


def _selftest() -> int:
    """Rauchtest für das gebündelte Programm (wird in der CI aufgerufen).

    Prüft, dass alle Abhängigkeiten im Paket stecken (numpy, scipy, Qt,
    reportlab), dass ein bekannter Referenzwert stimmt und dass die
    Dokumentation mitgeliefert wurde. Ergebnis landet zusätzlich in
    einer Datei, weil Windows-GUI-Programme keine Konsole haben.
    """
    import os
    import traceback
    from pathlib import Path

    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    lines = []
    ok = True
    try:
        from src import __version__
        lines.append(f'version={__version__}')

        from src.tolerance_intervals import k_factor
        # Referenz: n=5, p=0.90, 1-alpha=0.95, einseitig (exakt, nichtzentrale t)
        k = k_factor(5, 0.90, 0.95, side='upper')
        lines.append(f'k_factor(5,0.90,0.95,upper)={k:.4f}')
        if abs(k - 3.4066) > 5e-4:
            ok = False
            lines.append('FEHLER: k-Faktor weicht vom Referenzwert 3.4066 ab')

        import reportlab  # noqa: F401  (PDF-Export)
        lines.append('reportlab=ok')

        from PySide6.QtWidgets import QApplication
        from src.ti_gui import ToleranceIntervalApp
        app = QApplication.instance() or QApplication(sys.argv[:1])
        win = ToleranceIntervalApp()
        lines.append(f'gui=ok ({win.windowTitle()})')
        win.close()
        app.quit()

        base = Path(getattr(sys, '_MEIPASS', Path(__file__).parent))
        if (base / 'toleranzintervalle.pdf').exists():
            lines.append('doku=ok')
        else:
            ok = False
            lines.append('FEHLER: toleranzintervalle.pdf fehlt im Paket')
    except Exception:
        ok = False
        lines.append(traceback.format_exc())

    lines.append('SELFTEST OK' if ok else 'SELFTEST FEHLGESCHLAGEN')
    text = '\n'.join(lines)
    out = os.environ.get('TIAUTO_SELFTEST_OUT')
    if out:
        Path(out).write_text(text, encoding='utf-8')
    if sys.stdout is not None:
        print(text)
    return 0 if ok else 1


if __name__ == '__main__':
    if '--version' in sys.argv:
        from src import __version__
        if sys.stdout is not None:
            print(__version__)
        sys.exit(0)
    if '--selftest' in sys.argv:
        sys.exit(_selftest())

    from src.ti_gui import main
    main()
