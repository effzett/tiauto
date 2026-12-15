"""
Einlesen von Messwerten aus Text (Eingabefeld, Zwischenablage, CSV).

Regeln (ab v1.4.0):
1. Leere Zeilen und Zeilen mit '#' am Anfang werden ignoriert.
2. Enthält der Text Semikolon oder Tabulator, sind diese (und Leerzeichen) die
   Trennzeichen; Komma und Punkt sind dann beide als Dezimaltrenner erlaubt
   ("50,3;48,3" → 50.3, 48.3, so liefert deutsches Excel CSV-Dateien;
   "50.3\t48.3" aus englischem Excel ebenso).
3. Sonst, wenn irgendwo ein Punkt vorkommt: Punkt ist Dezimaltrenner,
   Komma und Leerzeichen trennen Werte ("50.3, 48.3"). Eine Zeile der Form
   "48,3" (Zahl,Zahl ohne Leerzeichen, ohne Punkt) gilt dann als gemischte
   Schreibweise und wird abgelehnt.
4. Sonst (kein Punkt, kein Semikolon, kein Tab): Hat jede Zeile höchstens ein
   Komma, ist es ein Dezimalkomma ("50,3" je Zeile → 50.3). Hat eine Zeile mehrere
   Kommas, ist die Eingabe mehrdeutig ("4,2,4,5") und wird abgelehnt.
5. Eine erste Zeile, deren erstes Feld mit einem Buchstaben beginnt, gilt als
   Kopfzeile und wird übersprungen;
   sie wird bei der Wahl der Regel nicht berücksichtigt. Jedes andere
   nicht lesbare Feld (auch in der ersten Zeile) ist ein Fehler.
   Tausendertrennzeichen werden nicht unterstützt.
"""

import re
import numpy as np


def _to_float(token: str, decimal_comma) -> float:
    """decimal_comma: True (nur Komma), False (nur Punkt), 'both' (eins von beiden)."""
    t = token.strip()
    if decimal_comma == 'both':
        if ',' in t and '.' in t:
            raise ValueError(t)
        t = t.replace(',', '.')
    elif decimal_comma:
        if '.' in t:
            raise ValueError(t)
        t = t.replace(',', '.')
    try:
        v = float(t)
    except ValueError:
        raise ValueError(t) from None
    if not np.isfinite(v):
        raise ValueError(t)
    return v


_HAS_LETTER = re.compile(r'[^\W\d_]')


def _is_header(line: str) -> bool:
    """Kopfzeile: das erste Feld beginnt mit einem Buchstaben (z. B. 'Messwert',
    'Probe 1;Probe 2'). Ein Tippfehler wie '50.3x' wird so nicht still verworfen."""
    tokens = [t for t in re.split(r'[;\t, ]+', line) if t]
    return bool(tokens) and bool(_HAS_LETTER.match(tokens[0]))


def _rule(text: str, lines: list):
    # Eine Kopfzeile mit Buchstaben (z. B. "Länge (mm.)") bestimmt die Regel nicht
    if lines and _is_header(lines[0]):
        lines = lines[1:]
        text = '\n'.join(lines)
    if ';' in text or '\t' in text:
        return 'both', r'[;\t ]+', "Trennzeichen Semikolon/Tab, Komma oder Punkt = Dezimaltrenner"
    if '.' in text:
        for l in lines:
            if re.search(r'\d[.,]\d*[.,]\d', l) and re.search(r'\d\.\d*,\d|\d,\d*\.\d', l):
                raise ValueError(
                    f"'{l}' enthält Punkt und Komma in einer Zahl. "
                    "Tausendertrennzeichen werden nicht unterstützt; bitte ohne "
                    "Tausenderpunkt eingeben (z. B. 1234,5).")
            if re.fullmatch(r'[-+]?\d+,\d+', l):
                raise ValueError(
                    f"Gemischte Schreibweise: '{l}' mit Dezimalkomma, andere Werte mit "
                    "Dezimalpunkt. Bitte einheitlich schreiben oder Werte mit "
                    "Semikolon trennen.")
        return False, r'[,\s]+', "Dezimalpunkt, Komma/Leerzeichen trennen Werte"
    if any(l.count(',') > 1 for l in lines):
        raise ValueError(
            "Mehrdeutige Eingabe: mehrere Kommas in einer Zeile ohne Semikolon. "
            "Bitte Werte mit Semikolon oder Zeilenumbruch trennen "
            "(z. B. '4,2; 4,5') oder Dezimalpunkt verwenden.")
    return True, r'\s+', "Komma = Dezimalkomma"


def _clean_lines(text: str) -> list:
    lines = [l.strip() for l in text.splitlines()]
    return [l for l in lines if l and not l.startswith('#')]


def _parse_line(line: str, decimal_comma: bool, sep: str) -> list:
    return [_to_float(t, decimal_comma) for t in re.split(sep, line) if t.strip()]


def parse_values(text: str):
    """
    Liest Zahlen aus text. Rückgabe: (np.ndarray, info); info beschreibt die
    angewandte Regel (z. B. für die Statuszeile). Wirft ValueError mit
    verständlicher Meldung.
    """
    lines = _clean_lines(text)
    if not lines:
        raise ValueError("Keine Daten eingegeben.")
    # Kopfzeile (nicht numerisch) bestimmt nicht die Regel
    decimal_comma, sep, info = _rule(text, lines)
    values = []
    multi = False
    for i, line in enumerate(lines):
        try:
            row = _parse_line(line, decimal_comma, sep)
            multi = multi or len(row) > 1
            values.extend(row)
        except ValueError as e:
            if i == 0 and _is_header(line):
                info += "; Kopfzeile übersprungen"
                continue
            raise ValueError(f"Kann '{e}' in Zeile '{line}' nicht als Zahl lesen.") from None
    if multi:
        info += "; mehrere Werte je Zeile: alle Werte als eine Stichprobe gelesen"
    return np.array(values, dtype=float), info


def strip_header(text: str) -> str:
    """Entfernt eine nicht-numerische erste Zeile (z. B. CSV-Kopfzeile)."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines:
        return ''
    if not _is_header(lines[0]):
        return '\n'.join(lines)
    try:
        decimal_comma, sep, _ = _rule(text, _clean_lines(text))
        _parse_line(lines[0], decimal_comma, sep)
        return '\n'.join(lines)
    except ValueError:
        return '\n'.join(lines[1:])
