"""
Referenz- und Abdeckungstests (ab v1.4.0).

Referenzwerte: tests/data/reference_values.json (Quellenangabe dort).
Abdeckungstests: Monte-Carlo mit festem Seed; geprüft wird die echte Konfidenz
= Anteil der Stichproben, deren Intervall mindestens den Anteil p abdeckt.
"""

import json
import math
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

from src.tolerance_intervals import (
    k_factor, k_factor_howe, confidence_two_sided_normal,
    distribution_free_ti, min_n_distribution_free,
    weibull_ti, weibull_factors, _sev_mle,
)

REF = json.loads((Path(__file__).parent / 'data' / 'reference_values.json')
                 .read_text(encoding='utf-8'))['werte']

MEEKER_5_9 = [
    1.49, 1.66, 2.05, 2.24, 2.29, 2.69, 2.77, 2.77, 3.10, 3.23,
    3.28, 3.29, 3.31, 3.36, 3.84, 4.04, 4.09, 4.13, 4.14, 4.16,
    4.57, 4.63, 4.83, 5.06, 5.17, 5.19, 5.89, 5.97, 6.28, 6.38,
    6.51, 6.53, 6.54, 6.55, 6.83, 7.08, 7.28, 7.53, 7.54, 7.68,
    7.81, 7.87, 7.94, 8.43, 8.70, 8.97, 8.98, 9.13, 9.14, 9.22,
    9.24, 9.30, 9.44, 9.69, 9.86, 9.99, 11.28, 11.37, 12.03, 12.32,
    12.93, 13.03, 13.09, 13.43, 13.58, 13.70, 14.17, 14.36, 14.96, 15.89,
    16.57, 16.60, 16.85, 17.18, 17.46, 17.74, 18.40, 18.78, 19.84, 20.45,
    20.89, 22.28, 22.48, 23.66, 24.33, 24.72, 25.46, 25.67, 25.77, 26.64,
    28.28, 28.28, 29.07, 29.16, 31.14, 31.83, 33.24, 37.32, 53.43, 58.11,
]


def _rounded(x, row):
    d = row['decimals']
    if row.get('rounding') == 'ceil':          # ISO-Tabellen sind aufgerundet
        return math.ceil(x * 10 ** d - 1e-9) / 10 ** d
    return round(x, d)


def _ids(rows):
    return [f"{r['source']}|n={r['n']}|p={r['p']}|g={r['conf']}" for r in rows]


TWO = [r for r in REF if r['side'] == 'two-sided']
ONE = [r for r in REF if r['side'] == 'one-sided']
DF = [r for r in REF if r['side'] == 'one-sided-df']


# ── Normalverteilung: Tabellenwerte ──────────────────────────

@pytest.mark.parametrize('row', TWO, ids=_ids(TWO))
def test_k_two_sided_matches_tables(row):
    k = k_factor(int(row['n']), row['p'], row['conf'], 'two-sided')
    assert abs(_rounded(k, row) - row['k']) <= 10 ** -row['decimals'] + 1e-9


@pytest.mark.parametrize('row', ONE, ids=_ids(ONE))
def test_k_one_sided_matches_tables(row):
    for side in ('upper', 'lower'):
        k = k_factor(int(row['n']), row['p'], row['conf'], side)
        assert abs(round(k, 3) - row['k']) <= 0.001 + 1e-9


def test_meeker_example_n5():
    """Daten aus Meeker et al. (2017), Kap. 4: 50.3, 48.3, 49.6, 50.4, 51.9."""
    assert k_factor(5, 0.90, 0.95, 'upper') == pytest.approx(3.4066, abs=5e-5)
    assert k_factor(5, 0.90, 0.95, 'two-sided') == pytest.approx(4.2906, abs=5e-5)


def test_exact_k_reaches_nominal_confidence():
    for n, p, g in [(2, 0.99, 0.99), (5, 0.9, 0.95), (50, 0.95, 0.9), (2000, 0.99, 0.95)]:
        k = k_factor(n, p, g)
        assert confidence_two_sided_normal(k, n, p) == pytest.approx(g, abs=1e-9)


def test_howe_still_available_but_differs():
    assert k_factor(10, 0.9, 0.95, method='howe') == pytest.approx(
        k_factor_howe(10, 0.9, 0.95))
    assert k_factor(10, 0.9, 0.95, method='howe') < k_factor(10, 0.9, 0.95) - 0.01


def test_normal_two_sided_coverage_simulation():
    rng = np.random.default_rng(1)
    R, n, p, g = 60000, 10, 0.90, 0.95
    x = rng.standard_normal((R, n))
    m, s = x.mean(1), x.std(1, ddof=1)
    k = k_factor(n, p, g)
    cov = np.mean(stats.norm.cdf(m + k * s) - stats.norm.cdf(m - k * s) >= p)
    assert abs(cov - g) < 4 * math.sqrt(g * (1 - g) / R)


# ── Verteilungsfrei ──────────────────────────────────────────

