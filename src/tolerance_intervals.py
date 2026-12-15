#!/usr/bin/env python3
"""
Automatisierte Berechnung von Toleranzintervallen.

Entscheidungslogik (parametrisch zuerst):
1. Shapiro-Wilk auf Normalität → Normal-TI (k-Faktor)
2. Daten > 0 und Shapiro-Wilk auf log(x) → Lognormal-TI
3. Daten > 0 und Weibull-GoF (Monte-Carlo-KS) → Weibull-TI (Pivotmethode)
4. n ausreichend für verteilungsfrei? → verteilungsfrei (Order Statistics)
5. Sonst: Warnung + Normal-TI als Fallback

Begründung: Das verteilungsfreie Verfahren kann bei n ≈ n_min nur die
Extremwerte verwenden und liefert die schwächste Aussage. Parametrische
Verfahren nutzen alle n Datenpunkte und sind daher informativer –
besonders bei kleinem n.

Autor: Frank / Claude
"""

import numpy as np
from scipy import stats
from scipy.optimize import brentq
from dataclasses import dataclass
from typing import Optional
import warnings


@dataclass
class ToleranceResult:
    """Ergebnis einer Toleranzintervall-Berechnung."""
    method: str
    lower: Optional[float]
    upper: Optional[float]
    coverage: float          # Mindestanteil der Population (p)
    confidence: float        # Konfidenzniveau (1 - alpha)
    side: str                # 'two-sided', 'lower', 'upper'
    n: int
    details: dict

    def __repr__(self):
        if self.side == 'two-sided':
            interval = f'[{self.lower:.6g}, {self.upper:.6g}]'
        elif self.side == 'lower':
            interval = f'[{self.lower:.6g}, ∞)'
        else:
            interval = f'(-∞, {self.upper:.6g}]'
        return (
            f"Toleranzintervall ({self.method})\n"
            f"  Intervall:   {interval}\n"
            f"  Abdeckung:   {self.coverage*100:.1f}%\n"
            f"  Konfidenz:   {self.confidence*100:.1f}%\n"
            f"  n:           {self.n}\n"
            f"  Details:     {self.details}"
        )


# ─────────────────────────────────────────────────────────────
# 1. Verteilungsfreies Toleranzintervall
# ─────────────────────────────────────────────────────────────

def min_n_distribution_free(p: float, confidence: float, side: str = 'two-sided') -> int:
    """
    Minimales n für ein verteilungsfreies Toleranzintervall,
    das mindestens Anteil p der Population mit gegebener Konfidenz abdeckt.

    Für two-sided: verwendet x_(1) und x_(n) als Grenzen.
    Die Konfidenz, dass [x_(1), x_(n)] mindestens p abdeckt, ist:
        1 - n*p^(n-1) + (n-1)*p^n  (für r=1, s=n)

    Für one-sided: P(X_(n) >= x_p) = 1 - p^n >= confidence
        => n >= log(1-confidence) / log(p)
    """
    if side in ('lower', 'upper'):
        # Einseitig: n >= log(alpha) / log(p)
        alpha = 1 - confidence
        n = int(np.ceil(np.log(alpha) / np.log(p)))
        return max(n, 2)
    else:
        # Zweiseitig mit r=1, s=n (äußerste Ordnungsstatistiken)
        # Konfidenz = 1 - n*p^(n-1) + (n-1)*p^n
        for n in range(2, 10000):
            conf = 1 - n * p**(n-1) + (n-1) * p**n
            if conf >= confidence:
                return n
        return 10000  # Sollte nicht erreicht werden


