"""
Brücke zwischen dem unveränderten Rechenkern (src/tolerance_intervals.py,
src/data_input.py) und der Weboberfläche.

Grundsatz: Grenzen, Methode und Entscheidungsweg kommen ausschließlich aus
auto_tolerance_interval(). Hier wird nur aufbereitet, was die Grafik zusätzlich
braucht: Kurvenpunkte, Histogramm, Q-Q-Punkte, Kennwerte. Die Schätzwerte der
Kurven sind dieselben, die der Kern verwendet (Mittelwert/s, log-Skala,
Weibull-ML über _sev_mle).

Läuft im Browser (Pyodide) und normal unter CPython (Tests).
"""

import contextlib
import json
import math
import re

import numpy as np
from scipy import stats

from src import __version__ as KERN_VERSION
from src.data_input import parse_values
from src.tolerance_intervals import (
    _sev_mle, auto_tolerance_interval, min_n_distribution_free,
)

METHODEN = ('auto', 'distribution_free', 'normal', 'lognormal', 'weibull')
SEITEN = ('two-sided', 'lower', 'upper')
# Grenzen und Vorgaben wie in der Desktop-Oberfläche (src/ti_gui.py)
BEREICHE = {
    'p': (0.01, 0.999, 'Abdeckung'),
    'conf': (0.50, 0.999, 'Konfidenz'),
    'alpha': (0.001, 0.20, 'Shapiro α'),
}
NAMEN = ('normal', 'lognormal', 'weibull')
N_GITTER = 480


def _de(v, spec='g'):
    return format(v, spec).replace('.', ',')


class _Zeilen:
    """Nimmt print-Ausgaben des Kerns entgegen und meldet jede volle Zeile."""

    def __init__(self, melde=None):
        self.text = ''
        self._rest = ''
        self._melde = melde

    def write(self, s):
        self.text += s
        self._rest += s
        while '\n' in self._rest:
            zeile, self._rest = self._rest.split('\n', 1)
            if self._melde and zeile.startswith('  → '):
                self._melde(zeile[4:])
        return len(s)

    def flush(self):
        pass


def _methode_schluessel(method: str) -> str:
    if 'FALLBACK' in method:
        return 'fallback'
    for anfang, key in (('Normal', 'normal'), ('Lognormal', 'lognormal'),
                        ('Weibull', 'weibull'), ('Verteilungsfrei', 'distribution_free')):
        if method.startswith(anfang):
            return key
    raise ValueError(f"Unbekannte Methode im Ergebnis: {method}")


# ── Entscheidungsweg ──────────────────────────────────────────

def _entscheidungsweg(log: str, gewaehlt: str, n: int, positiv: bool, min_n: int):
    """Liest den Weg aus dem Protokoll des Kerns (nichts wird neu gerechnet)."""
    def suche(muster):
        m = re.search(muster, log)
        return m.groups() if m else None

    def p_text(s):
        return '< 0,0001' if float(s) == 0 else '= ' + s.replace('.', ',')

    folge = ['normal', 'lognormal', 'weibull', 'distribution_free', 'fallback']
    pos = folge.index(gewaehlt)
    weg = []
    for i, key in enumerate(folge):
        s = {'key': key, 'status': 'offen', 'text': 'nicht nötig', 'p': None}
        if i <= pos:
            s['status'] = 'gewaehlt' if i == pos else 'abgelehnt'
            fund = None
            if key == 'normal':
                fund = suche(r'Shapiro-Wilk auf Rohdaten: W=(\S+), p=(\S+)')
                grund = 'kein Test möglich, n < 3'
            elif key == 'lognormal':
                fund = suche(r'Shapiro-Wilk auf log\(Daten\): W=(\S+), p=(\S+)')
                grund = 'kein Test möglich, n < 3' if positiv else 'entfällt, Werte ≤ 0'
            elif key == 'weibull':
                fund = suche(r'KS=([\d.]+), MC-p=([\d.]+)')
                grund = ('entfällt, Werte ≤ 0' if not positiv else
                         'kein Test möglich, n < 5' if n < 5 else 'Anpassung fehlgeschlagen')
            if key in NAMEN:
                if fund:
                    s['p'] = float(fund[1])
                    s['text'] = f"p {p_text(fund[1])}"
                else:
                    s['status'], s['text'] = 'entfaellt', grund
            elif key == 'distribution_free':
                s['text'] = f'braucht n ≥ {min_n}, vorhanden {n}'
            else:
                s['text'] = 'Normal-Intervall als Notbehelf'
        weg.append(s)
    return weg


# ── Kurven ────────────────────────────────────────────────────