@pytest.mark.parametrize('row', DF, ids=_ids(DF))
def test_distribution_free_one_sided_ranks_match_J11(row):
    n = int(row['n'])
    x = np.arange(1, n + 1, dtype=float)       # x_(i) = i
    lo = distribution_free_ti(x, row['p'], row['conf'], 'lower')
    up = distribution_free_ti(x, row['p'], row['conf'], 'upper')
    if row['l'] is None:
        assert lo.confidence < row['conf'] and up.confidence < row['conf']
    else:
        assert int(lo.lower) == row['l']
        assert int(up.upper) == n - row['l'] + 1


def test_meeker_example_5_9_exact_ranks():
    """Meeker et al. (2017) Ex. 5.9: x_(2), x_(98) = [1.66, 37.32], 0.9763."""
    r = distribution_free_ti(np.array(MEEKER_5_9), 0.90, 0.95)
    assert r.details['ordnungsstatistiken'] == 'x_(2), x_(98)'
    assert (r.lower, r.upper) == (1.66, 37.32)
    assert r.confidence == pytest.approx(0.9763, abs=5e-5)


def test_distribution_free_ranks_do_not_depend_on_data():
    """Ränge dürfen nur von n, p, Konfidenz abhängen (sonst gilt Wilks nicht)."""
    rng = np.random.default_rng(3)
    ranks = {distribution_free_ti(d, 0.9, 0.95).details['ordnungsstatistiken']
             for d in (rng.normal(size=300), rng.exponential(size=300),
                       np.r_[rng.normal(0, 1, 150), rng.normal(20, 1, 150)])}
    assert len(ranks) == 1


def test_distribution_free_two_sided_coverage_simulation():
    """v1.3.0 (Fensteroptimierung) erreichte hier nur ca. 0,89 statt 0,954."""
    n, p, g = 300, 0.90, 0.95
    r = distribution_free_ti(np.arange(n, dtype=float), p, g)
    l, u = (int(v) for v in r.details['ordnungsstatistiken']
            .replace('x_(', '').replace(')', '').split(', '))
    rng = np.random.default_rng(4)
    R = 20000
    u_sorted = np.sort(rng.random((R, n)), axis=1)  # F(X) ~ U(0,1)
    cov = np.mean(u_sorted[:, u - 1] - u_sorted[:, l - 1] >= p)
    assert abs(cov - r.confidence) < 4 * math.sqrt(g * (1 - g) / R)


def test_min_n_consistent_with_two_sided_ti():
    for p, g in [(0.9, 0.9), (0.95, 0.95), (0.99, 0.95)]:
        n = min_n_distribution_free(p, g, 'two-sided')
        x = np.arange(n, dtype=float)
        assert distribution_free_ti(x, p, g).confidence >= g
        assert distribution_free_ti(x[:-1], p, g).confidence < g


# ── Weibull ──────────────────────────────────────────────────

def test_sev_mle_matches_scipy_weibull_fit():
    rng = np.random.default_rng(5)
    for n in (5, 20, 200):
        x = stats.weibull_min.rvs(1.7, scale=30, size=n, random_state=rng)
        c, _, scale = stats.weibull_min.fit(x, floc=0)
        mu, sg = _sev_mle(np.log(x))
        assert 1 / sg[0] == pytest.approx(c, rel=1e-4)
        assert math.exp(mu[0]) == pytest.approx(scale, rel=1e-4)


@pytest.mark.parametrize('side', ['lower', 'upper', 'two-sided'])
@pytest.mark.parametrize('n', [5, 15, 50])
def test_weibull_coverage_simulation(side, n):
    """Echte Konfidenz der Weibull-Faktoren an frischen Daten (anderer Seed).
    v1.3.0 (Perzentil-Bootstrap) lag z. B. bei n=10 einseitig oben bei ca. 0,79."""
    p, g, R = 0.90, 0.95, 40000
    f = weibull_factors(n, p, g, side)
    rng = np.random.default_rng(100 + n)
    x = rng.weibull(0.8, (R, n)) * 3.0
    mu, sg = _sev_mle(np.log(x))
    F = lambda v: stats.weibull_min.cdf(v, 0.8, scale=3.0)
    if side == 'lower':
        cont = 1 - F(np.exp(mu + f['a'] * sg))
    elif side == 'upper':
        cont = F(np.exp(mu + f['b'] * sg))
    else:
        cont = F(np.exp(mu + f['b'] * sg)) - F(np.exp(mu + f['a'] * sg))
    cov = np.mean(cont >= p)
    # Toleranz: Simulationsfehler dieses Tests + Monte-Carlo-Fehler der Faktoren
    assert abs(cov - g) < 0.006


def test_weibull_ti_scale_equivariant():
    x = stats.weibull_min.rvs(2.0, scale=10, size=25, random_state=7)
    a, b = weibull_ti(x, 0.9, 0.95), weibull_ti(1000 * x, 0.9, 0.95)
    assert b.lower == pytest.approx(1000 * a.lower, rel=1e-9)
    assert b.upper == pytest.approx(1000 * a.upper, rel=1e-9)
