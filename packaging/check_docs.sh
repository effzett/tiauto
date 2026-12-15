#!/usr/bin/env bash
# Prüft, dass die ausgelieferten Dokumentations-PDFs zur LaTeX-Quelle und zur
# Programmversion passen. Bricht mit Fehler ab, wenn
#   1. die .tex in Git später geändert wurde als die zugehörige .pdf, oder
#   2. die erste(n) Seite(n) der PDF nicht "Version <__version__>" nennen.
# Aufruf (im Repo-Ordner):  bash packaging/check_docs.sh
set -euo pipefail

V="$(sed -nE 's/^__version__ = "([^"]+)".*/\1/p' src/__init__.py)"
[[ -n "$V" ]] || { echo "Version in src/__init__.py nicht gefunden" >&2; exit 1; }
echo "Programmversion: $V"
FAIL=0

check() {
  local tex="$1" pdf="$2"
  local t_tex t_pdf
  t_tex="$(git log -1 --format=%ct -- "$tex")"
  t_pdf="$(git log -1 --format=%ct -- "$pdf")"
  if [[ -z "$t_pdf" ]]; then
    echo "FEHLER: $pdf ist nicht in Git."; FAIL=1; return
  fi
  if (( t_tex > t_pdf )); then
    echo "FEHLER: $tex wurde nach $pdf geändert. PDF neu bauen und committen."
    FAIL=1
  else
    echo "OK: $pdf ist nicht älter als $tex"
  fi
  # Lokale, noch nicht committete Änderungen an der .tex
  if ! git diff --quiet HEAD -- "$tex" 2>/dev/null; then
    echo "WARNUNG: $tex hat nicht committete Änderungen."
  fi
  if command -v pdftotext >/dev/null; then
    if pdftotext -l 2 "$pdf" - | grep -q "Version $V"; then
      echo "OK: $pdf nennt Version $V"
    else
      echo "FEHLER: $pdf nennt auf den ersten Seiten nicht \"Version $V\"."
      FAIL=1
    fi
  else
    echo "Hinweis: pdftotext fehlt, Versionsprüfung von $pdf übersprungen."
  fi
}

check toleranzintervalle.tex toleranzintervalle.pdf
check docs/handbuch.tex docs/handbuch.pdf

exit $FAIL
