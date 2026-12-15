"""Monte-Carlo-Abdeckungstests (echte Konfidenz = Anteil der Läufe mit Inhalt >= p)."""
import sys, time, importlib.util, numpy as np
from scipy import stats
sys.path.insert(0, '.')
from src import tolerance_intervals as ti
spec = importlib.util.spec_from_file_location('ti13', '/home/claude/tolerance_intervals_v13.py')
ti13 = importlib.util.module_from_spec(spec); spec.loader.exec_module(ti13)
rng = np.random.default_rng(777)
def ci(c, R): return 1.96 * np.sqrt(c * (1 - c) / R)
def line(name, c, R, nominal): print(f'{name:62s} echte Konfidenz {c:.4f} ± {ci(c,R):.4f}  (nominal {nominal:.4f})', flush=True)

# Normal (vektorisiert)
R = 100000
for n, p, g in [(5, .90, .95), (10, .90, .95), (10, .99, .90), (30, .95, .95)]:
    x = rng.standard_normal((R, n)); m = x.mean(1); s = x.std(1, ddof=1)
    for meth in ['howe', 'exact']:
        k = ti.k_factor(n, p, g, 'two-sided', method=meth)
        c = np.mean(stats.norm.cdf(m + k*s) - stats.norm.cdf(m - k*s) >= p)
        line(f'Normal zweiseitig {meth:5s} n={n} p={p} γ={g}', c, R, g)
    k = ti.k_factor(n, p, g, 'upper'); c = np.mean(stats.norm.cdf(m + k*s) >= p)
    line(f'Normal einseitig oben     n={n} p={p} γ={g}', c, R, g)

# Lognormal (echte Funktion)
R = 5000
for n in [8, 25]:
    h = 0
    for _ in range(R):
        x = rng.lognormal(2, 0.7, n); r = ti.lognormal_ti(x, .9, .95, 'two-sided')
        h += stats.lognorm.cdf(r.upper, 0.7, scale=np.exp(2)) - stats.lognorm.cdf(r.lower, 0.7, scale=np.exp(2)) >= .9
    line(f'Lognormal zweiseitig (lognormal_ti) n={n} p=0.9 γ=0.95', h / R, R, .95)

# Weibull neu (Faktoren aus weibull_factors, frische Daten)
R = 40000
for side in ['lower', 'upper', 'two-sided']:
    for n in [5, 10, 20, 50]:
        f = ti.weibull_factors(n, .90, .95, side)
        x = rng.weibull(1.7, (R, n)) * 250.0
        mu, sg = ti._sev_mle(np.log(x))
        Fw = lambda v: stats.weibull_min.cdf(v, 1.7, scale=250.0)
        if side == 'lower': cont = 1 - Fw(np.exp(mu + f['a'] * sg))
        elif side == 'upper': cont = Fw(np.exp(mu + f['b'] * sg))
        else: cont = Fw(np.exp(mu + f['b'] * sg)) - Fw(np.exp(mu + f['a'] * sg))
        line(f'Weibull Pivot v1.4 {side:9s} n={n} p=0.9 γ=0.95', np.mean(cont >= .9), R, .95)
# Weibull neu end-to-end über weibull_ti (wenige Läufe)
R = 2000; h = 0
for _ in range(R):
    x = rng.weibull(0.8, 15) * 3.0; r = ti.weibull_ti(x, .9, .95, 'two-sided')
    h += stats.weibull_min.cdf(r.upper, .8, scale=3) - stats.weibull_min.cdf(r.lower, .8, scale=3) >= .9
line('Weibull Pivot v1.4 end-to-end weibull_ti n=15 zweiseitig', h / R, R, .95)

# Verteilungsfrei v1.3 vs. v1.4 (echte Funktionen)
R = 20000
for n in [100, 300]:
    for name, mod in [('v1.3 Fenster', ti13), ('v1.4 fest', ti)]:
        h = 0; nom = None
        for _ in range(R):
            x = rng.standard_normal(n); r = mod.distribution_free_ti(x, .9, .95, 'two-sided'); nom = r.confidence
            h += stats.norm.cdf(r.upper) - stats.norm.cdf(r.lower) >= .9
        line(f'Verteilungsfrei zweiseitig {name} n={n} p=0.9', h / R, R, nom)

# Auto-Kaskade
for dist, n, R in [('normal', 10, 3000), ('normal', 30, 2000), ('lognormal', 20, 1000)]:
    h = 0
    for _ in range(R):
        if dist == 'normal':
            x = rng.normal(10, 2, n); Fd = lambda v: stats.norm.cdf(v, 10, 2)
        else:
            x = rng.lognormal(1, .5, n); Fd = lambda v: stats.lognorm.cdf(v, .5, scale=np.e)
        r = ti.auto_tolerance_interval(x, .9, .95, 'two-sided', verbose=False)
        h += Fd(r.upper) - Fd(r.lower) >= .9
    line(f'Auto-Kaskade v1.4, {dist}-Daten n={n} p=0.9', h / R, R, .95)