def distribution_free_ti(data: np.ndarray, p: float = 0.95,
                         confidence: float = 0.95,
                         side: str = 'two-sided') -> ToleranceResult:
    """
    Verteilungsfreies Toleranzintervall basierend auf Ordnungsstatistiken.

    Zweiseitig: [x_(l), x_(u)] mit dem kleinsten Rangabstand d = u - l, der die
    geforderte Konfidenz erreicht, und möglichst symmetrischer Lage
    l = floor((n+1-d)/2) (Meeker/Hahn/Escobar 2017, Kap. 5, Ex. 5.9).
    Die Ränge hängen nur von n, p und Konfidenz ab, nicht von den Messwerten.

    Konfidenzformel (Wilks): CPTI(n, l, u, p) = pbinom(u - l - 1; n, p)

    Einseitig: Wählt die innerste Ordnungsstatistik, die die geforderte
    Konfidenz noch erreicht.
    """
    n = len(data)
    sorted_data = np.sort(data)

    if side == 'two-sided':
        # ── Minimaler Rangabstand d = u - l mit binom.cdf(d-1; n, p) >= confidence
        d_min = None
        for d in range(1, n):
            if stats.binom.cdf(d - 1, n, p) >= confidence:
                d_min = d
                break

        if d_min is None:
            # n reicht nicht: äußerste Ordnungsstatistiken, Konfidenz < gefordert
            d_min = n - 1

        # ── Ränge VORAB und nur aus (n, d) festlegen, möglichst symmetrisch:
        #    l = floor((n + 1 - d) / 2), u = l + d   (Meeker/Hahn/Escobar 2017, Ex. 5.9:
        #    n=100, p=0.90, 95 % → x_(2), x_(98)).
        #    Die Ränge dürfen NICHT anhand der Messwerte gewählt werden (z. B. „engstes
        #    Fenster“): Dann gilt die Wilks-Konfidenz nicht mehr (bis v1.3.0 der Fall).
        best_l = (n + 1 - d_min) // 2
        best_u = best_l + d_min
        actual_conf = stats.binom.cdf(d_min - 1, n, p)
        lower = sorted_data[best_l - 1]
        upper = sorted_data[best_u - 1]

        details = {
            'ordnungsstatistiken': f'x_({best_l}), x_({best_u})',
            'tatsächliche_konfidenz': f'{actual_conf:.4f}',
            'geforderte_konfidenz': f'{confidence:.4f}',
        }

    elif side == 'upper':
        # Oberes TI: (-∞, x_(u)]
        # P(F(x_(u)) >= p) = stats.binom.cdf(u-1, n, p)
        # Finde kleinstes u mit stats.binom.cdf(u-1, n, p) >= confidence
        best_u = n  # Fallback
        for u in range(1, n + 1):
            if stats.binom.cdf(u - 1, n, p) >= confidence:
                best_u = u
                break
        actual_conf = stats.binom.cdf(best_u - 1, n, p)
        lower = None
        upper = sorted_data[best_u - 1]

        details = {
            'ordnungsstatistik': f'x_({best_u})',
            'tatsächliche_konfidenz': f'{actual_conf:.4f}',
            'geforderte_konfidenz': f'{confidence:.4f}',
        }

    else:  # lower
        # Unteres TI: [x_(l), ∞)
        # P(1 - F(x_(l)) >= p) = 1 - stats.binom.cdf(l-1, n, 1-p)
        # Finde größtes l mit 1 - stats.binom.cdf(l-1, n, 1-p) >= confidence
        best_l = 1  # Fallback
        for l in range(n, 0, -1):
            if 1 - stats.binom.cdf(l - 1, n, 1 - p) >= confidence:
                best_l = l
                break
        actual_conf = 1 - stats.binom.cdf(best_l - 1, n, 1 - p)
        lower = sorted_data[best_l - 1]
        upper = None

        details = {
            'ordnungsstatistik': f'x_({best_l})',
            'tatsächliche_konfidenz': f'{actual_conf:.4f}',
            'geforderte_konfidenz': f'{confidence:.4f}',
        }

    return ToleranceResult(
        method='Verteilungsfrei (Ordnungsstatistiken)',
        lower=lower, upper=upper,
        coverage=p, confidence=actual_conf,
        side=side, n=n,
        details=details
    )


# ─────────────────────────────────────────────────────────────
# 2. Normalverteilungs-Toleranzintervall (k-Faktor)
# ─────────────────────────────────────────────────────────────

_GL_X, _GL_W = np.polynomial.legendre.leggauss(256)


def _r_of_z(z: np.ndarray, p: float) -> np.ndarray:
    """Löst Phi(z + r) - Phi(z - r) = p nach r (vektorisiert, Newton)."""
    r = np.full_like(z, stats.norm.ppf((1 + p) / 2)) + 0.5 * z * z
    for _ in range(100):
        g = stats.norm.cdf(z + r) - stats.norm.cdf(z - r) - p
        dg = stats.norm.pdf(z + r) + stats.norm.pdf(z - r)
        step = g / dg
        r = np.maximum(r - step, r / 2)
        if np.max(np.abs(step)) < 1e-13:
            break
    return r


def confidence_two_sided_normal(k: float, n: int, p: float) -> float:
    """
    Exakte Konfidenz des zweiseitigen Normal-TI  x̄ ± k·s  (Odeh/Owen-Integral):

        γ(k) = 2 ∫_0^∞ √(n/2π) e^{-n z²/2} · P(χ²_{n-1} > (n-1) r(z,p)² / k²) dz,

    mit Φ(z + r) − Φ(z − r) = p. Integration per Gauß-Legendre (256 Knoten)
    über z ∈ [0, 9/√n] (Rest < 1e-17).
    """
    zmax = 9.0 / np.sqrt(n)
    z = 0.5 * zmax * (_GL_X + 1)
    w = 0.5 * zmax * _GL_W
    r = _r_of_z(z, p)
    nu = n - 1
    f = (stats.chi2.sf(nu * r * r / (k * k), nu)
         * np.sqrt(n / (2 * np.pi)) * np.exp(-n * z * z / 2))
    return float(2 * np.sum(w * f))


def k_factor_howe(n: int, p: float, confidence: float) -> float:
    """Howe-Näherung (1969) für den zweiseitigen k-Faktor (nur zum Vergleich)."""
    z_p = stats.norm.ppf((1 + p) / 2)
    chi2_val = stats.chi2.ppf(1 - confidence, df=n - 1)
    return z_p * np.sqrt((n - 1) * (1 + 1 / n) / chi2_val)


