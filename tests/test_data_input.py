"""Tests für das Einlesen von Messwerten (Dezimalkomma, Trennzeichen, Kopfzeile)."""

import numpy as np
import pytest

from src.data_input import parse_values, strip_header


@pytest.mark.parametrize('text, expected', [
    ('50,3\n48,3\n49,6', [50.3, 48.3, 49.6]),               # deutsches Dezimalkomma
    ('Messwert\n50,3\n48,3', [50.3, 48.3]),                  # Kopfzeile
    ('Länge (mm.)\n50,3\n48,3', [50.3, 48.3]),               # Kopfzeile mit Punkt
    ('50.3\n48.3', [50.3, 48.3]),
    ('50.3, 48.3, 49.6', [50.3, 48.3, 49.6]),                # englische Liste
    ('50,3;48,3\n49,6;50,4', [50.3, 48.3, 49.6, 50.4]),      # CSV aus deutschem Excel
    ('50,3\t48,3', [50.3, 48.3]),                            # Tab (Excel-Kopie)
    ('1;2;3', [1.0, 2.0, 3.0]),
    ('4 5 6', [4.0, 5.0, 6.0]),
    ('# Kommentar\n\n1,5\n2,5', [1.5, 2.5]),
    ('-1,5e3\n2', [-1500.0, 2.0]),
    ('50.3;48.3', [50.3, 48.3]),                             # Semikolon + Punkt
    ('50.3\t48.3\n1.5\t2', [50.3, 48.3, 1.5, 2.0]),          # englisches Excel
    ('Probe 1;Probe 2\n1,5;2,5', [1.5, 2.5]),                # Kopfzeile mit Ziffern
    ('10,20\n30,40', [10.2, 30.4]),                          # Regel 4: Dezimalkomma
])
def test_parse_values(text, expected):
    values, info = parse_values(text)
    np.testing.assert_allclose(values, expected)
    assert info


def test_decimal_comma_regression_v130():
    """Bis v1.3.0 wurde '50,3' zu den zwei Werten 50 und 3."""
    values, _ = parse_values('50,3')
    assert values.tolist() == [50.3]


@pytest.mark.parametrize('text', [
    '4,2,4,5',            # mehrdeutig
    '50,3\nabc',          # Text in Datenzeile
    '1.5;2.5\n1,5;x',
    '',
    '50.3x\n1.2',         # Tippfehler in erster Zeile ist keine Kopfzeile
    '50.3\n48,3',         # gemischte Dezimaltrenner
    '1;inf',
    '1,5.2;3',
    '1.234,5\n2.000,1',  # Tausenderpunkt (deutsches Excel)
    '1,234.5\n2.0',      # Tausenderkomma (englisch)
])
def test_parse_values_rejects(text):
    with pytest.raises(ValueError):
        parse_values(text)


def test_strip_header():
    assert strip_header('Messwert\n50,3\n48,3') == '50,3\n48,3'
    assert strip_header('50,3\n48,3') == '50,3\n48,3'
    assert strip_header('Wert;Bemerkung\n1,5;2') == '1,5;2'


def test_version_consistent():
    import tomllib
    from pathlib import Path
    from src import __version__
    pyproject = tomllib.loads((Path(__file__).parent.parent / 'pyproject.toml')
                              .read_text(encoding='utf-8'))
    assert __version__ == pyproject['project']['version'] == '1.4.1'
