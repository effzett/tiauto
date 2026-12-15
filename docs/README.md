# Dokumentation

| Datei | Inhalt |
| --- | --- |
| `handbuch.tex` | Benutzerhandbuch (deutsch): Installation, Bedienung, Rechenwege für die Praxis, Beispiele, Meldungen |
| `handbuch.pdf` | daraus gebautes PDF |

Die Theorie mit Herleitungen und Validierung steht im Theoriedokument `toleranzintervalle.tex` im Hauptverzeichnis.

## Handbuch bauen

```bash
cd docs
pdflatex handbuch.tex
pdflatex handbuch.tex   # zweiter Lauf für das Inhaltsverzeichnis
```

Benötigt eine LaTeX-Distribution (z. B. MacTeX oder TeX Live) mit den Paketen babel (ngerman), lmodern, booktabs, longtable, titlesec, fancyhdr, newunicodechar und hyperref.