def k_factor(n: int, p: float, confidence: float,
             side: str = 'two-sided', method: str = 'exact') -> float:
    """
    Berechnet den k-Faktor für ein Toleranzintervall unter Normalverteilung.

    Einseitig:  Exakte Lösung über nichtzentrale t-Verteilung.
                P(T_{n-1, delta=z_p*sqrt(n)} <= k*sqrt(n)) = confidence

    Zweiseitig: method='exact' (Standard ab v1.4.0): exakter Faktor nach
                Odeh/Owen, d. h. k löst confidence_two_sided_normal(k) = confidence.
                Stimmt mit Meeker/Hahn/Escobar (2017) Tab. J.5a/b und
                ISO 16269-6:2014 Anh. F überein.
                method='howe': Howe-Näherung (bis v1.3.0 Standard; leicht zu klein,
                d. h. Konfidenz leicht unter dem Nennwert).
    """
    if n < 2:
        raise ValueError("k-Faktor benötigt n >= 2.")
    if side in ('lower', 'upper'):
        # Einseitig: exakt über nichtzentrale t-Verteilung
        z_p = stats.norm.ppf(p)
        delta = z_p * np.sqrt(n)
        # k * sqrt(n) = t_{n-1, 1-alpha, delta}
        k = stats.nct.ppf(confidence, df=n-1, nc=delta) / np.sqrt(n)
        return float(k)
    if method == 'howe':
        return float(k_factor_howe(n, p, confidence))
    if method != 'exact':
        raise ValueError(f"Unbekannte k-Faktor-Methode '{method}'.")

    def f(k):
        return confidence_two_sided_normal(k, n, p) - confidence

    lo, hi = 1e-6, 2.0
    while f(hi) < 0:
        lo, hi = hi, 2 * hi
    return float(brentq(f, lo, hi, xtol=1e-12))


def normal_ti(data: np.ndarray, p: float = 0.95,
              confidence: float = 0.95,
              side: str = 'two-sided') -> ToleranceResult:
    """Toleranzintervall unter Normalverteilungsannahme."""
    n = len(data)
    x_bar = np.mean(data)
    s = np.std(data, ddof=1)
    k = k_factor(n, p, confidence, side)

    if side == 'two-sided':
        lower = x_bar - k * s
        upper = x_bar + k * s
    elif side == 'lower':
        lower = x_bar - k * s
        upper = None
    else:
        lower = None
        upper = x_bar + k * s

    # Shapiro-Wilk p-Wert für Dokumentation
    if n >= 3:
        sw_stat, sw_p = stats.shapiro(data)
    else:
        sw_stat, sw_p = None, None

    return ToleranceResult(
        method='Normal (k-Faktor)',
        lower=lower, upper=upper,
        coverage=p, confidence=confidence,
        side=side, n=n,
        details={
            'k_faktor': f'{k:.4f}',
            'mittelwert': f'{x_bar:.6g}',
            'std_abw': f'{s:.6g}',
            'shapiro_wilk_p': f'{sw_p:.4f}' if sw_p is not None else 'n/a',
        }
    )


# ─────────────────────────────────────────────────────────────
# 3. Lognormal-Toleranzintervall
# ─────────────────────────────────────────────────────────────

def lognormal_ti(data: np.ndarray, p: float = 0.95,
                 confidence: float = 0.95,
                 side: str = 'two-sided') -> ToleranceResult:
    """
    Toleranzintervall unter Lognormalverteilungsannahme.
    Berechnet TI auf log-Skala und transformiert zurück.
    """
    if np.any(data <= 0):
        raise ValueError("Lognormal-TI erfordert strikt positive Daten.")

    log_data = np.log(data)
    n = len(log_data)
    mu_log = np.mean(log_data)
    s_log = np.std(log_data, ddof=1)
    k = k_factor(n, p, confidence, side)

    if side == 'two-sided':
        lower = np.exp(mu_log - k * s_log)
        upper = np.exp(mu_log + k * s_log)
    elif side == 'lower':
        lower = np.exp(mu_log - k * s_log)
        upper = None
    else:
        lower = None
        upper = np.exp(mu_log + k * s_log)

    # Shapiro-Wilk auf log-Daten
    if n >= 3:
        sw_stat, sw_p = stats.shapiro(log_data)
    else:
        sw_stat, sw_p = None, None

    return ToleranceResult(
        method='Lognormal (k-Faktor auf log-Skala)',
        lower=lower, upper=upper,
        coverage=p, confidence=confidence,
        side=side, n=n,
        details={
            'k_faktor': f'{k:.4f}',
            'mu_log': f'{mu_log:.6g}',
            's_log': f'{s_log:.6g}',
            'shapiro_wilk_p_log': f'{sw_p:.4f}' if sw_p is not None else 'n/a',
        }
    )


