# Dokumentation

| Datei | Inhalt |
| --- | --- |
| `handbuch.tex` | Benutzerhandbuch (deutsch): Installation, Bedienung, Rechenwege für die Praxis, Beispiele, Meldungen |
| `handbuch.pdf` | daraus gebautes PDF |
| `bilder/` | Grafiken für Abschnitt „Toleranzintervalle anschaulich“ (PDF) und das Skript `grafiken.py`, das sie erzeugt |

Die Theorie mit Herleitungen und Validierung steht im Theoriedokument `toleranzintervalle.tex` im Hauptverzeichnis.

## Handbuch bauen

```bash
cd docs
pdflatex handbuch.tex
pdflatex handbuch.tex   # zweiter Lauf für das Inhaltsverzeichnis
```

Benötigt eine LaTeX-Distribution (z. B. MacTeX oder TeX Live) mit den Paketen babel (ngerman), lmodern, booktabs, longtable, titlesec, fancyhdr, newunicodechar, graphicx und hyperref.

## Grafiken neu erzeugen

Nur nötig, wenn sich Beispielwerte oder Aussehen ändern sollen. Braucht zusätzlich matplotlib.
Aus dem Hauptverzeichnis des Repos:

```bash
python docs/bilder/grafiken.py . docs/bilder
```

Das Skript nimmt die k-Faktoren aus `src/tolerance_intervals.py` und legt jede Grafik als PNG, SVG und PDF ab. Ins Handbuch eingebunden werden die PDFs.
