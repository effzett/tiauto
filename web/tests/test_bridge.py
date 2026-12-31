"""Die Webversion darf nichts anderes liefern als der Rechenkern selbst.

Läuft unter CPython (python -m pytest web/tests) und unter Pyodide (python3 web/build.py --test).
"""
import contextlib
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

WEB = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WEB), str(WEB.parent)]

import bridge                                                    # noqa: E402
from src.tolerance_intervals import auto_tolerance_interval      # noqa: E402

BEISPIELE = {b['key']: b['text'] for b in json.loads(
    re.search(r'\[.*\]', (WEB / 'app/beispiele.js').read_text(encoding='utf-8'), re.S).group())}
ERWARTET = {'meeker100': 'lognormal', 'meeker5': 'normal', 'normal': 'normal',
            'weibull': 'weibull', 'bimodal': 'distribution_free', 'klein': 'fallback'}


def kern(text, **k):
    puffer = io.StringIO()
    with contextlib.redirect_stdout(puffer):
        r = auto_tolerance_interval(bridge.parse_values(text)[0], **k)
    return r, puffer.getvalue()


@pytest.mark.parametrize('side', bridge.SEITEN)
@pytest.mark.parametrize('name', ERWARTET)
def test_grenzen_und_protokoll_wie_kern(name, side):
    b = bridge.berechne(BEISPIELE[name], p=0.9, conf=0.95, side=side)
    r, log = kern(BEISPIELE[name], p=0.9, confidence=0.95, side=side)
    assert (b['L'], b['U'], b['method'], b['conf']) == (r.lower, r.upper, r.method, r.confidence)
    assert b['log'] == log.strip('\n')
    json.dumps(b, allow_nan=False)
    if side == 'two-sided':
        assert b['key'] == ERWARTET[name]
        assert [s['key'] for s in b['weg'] if s['status'] == 'gewaehlt'] == [ERWARTET[name]]


@pytest.mark.parametrize('method', ['normal', 'lognormal', 'weibull', 'distribution_free'])
def test_vorgegebene_methode(method):
    b = bridge.berechne(BEISPIELE['meeker100'], method=method)
    r, _ = kern(BEISPIELE['meeker100'], p=0.9, confidence=0.95, method=method)
    assert (b['L'], b['U'], b['key'], b['weg']) == (r.lower, r.upper, method, None)


def test_kurven_nutzen_schaetzwerte_des_kerns():
    b = bridge.berechne(BEISPIELE['weibull'])
    d, f = b['details'], dict(b['fits']['weibull']['parameter'])
    assert f"{f['Form c']:.4f}" == d['shape_c'] and f"{f['Skala λ']:.6g}" == d['scale_lambda']
    b = bridge.berechne(BEISPIELE['meeker100'])
    d, f = b['details'], dict(b['fits']['lognormal']['parameter'])
    assert f"{f['μ(log)']:.6g}" == d['mu_log'] and f"{f['s(log)']:.6g}" == d['s_log']


def test_dichten_und_histogramm_haben_flaeche_eins():
    b = bridge.berechne(BEISPIELE['meeker100'])
    for a in b['achsen'].values():
        h = a['hist']
        assert np.sum(np.array(h['dichte']) * np.diff(h['kanten'])) == pytest.approx(1)
        assert sum(h['anzahl']) == 100
        t, k = np.array(a['t']), np.array(a['kurven']['lognormal'], float)
        flaeche = np.sum((k[1:] + k[:-1]) / 2 * np.diff(t))
        assert flaeche == pytest.approx(a['cdf'][-1] - a['cdf'][0], abs=2e-3)
    assert sum(b['anteile'].values()) == pytest.approx(1)


@pytest.mark.parametrize('text', ['5\n5\n5', '1\n2', '-3\n0\n4\n9', '0,001\n5\n4000\n90000',
                                  '5\n5\n5\n5\n5\n5,0001', '\n'.join(map(str, range(1, 3001)))])
def test_randfaelle_liefern_gueltiges_json(text):
    antwort = json.loads(bridge.berechne_json(text, '{}'))
    kern_antwort = None
    try:
        kern_antwort = kern(text, p=0.9, confidence=0.95)[0]
    except Exception:
        assert 'fehler' in antwort
    if kern_antwort is not None:
        assert (antwort['ok']['L'], antwort['ok']['U']) == (kern_antwort.lower, kern_antwort.upper)


@pytest.mark.parametrize('text,param', [('', {}), ('7', {}), ('4,2,4,5', {}), ('1 2 x', {}),
                                        ('1\n2\n3', {'p': 1.0}), ('1\n2\n3', {'conf': None}),
                                        ('1\n2\n3', {'method': 'distribution_free'})])
def test_fehler_werden_gemeldet(text, param):
    assert json.loads(bridge.berechne_json(text, json.dumps(param)))['fehler']


def test_meldungen_kommen_zeilenweise():
    zeilen = []
    bridge.berechne(BEISPIELE['meeker5'], melde=zeilen.append)
    assert zeilen[0].startswith('Shapiro-Wilk auf Rohdaten')