# ─────────────────────────────────────────────────────────────
# 3b. Weibull-Toleranzintervall (Pivotmethode, Monte-Carlo)
# ─────────────────────────────────────────────────────────────

def weibull_gof(data: np.ndarray, alpha: float = 0.05):
    """
    Weibull-Anpassungstest.

    Fittet Weibull (loc=0) per MLE und testet mit
    Anderson-Darling (via KS + Monte-Carlo-korrigiertem p-Wert).

    Returns: (shape_c, scale_lam, ad_stat, p_value)

    Da scipy.stats.anderson Weibull nicht direkt unterstützt,
    verwenden wir einen KS-Test mit Lilliefors-Korrektur via
    Monte-Carlo-Simulation (500 Replikationen).
    """
    n = len(data)
    if np.any(data <= 0):
        return None, None, None, 0.0  # Weibull braucht positive Daten

    # MLE-Fit mit loc=0 (Standard-Weibull)
    try:
        c, loc, scale = stats.weibull_min.fit(data, floc=0)
    except Exception:
        return None, None, None, 0.0

    if c <= 0 or scale <= 0:
        return None, None, None, 0.0

    # KS-Statistik gegen gefittete Verteilung
    ks_stat, _ = stats.kstest(data, 'weibull_min', args=(c, 0, scale))

    # Monte-Carlo p-Wert (Lilliefors-Korrektur):
    # Simuliere unter H0 und zähle wie oft KS >= beobachtet
    n_mc = 500
    count = 0
    rng = np.random.default_rng(seed=42)
    for _ in range(n_mc):
        sim = stats.weibull_min.rvs(c, loc=0, scale=scale, size=n,
                                     random_state=rng)
        try:
            c_sim, _, scale_sim = stats.weibull_min.fit(sim, floc=0)
            ks_sim, _ = stats.kstest(sim, 'weibull_min',
                                      args=(c_sim, 0, scale_sim))
            if ks_sim >= ks_stat:
                count += 1
        except Exception:
            count += 1  # Konservativ: Fehler zählt als "nicht abgelehnt"

    mc_p = count / n_mc
    return c, scale, ks_stat, mc_p


def _sev_mle(y: np.ndarray, max_iter: int = 100):
    """
    Vektorisierte ML-Schätzung (mu, sigma) der Extremwertverteilung (kleinster Wert)
    für log-transformierte Weibull-Daten; jede Zeile von y ist eine Stichprobe.
    Entspricht dem Weibull-MLE mit loc=0: shape = 1/sigma, scale = exp(mu).
    """
    y = np.atleast_2d(np.asarray(y, dtype=float))
    m = y.mean(axis=1, keepdims=True)
    s = y.std(axis=1, keepdims=True)
    if np.any(s <= 0):
        raise ValueError("Weibull-Fit nicht möglich: alle Werte gleich.")
    z = (y - m) / s
    zbar = z.mean(axis=1, keepdims=True)
    c = np.full((y.shape[0], 1), 1.2825)      # Start: 1/sigma ≈ π/(√6·sd)
    for _ in range(max_iter):
        cz = c * z
        cz -= cz.max(axis=1, keepdims=True)
        w = np.exp(cz)
        s0 = w.sum(axis=1, keepdims=True)
        s1 = (w * z).sum(axis=1, keepdims=True)
        s2 = (w * z * z).sum(axis=1, keepdims=True)
        g = s1 / s0 - 1 / c - zbar
        h = s2 / s0 - (s1 / s0) ** 2 + 1 / c ** 2
        step = g / h
        c = np.maximum(c - step, c / 4)
        if np.max(np.abs(step / c)) < 1e-12:
            break
    cz = c * z
    mx = cz.max(axis=1, keepdims=True)
    mu_z = (np.log(np.exp(cz - mx).mean(axis=1, keepdims=True)) + mx) / c
    return (m + s * mu_z)[:, 0], (s / c)[:, 0]


def _sev_quantile(q):
    """Quantil der Standard-Extremwertverteilung (kleinster Wert): log(-log(1-q))."""
    return np.log(-np.log1p(-q))


def _sev_cdf(y):
    return -np.expm1(-np.exp(y))