def _anpassungen(x: np.ndarray) -> dict:
    """Angepasste Verteilungen mit den Schätzwerten, die auch der Kern benutzt."""
    fits = {}
    s = np.std(x, ddof=1)
    if not s > 0:
        return fits
    m = np.mean(x)
    fits['normal'] = {'dist': stats.norm(m, s), 'mitte': m, 'mitte_name': 'x̄',
                      'parameter': [['x̄', m], ['s', s]]}
    if np.all(x > 0):
        y = np.log(x)
        ml, sl = np.mean(y), np.std(y, ddof=1)
        if sl > 0:
            fits['lognormal'] = {
                'dist': stats.lognorm(sl, scale=np.exp(ml)), 'mitte': np.exp(ml),
                'mitte_name': 'Median', 'parameter': [['μ(log)', ml], ['s(log)', sl]]}
            if len(x) >= 3:
                mu, sg = _sev_mle(y)
                c, lam = 1 / float(sg[0]), float(np.exp(mu[0]))
                d = stats.weibull_min(c, scale=lam)
                fits['weibull'] = {'dist': d, 'mitte': d.median(), 'mitte_name': 'Median',
                                   'parameter': [['Form c', c], ['Skala λ', lam]]}
    return fits


def _achse(x, L, U, fits, haupt, log: bool) -> dict:
    """Wertebereich, Kurvenpunkte und Histogramm für eine lineare oder log. Achse."""
    f = np.log10 if log else (lambda v: np.asarray(v, dtype=float))
    marken = [f(x.min()), f(x.max())]
    marken += [f(g) for g in (L, U) if g is not None and (not log or g > 0)]
    lo, hi = float(min(marken)), float(max(marken))
    spann = hi - lo
    if not spann > 0:
        spann = 1.0 if log else max(abs(lo) * 0.1, 1e-9)
        lo, hi = lo - spann / 2, hi + spann / 2
    # Ausläufer der gewählten Kurve zeigen, höchstens 30 % Zugabe je Seite
    if haupt in fits:
        q = f(np.maximum(fits[haupt]['dist'].ppf([0.002, 0.998]), 1e-300 if log else -np.inf))
        lo = max(min(lo, float(q[0])), lo - 0.30 * spann)
        hi = min(max(hi, float(q[1])), hi + 0.30 * spann)
    rand = 0.10 * (hi - lo)
    # Rand nur so weit, dass L und U nicht an der Kante kleben
    lo2 = min([lo] + [m - rand for m in marken])
    hi2 = max([hi] + [m + rand for m in marken])
    if not log and np.all(x >= 0) and (L is None or L >= 0) and haupt != 'normal' and lo2 < 0:
        lo2 = 0.0

    t = np.linspace(lo2, hi2, N_GITTER)
    g = 10.0 ** t if log else t
    kurven = {}
    for name, fit in fits.items():
        with np.errstate(all='ignore'):
            pdf = fit['dist'].pdf(g)
            if log:                              # Dichte bezogen auf log10(x)
                pdf = pdf * g * math.log(10)
        kurven[name] = pdf

    hist = None
    tx = f(x)
    if len(x) >= 10 and np.ptp(tx) > 0:
        kanten = np.histogram_bin_edges(tx, 'auto')
        klassen = int(np.clip(len(kanten) - 1, 5, 40))
        anzahl, kanten = np.histogram(tx, bins=klassen)
        dichte = anzahl / (len(x) * np.diff(kanten))
        hist = {'kanten': kanten, 'anzahl': anzahl, 'dichte': dichte}

    def spitze(name):
        k = kurven.get(name)
        k = k[np.isfinite(k)] if k is not None else np.array([])
        return float(k.max()) if len(k) else 0.0

    # Deckel, damit eine Polstelle (Weibull mit c < 1) nicht alles plattdrückt
    if hist is not None:
        hmax = float(hist['dichte'].max())
        ymax = max(hmax, min(spitze(haupt), 1.8 * hmax))
    elif haupt in kurven:
        k = kurven[haupt][np.isfinite(kurven[haupt])]
        ymax = min(spitze(haupt), 6 * float(np.mean(k)))
    else:
        ymax = max([spitze(k) for k in kurven] or [0]) or 1.0
    return {'von': lo2, 'bis': hi2, 't': t, 'kurven': kurven, 'hist': hist,
            'ymax': ymax or 1.0,
            'cdf': fits[haupt]['dist'].cdf(g) if haupt in fits else None}


def _qq(x_sort, fits) -> dict:
    """Gemessener Wert gegen den Wert, den das Modell an diesem Rang erwartet."""
    n = len(x_sort)
    u = (np.arange(1, n + 1) - 0.5) / n
    idx = np.arange(n)
    if n > 600:                                   # Darstellung ausdünnen, Enden behalten
        idx = np.unique(np.r_[0:50, np.linspace(0, n - 1, 500).astype(int), n - 50:n])
    return {name: {'soll': fit['dist'].ppf(u[idx]), 'ist': x_sort[idx]}
            for name, fit in fits.items()}


