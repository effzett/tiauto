"""Unabhängige Referenzimplementierungen (nicht aus tiauto übernommen)."""
import numpy as np
from scipy import stats, integrate
from scipy.optimize import brentq


def _r_of_z(z, p):
    # löse Phi(z+r) - Phi(z-r) = p nach r
    f = lambda r: stats.norm.cdf(z + r) - stats.norm.cdf(z - r) - p
    return brentq(f, 0.0, 50.0, xtol=1e-14)


def conf_two_sided_exact(k, n, p, df=None):
    """Exakte Konfidenz des zweiseitigen Normal-TI xbar ± k s (Odeh/Owen-Integral)."""
    nu = n - 1 if df is None else df
    def integrand(z):
        r = _r_of_z(z, p)
        return stats.chi2.sf(nu * r * r / (k * k), nu) * np.sqrt(n / (2 * np.pi)) * np.exp(-n * z * z / 2)
    upper = 12.0 / np.sqrt(n)
    val, _ = integrate.quad(integrand, 0, upper, limit=200, epsabs=1e-12, epsrel=1e-12)
    return 2 * val


def k_two_sided_exact(n, p, conf):
    f = lambda k: conf_two_sided_exact(k, n, p) - conf
    lo, hi = 1e-3, 2.0
    while f(hi) < 0:
        lo, hi = hi, hi * 2
    return brentq(f, lo, hi, xtol=1e-10)


def k_one_sided_exact(n, p, conf):
    return stats.nct.ppf(conf, df=n - 1, nc=stats.norm.ppf(p) * np.sqrt(n)) / np.sqrt(n)


def k_howe(n, p, conf):
    z = stats.norm.ppf((1 + p) / 2)
    return z * np.sqrt((n - 1) * (1 + 1 / n) / stats.chi2.ppf(1 - conf, n - 1))


def df_conf_two_sided(n, l, u, p):
    """Wilks: P(F(X_(u)) - F(X_(l)) >= p) = P(Bin(n,p) <= u-l-1)."""
    return stats.binom.cdf(u - l - 1, n, p)