def _simulate_sev_mle(n: int, n_sim: int, rng) -> tuple:
    """ML-Schätzer aus n_sim Standard-SEV-Stichproben (mu=0, sigma=1) der Größe n."""
    mus, sigmas = [], []
    chunk = max(1, 2_000_000 // n)
    done = 0
    while done < n_sim:
        m = min(chunk, n_sim - done)
        y = np.log(rng.standard_exponential((m, n)))   # log Exp(1) ~ SEV(0, 1)
        mu, sg = _sev_mle(y)
        mus.append(mu)
        sigmas.append(sg)
        done += m
    return np.concatenate(mus), np.concatenate(sigmas)


_WEIBULL_FACTOR_CACHE: dict = {}


def weibull_factors(n: int, p: float, confidence: float, side: str,
                    n_sim: int = 20000, seed: int = 20260215) -> dict:
    """
    Toleranzfaktoren für Weibull-Daten (vollständige, unzensierte Stichprobe)
    nach der Pivotmethode für Log-Location-Scale-Verteilungen.

    Mit y = log(x) ~ SEV(mu, sigma) und ML-Schätzern (mû, σ̂) ist
    T_q = (y_q − mû)/σ̂ eine Pivotgröße: ihre Verteilung hängt nicht von
    (mu, sigma) ab und wird durch Simulation aus SEV(0, 1) bestimmt.

    Rückgabe: Faktoren a, b mit  L = exp(mû + a·σ̂),  U = exp(mû + b·σ̂).

    Einseitig: a bzw. b ist das (1−γ)- bzw. γ-Quantil von T_q (exakt bis auf
    Monte-Carlo-Fehler).
    Zweiseitig: a = (1−γ')-Quantil von T_{(1−p)/2}, b = γ'-Quantil von T_{(1+p)/2};
    γ' wird an einer zweiten, unabhängigen Simulation so kalibriert, dass
    P(Inhalt von [L, U] >= p) = γ gilt (Inhalt ist ebenfalls pivotal).
    """
    key = (n, p, confidence, side, n_sim, seed)
    if key in _WEIBULL_FACTOR_CACHE:
        return _WEIBULL_FACTOR_CACHE[key]
    rng = np.random.default_rng(seed)
    m1, s1 = _simulate_sev_mle(n, n_sim, rng)
    res = {'n_sim': n_sim, 'seed': seed}
    if side == 'upper':
        t = (_sev_quantile(p) - m1) / s1
        res['b'] = float(np.quantile(t, confidence))
    elif side == 'lower':
        t = (_sev_quantile(1 - p) - m1) / s1
        res['a'] = float(np.quantile(t, 1 - confidence))
    else:
        t_lo = (_sev_quantile((1 - p) / 2) - m1) / s1
        t_hi = (_sev_quantile((1 + p) / 2) - m1) / s1
        m2, s2 = _simulate_sev_mle(n, n_sim, rng)

        def cover(g):
            a = np.quantile(t_lo, 1 - g)
            b = np.quantile(t_hi, g)
            content = _sev_cdf(m2 + s2 * b) - _sev_cdf(m2 + s2 * a)
            return np.mean(content >= p), a, b

        # cover(g) steigt monoton in g. Die Einzelkonfidenz γ' kann unter γ liegen,
        # da der Inhalt auch dann >= p sein kann, wenn eine Quantilgrenze verfehlt wird.
        lo, hi = 0.5, 1 - (1 - confidence) / 2
        while cover(lo)[0] >= confidence and lo > 1e-3:
            lo = lo / 2
        while cover(hi)[0] < confidence and hi < 1 - 1e-6:
            hi = 1 - (1 - hi) / 2
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            if cover(mid)[0] >= confidence:
                hi = mid
            else:
                lo = mid
        c_ach, a, b = cover(hi)
        res.update(a=float(a), b=float(b), gamma_einzel=float(hi),
                   konfidenz_kalibrierung=float(c_ach))
    _WEIBULL_FACTOR_CACHE[key] = res
    return res


def weibull_ti(data: np.ndarray, p: float = 0.95,
               confidence: float = 0.95,
               side: str = 'two-sided',
               n_sim: int = 20000) -> ToleranceResult:
    """
    Toleranzintervall unter Weibull-Annahme (loc = 0, vollständige Daten).

    Verfahren (ab v1.4.0): Pivotmethode für Log-Location-Scale-Verteilungen,
    Faktoren per Monte-Carlo-Simulation (siehe weibull_factors). Die Konfidenz
    ist bis auf den Monte-Carlo-Fehler exakt.

    Bis v1.3.0 wurde ein Perzentil-Bootstrap verwendet; dessen tatsächliche
    Konfidenz lag in Simulationen deutlich unter dem Nennwert
    (z. B. n=10, p=0.90, 95 %, einseitig oben: ca. 79 %).
    """
    data = np.asarray(data, dtype=float)
    n = len(data)
    if np.any(data <= 0):
        raise ValueError("Weibull-TI erfordert strikt positive Daten.")
    if n < 3:
        raise ValueError("Weibull-TI benötigt mindestens 3 Messwerte.")

    mu_hat, sigma_hat = _sev_mle(np.log(data))
    mu_hat, sigma_hat = float(mu_hat[0]), float(sigma_hat[0])
    c, scale = 1 / sigma_hat, float(np.exp(mu_hat))

    fac = weibull_factors(n, p, confidence, side, n_sim=n_sim)
    lower = float(np.exp(mu_hat + fac['a'] * sigma_hat)) if 'a' in fac else None
    upper = float(np.exp(mu_hat + fac['b'] * sigma_hat)) if 'b' in fac else None
    if side == 'upper':
        lower = None
    elif side == 'lower':
        upper = None

    ks_stat, ks_p = stats.kstest(data, 'weibull_min', args=(c, 0, scale))
    mc_se = np.sqrt(confidence * (1 - confidence) / fac['n_sim'])

    details = {
        'shape_c': f'{c:.4f}',
        'scale_lambda': f'{scale:.6g}',
        'n_simulation': fac['n_sim'],
        'mc_standardfehler_konfidenz': f'{mc_se:.4f}',
        'ks_stat': f'{ks_stat:.4f}',
        'ks_p_raw': f'{ks_p:.4f}',
    }
    if 'gamma_einzel' in fac:
        details['einzel_konfidenz_quantilgrenzen'] = f"{fac['gamma_einzel']:.4f}"

    return ToleranceResult(
        method='Weibull (Pivotmethode, Monte-Carlo)',
        lower=lower, upper=upper,
        coverage=p, confidence=confidence,
        side=side, n=n,
        details=details,
    )


# ─────────────────────────────────────────────────────────────
# 4. Automatische Methoden-Auswahl
# ─────────────────────────────────────────────────────────────

_HINWEIS_MODELLWAHL = (
    'Verteilung per Anpassungstest an denselben Daten gewählt; die Konfidenz gilt '
    'nur, wenn das Modell zutrifft (nicht abgelehnt ≠ nachgewiesen, v. a. bei kleinem n).'
)


def auto_tolerance_interval(
    data,
    p: float = 0.95,
    confidence: float = 0.95,
    side: str = 'two-sided',
    method: str = 'auto',
    alpha_shapiro: float = 0.05,
    verbose: bool = True,
) -> ToleranceResult:
    """
    Automatische Berechnung eines Toleranzintervalls.

    Entscheidungslogik (parametrisch zuerst, bei method='auto'):
    1. Shapiro-Wilk p >= alpha auf Rohdaten? → Normal-TI
    2. Daten > 0 und Shapiro-Wilk p >= alpha auf log(Daten)? → Lognormal-TI
    3. Daten > 0 und Weibull-GoF p >= alpha? → Weibull-TI (Pivotmethode)
    4. n >= n_min für verteilungsfrei? → verteilungsfrei (Ordnungsstatistiken)
    5. Sonst → Normal-TI mit Warnung (Fallback)

    Begründung: Parametrische Verfahren nutzen alle n Datenpunkte und
    liefern engere Intervalle als das verteilungsfreie Verfahren, das
    bei n ≈ n_min nur die Extremwerte verwenden kann. Verteilungsfrei
    kommt erst zum Zug, wenn keine Verteilung passt UND genug Daten
    vorhanden sind.

    Wichtig: Die Modellwahl erfolgt anhand derselben Daten (Vortest). Ein
    nicht abgelehnter Anpassungstest ist kein Nachweis der Verteilung,
    besonders bei kleinem n. Die angegebene Konfidenz gilt nur unter der
    Annahme, dass das gewählte Modell zutrifft. Das Ergebnis enthält dazu
    den Eintrag details['hinweis_modellwahl'].

    Parameters
    ----------
    data : array-like
        Messwerte
    p : float
        Mindestabdeckung der Population (z.B. 0.95 = 95%)
    confidence : float
        Konfidenzniveau (z.B. 0.95 = 95%)
    side : str
        'two-sided', 'lower', oder 'upper'
    method : str
        'auto' (Standard), 'normal', 'lognormal', 'weibull',
        oder 'distribution_free' für erzwungene Methodenwahl
    alpha_shapiro : float
        Signifikanzniveau für Shapiro-Wilk-Test (Standard: 0.05)
    verbose : bool
        Ausgabe der Entscheidungsschritte

    Returns
    -------
    ToleranceResult
    """
    data = np.asarray(data, dtype=float)
    data = data[~np.isnan(data)]  # NaN entfernen
    n = len(data)

    if n < 2:
        raise ValueError(f"Mindestens 2 Messwerte nötig, habe {n}.")

    def log(msg):
        if verbose:
            print(f"  → {msg}")

    # ── Erzwungene Methodenwahl ──
    if method != 'auto':
        if verbose:
            print(f"\n{'='*60}")
            print(f"Toleranzintervall-Berechnung (Methode: {method})")
            print(f"  n={n}, p={p}, confidence={confidence}, side={side}")
            print(f"{'='*60}")

        if method == 'normal':
            log("Erzwungen: Normal (k-Faktor)")
            result = normal_ti(data, p, confidence, side)
        elif method == 'lognormal':
            if np.any(data <= 0):
                raise ValueError("Lognormal erfordert strikt positive Daten.")
            log("Erzwungen: Lognormal (k-Faktor auf log-Skala)")
            result = lognormal_ti(data, p, confidence, side)
        elif method == 'weibull':
            if np.any(data <= 0):
                raise ValueError("Weibull erfordert strikt positive Daten.")
            log("Erzwungen: Weibull (Pivotmethode)")
            result = weibull_ti(data, p, confidence, side)
        elif method == 'distribution_free':
            min_n = min_n_distribution_free(p, confidence, side)
            if n < min_n:
                raise ValueError(
                    f"Verteilungsfrei benötigt mindestens n={min_n}, "
                    f"vorhanden n={n}."
                )
            log("Erzwungen: Verteilungsfrei (Ordnungsstatistiken)")
            result = distribution_free_ti(data, p, confidence, side)
        else:
            raise ValueError(
                f"Unbekannte Methode '{method}'. "
                f"Erlaubt: auto, normal, lognormal, weibull, distribution_free"
            )

        if verbose:
            print(f"\n{result}")
        return result

    # ── Automatische Methodenwahl ──
    min_n = min_n_distribution_free(p, confidence, side)

    if verbose:
        print(f"\n{'='*60}")
        print(f"Automatische Toleranzintervall-Berechnung")
        print(f"  n={n}, p={p}, confidence={confidence}, side={side}")
        print(f"{'='*60}")

    # ── Schritt 1: Normalverteilung? ──
    if n >= 3:
        sw_stat, sw_p = stats.shapiro(data)
        log(f"Shapiro-Wilk auf Rohdaten: W={sw_stat:.4f}, p={sw_p:.4f}")

        if sw_p >= alpha_shapiro:
            log(f"✓ Normalverteilung nicht abgelehnt (p={sw_p:.4f} >= {alpha_shapiro})")
            result = normal_ti(data, p, confidence, side)
            result.details['hinweis_modellwahl'] = _HINWEIS_MODELLWAHL
            if verbose:
                print(f"\n{result}")
            return result

        log(f"✗ Normalverteilung abgelehnt (p={sw_p:.4f} < {alpha_shapiro})")
    else:
        log(f"n < 3, Shapiro-Wilk nicht möglich")

    # ── Schritt 2: Lognormalverteilung? ──
    if np.all(data > 0) and n >= 3:
        sw_stat_log, sw_p_log = stats.shapiro(np.log(data))
        log(f"Shapiro-Wilk auf log(Daten): W={sw_stat_log:.4f}, p={sw_p_log:.4f}")

        if sw_p_log >= alpha_shapiro:
            log(f"✓ Lognormalverteilung nicht abgelehnt (p={sw_p_log:.4f} >= {alpha_shapiro})")
            result = lognormal_ti(data, p, confidence, side)
            result.details['hinweis_modellwahl'] = _HINWEIS_MODELLWAHL
            if verbose:
                print(f"\n{result}")
            return result

        log(f"✗ Lognormalverteilung abgelehnt (p={sw_p_log:.4f} < {alpha_shapiro})")

    # ── Schritt 3: Weibull-Verteilung? ──
    if np.all(data > 0) and n >= 5:
        log(f"Teste Weibull-Anpassung (Monte-Carlo-KS-Test)...")
        wb_c, wb_scale, wb_ks, wb_p = weibull_gof(data, alpha_shapiro)

        if wb_c is not None:
            log(f"Weibull-Fit: shape={wb_c:.4f}, scale={wb_scale:.6g}, "
                f"KS={wb_ks:.4f}, MC-p={wb_p:.4f}")

            if wb_p >= alpha_shapiro:
                log(f"✓ Weibull-Verteilung nicht abgelehnt "
                    f"(MC-p={wb_p:.4f} >= {alpha_shapiro})")
                result = weibull_ti(data, p, confidence, side)
                result.details['hinweis_modellwahl'] = _HINWEIS_MODELLWAHL
                if verbose:
                    print(f"\n{result}")
                return result

            log(f"✗ Weibull-Verteilung abgelehnt "
                f"(MC-p={wb_p:.4f} < {alpha_shapiro})")
        else:
            log(f"✗ Weibull-Fit fehlgeschlagen")

    # ── Schritt 4: Verteilungsfrei möglich? ──
    log(f"Verteilungsfrei benötigt min. n={min_n}, vorhanden n={n}")

    if n >= min_n:
        log(f"✓ Genug Daten für verteilungsfreies Verfahren")
        result = distribution_free_ti(data, p, confidence, side)
        if verbose:
            print(f"\n{result}")
        return result

    log(f"✗ Nicht genug Daten für verteilungsfreies Verfahren (n={n} < {min_n})")

    # ── Schritt 5: Fallback → Normal mit Warnung ──
    log(f"⚠ WARNUNG: Keine Verteilung passt gut. Verwende Normal-TI als Fallback.")
    log(f"  Ergebnis mit Vorsicht interpretieren! Ggf. mehr Daten sammeln.")

    result = normal_ti(data, p, confidence, side)
    result.method += ' [FALLBACK – Verteilung unklar!]'
    result.details['warnung'] = 'Weder Normal-, Lognormal- noch Weibull-Verteilung bestätigt'

    if verbose:
        print(f"\n{result}")
    return result


# ─────────────────────────────────────────────────────────────
# 5. Hilfsfunktion: Übersichtstabelle min_n
# ─────────────────────────────────────────────────────────────

def print_min_n_table():
    """Druckt eine Übersichtstabelle der Mindeststichprobengrößen."""
    print(f"\nMindeststichprobengrößen für verteilungsfreie Toleranzintervalle")
    print(f"{'p':>8} {'conf':>8} {'einseitig':>12} {'zweiseitig':>12}")
    print(f"{'-'*44}")
    for p in [0.90, 0.95, 0.99]:
        for conf in [0.90, 0.95, 0.99]:
            n1 = min_n_distribution_free(p, conf, 'lower')
            n2 = min_n_distribution_free(p, conf, 'two-sided')
            print(f"{p:>8.2f} {conf:>8.2f} {n1:>12d} {n2:>12d}")


# ─────────────────────────────────────────────────────────────
# Demo
# ─────────────────────────────────────────────────────────────

if __name__ == '__main__':
    np.random.seed(42)

    print_min_n_table()

    # Demo 1: Genug Daten → verteilungsfrei
    print("\n\n" + "▶"*30 + " DEMO 1: Große Stichprobe (n=100)")
    data1 = np.random.normal(50, 5, size=100)
    auto_tolerance_interval(data1)

    # Demo 2: Wenig Daten, normalverteilt → Normal-TI
    print("\n\n" + "▶"*30 + " DEMO 2: Kleine Stichprobe, normalverteilt (n=20)")
    data2 = np.random.normal(100, 10, size=20)
    auto_tolerance_interval(data2)

    # Demo 3: Wenig Daten, lognormalverteilt → Lognormal-TI
    print("\n\n" + "▶"*30 + " DEMO 3: Kleine Stichprobe, lognormal (n=25)")
    data3 = np.random.lognormal(3, 0.5, size=25)
    auto_tolerance_interval(data3)

    # Demo 4: Wenig Daten, keine klare Verteilung → Fallback
    print("\n\n" + "▶"*30 + " DEMO 4: Kleine Stichprobe, bimodal (n=15)")
    data4 = np.concatenate([np.random.normal(10, 1, 8), np.random.normal(30, 1, 7)])
    auto_tolerance_interval(data4)

    # Demo 5: Weibull-verteilte Lebensdauerdaten (stark rechtsschief)
    print("\n\n" + "▶"*30 + " DEMO 5: Lebensdauer, Weibull (n=30)")
    # shape=0.8: abnehmende Ausfallrate (Frühausfälle / infant mortality)
    data5 = stats.weibull_min.rvs(0.8, loc=0, scale=500, size=30,
                                    random_state=np.random.RandomState(0))
    auto_tolerance_interval(data5)

    # Demo 6: Einseitig
    print("\n\n" + "▶"*30 + " DEMO 6: Einseitig, obere Grenze (n=30)")
    data6 = np.random.normal(0, 1, size=30)
    auto_tolerance_interval(data6, side='upper')

    # Demo 7: Eigene Daten eingeben
    print("\n\n" + "▶"*30 + " DEMO 7: Praxisbeispiel - Messwerte")
    messwerte = [4.2, 4.5, 4.1, 4.8, 4.3, 4.6, 4.4, 4.7, 4.2, 4.5,
                 4.3, 4.6, 4.4, 4.5, 4.3]
    auto_tolerance_interval(messwerte, p=0.95, confidence=0.95, side='two-sided')

    # Demo 8a: Meeker Daten: upper
    print("\n\n" + "▶"*30 + " DEMO 8a: Praxisbeispiel - Messwerte Meeker Buch 3.2, Ex. 4.4")
    messwerte = [50.3, 48.3, 49.6, 50.4, 51.9]
    auto_tolerance_interval(messwerte, p=0.90, confidence=0.95, side='upper')

    # Demo 8b: Meeker Daten: lower
    print("\n\n" + "▶"*30 + " DEMO 8b: Praxisbeispiel - Messwerte Meeker Buch 3.2, Ex. 4.6")
    messwerte = [50.3, 48.3, 49.6, 50.4, 51.9]
    auto_tolerance_interval(messwerte, p=0.90, confidence=0.95, side='lower')

    # Demo 8c: Meeker Daten: two sided
    print("\n\n" + "▶"*30 + " DEMO 8c: Praxisbeispiel - Messwerte Meeker Buch 3.2, Ex. 4.9")
    messwerte = [50.3, 48.3, 49.6, 50.4, 51.9]
    auto_tolerance_interval(messwerte, p=0.90, confidence=0.95, side='two-sided')

    # Demo 9: Meeker verteilungsfreie Daten: two sided
    print("\n\n" + "▶"*30 + " DEMO 9: Praxisbeispiel - Messwerte Meeker Buch 5.3, Ex. 5.9")
    messwerte = [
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
    auto_tolerance_interval(messwerte, p=0.90, confidence=0.95, side='two-sided')

    # Demo 10: Gleiche Meeker-Daten, aber erzwungen verteilungsfrei
    print("\n\n" + "▶"*30 + " DEMO 10: Meeker 5.9 – erzwungen verteilungsfrei")
    auto_tolerance_interval(messwerte, p=0.90, confidence=0.95,
                        side='two-sided', method='distribution_free')