def _kennwerte(x) -> list:
    """Dieselben Kenngrößen wie der Reiter „Deskriptive Statistik“ am Desktop."""
    q1, med, q3 = np.percentile(x, [25, 50, 75])
    m, s = np.mean(x), np.std(x, ddof=1)
    g = lambda v: _de(v, '.6g')
    return [['Anzahl n', str(len(x))], ['Minimum', g(np.min(x))], ['Maximum', g(np.max(x))],
            ['Spannweite', g(np.ptp(x))], ['Mittelwert', g(m)], ['Median', g(med)],
            ['Std.abw. (n−1)', g(s)],
            ['Variationskoeff.', _de(s / m * 100, '.2f') + ' %' if m != 0 else 'n/a'],
            ['Q1 (25 %)', g(q1)], ['Q3 (75 %)', g(q3)], ['IQR', g(q3 - q1)]]


def _rein(o):
    """numpy → JSON-taugliche Python-Typen; NaN/∞ → None."""
    if isinstance(o, dict):
        return {k: _rein(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)):
        return [_rein(v) for v in o]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return float(o) if math.isfinite(o) else None
    return o


# ── Aufrufe aus der Oberfläche ────────────────────────────────

def berechne(text, p=0.90, conf=0.95, side='two-sided', method='auto',
             alpha=0.05, melde=None) -> dict:
    for name, wert in (('p', p), ('conf', conf), ('alpha', alpha)):
        lo, hi, titel = BEREICHE[name]
        if wert is None or not lo <= wert <= hi:
            raise ValueError(f"{titel} muss zwischen {_de(lo)} und {_de(hi)} liegen.")
    if side not in SEITEN or method not in METHODEN:
        raise ValueError("Unbekannte Seite oder Methode.")
    x, einlesen = parse_values(text)
    if len(x) < 2:
        raise ValueError(f"Mindestens 2 Messwerte nötig, habe {len(x)}.")

    puffer = _Zeilen(melde)
    with contextlib.redirect_stdout(puffer):
        r = auto_tolerance_interval(x, p=p, confidence=conf, side=side,
                                    method=method, alpha_shapiro=alpha, verbose=True)

    key = _methode_schluessel(r.method)
    haupt = {'fallback': 'normal', 'distribution_free': None}.get(key, key)
    L = None if r.lower is None else float(r.lower)
    U = None if r.upper is None else float(r.upper)
    xs = np.sort(x)
    positiv = bool(np.all(x > 0))
    fits = _anpassungen(x)
    if haupt not in fits:
        haupt = None                              # z. B. alle Werte gleich
    min_n = min_n_distribution_free(p, conf, side)

    lin = _achse(x, L, U, fits, haupt, log=False)
    log = _achse(x, L, U, fits, haupt, log=True) if positiv else None
    unter = int(np.sum(x < L)) if L is not None else 0
    ueber = int(np.sum(x > U)) if U is not None else 0
    anteile = None
    if haupt:
        d = fits[haupt]['dist']
        a = float(d.cdf(L)) if L is not None else 0.0
        b = float(d.sf(U)) if U is not None else 0.0
        anteile = {'unter': a, 'innen': 1 - a - b, 'ueber': b}

    return _rein({
        'L': L, 'U': U, 'p': p, 'conf_soll': conf, 'conf': r.confidence, 'side': side,
        'alpha': alpha, 'method_wahl': method, 'method': r.method, 'key': key,
        'haupt': haupt, 'n': r.n, 'min_n': min_n, 'details': r.details,
        'log': puffer.text.strip('\n'), 'einlesen': einlesen,
        'weg': _entscheidungsweg(puffer.text, key, len(x), positiv, min_n)
               if method == 'auto' else None,
        'werte': xs, 'unter': unter, 'ueber': ueber, 'anteile': anteile,
        'fits': {k: {'mitte': f['mitte'], 'mitte_name': f['mitte_name'],
                     'parameter': f['parameter']} for k, f in fits.items()},
        'achsen': {'lin': lin, 'log': log},
        'log_empfohlen': bool(positiv and haupt in ('lognormal', 'weibull')
                              and U is not None and U > 3 * xs[-1]),
        'qq': _qq(xs, fits), 'kennwerte': _kennwerte(x), 'kern': KERN_VERSION,
    })


def berechne_json(text, parameter, melde=None) -> str:
    q = json.loads(parameter)
    try:
        return json.dumps({'ok': berechne(text, melde=melde, **q)}, ensure_ascii=False)
    except Exception as e:                        # wie am Desktop: Meldung statt Absturz
        return json.dumps({'fehler': str(e) or type(e).__name__}, ensure_ascii=False)


def min_n_json(p, conf, side) -> str:
    return json.dumps(min_n_distribution_free(p, conf, side))


def tabelle_json() -> str:
    """Mindest-n wie print_min_n_table() im Kern."""
    return json.dumps([[p, c, min_n_distribution_free(p, c, 'lower'),
                        min_n_distribution_free(p, c, 'two-sided')]
                       for p in (0.90, 0.95, 0.99) for c in (0.90, 0.95, 0.99)])
