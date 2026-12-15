import numpy as np
from scipy import stats
from scipy.optimize import brentq
_GL_X, _GL_W = np.polynomial.legendre.leggauss(256)

def _r_of_z(z, p):
    r = np.full_like(z, stats.norm.ppf((1 + p) / 2)) + 0.5 * z * z
    for _ in range(100):
        g = stats.norm.cdf(z + r) - stats.norm.cdf(z - r) - p
        dg = stats.norm.pdf(z + r) + stats.norm.pdf(z - r)
        step = g / dg
        r = np.maximum(r - step, r / 2)
        if np.max(np.abs(step)) < 1e-13: break
    return r

def conf2(k, n, p):
    zmax = 9.0 / np.sqrt(n)
    z = 0.5 * zmax * (_GL_X + 1); w = 0.5 * zmax * _GL_W
    r = _r_of_z(z, p); nu = n - 1
    f = stats.chi2.sf(nu * r * r / (k * k), nu) * np.sqrt(n / (2 * np.pi)) * np.exp(-n * z * z / 2)
    return 2 * np.sum(w * f)

def k2(n, p, conf):
    f = lambda k: conf2(k, n, p) - conf
    lo, hi = 1e-6, 2.0
    while f(hi) < 0: lo, hi = hi, 2 * hi
    return brentq(f, lo, hi, xtol=1e-12)
