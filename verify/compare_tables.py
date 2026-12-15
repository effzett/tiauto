import json, sys, math, time
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, 'verify'); sys.path.insert(0, '.')
from refimpl import k_one_sided_exact, k_howe
from kexact_fast import k2 as k_two_sided_exact
from src.tolerance_intervals import k_factor, distribution_free_ti
rows = json.load(open('verify/data/reference_values.json'))

def rnd(x, r):
    d = r['decimals']
    return math.ceil(x * 10**d - 1e-9) / 10**d if r.get('rounding') == 'ceil' else round(x, d)

def work(r):
    n = int(r['n'])
    if r['side'] == 'two-sided':
        ke = k_two_sided_exact(n, r['p'], r['conf']); kp = k_factor(n, r['p'], r['conf'], 'two-sided')
    elif r['side'] == 'one-sided':
        ke = k_one_sided_exact(n, r['p'], r['conf']); kp = k_factor(n, r['p'], r['conf'], 'upper')
    else:
        res = distribution_free_ti(np.arange(1, n + 1, dtype=float), r['p'], r['conf'], 'lower')
        lp = int(res.lower)
        # Programm fällt auf l=1 zurück, wenn n nicht reicht; Tabelle hat dann None
        ok_ = (r['l'] == lp) if r['l'] is not None else (res.confidence < r['conf'])
        return dict(r, prog_l=lp, prog_conf=res.confidence, ok_prog=ok_, ok_ref=True)
    tol = 10**-r['decimals'] * (1.0 if r.get('rounding') == 'ceil' else 0.5) + 1e-9
    return dict(r, k_exact=ke, k_prog=kp, ok_ref=abs(rnd(ke, r) - r['k']) <= 10**-r['decimals'] + 1e-9,
                ok_prog=abs(rnd(kp, r) - r['k']) <= 10**-r['decimals'] + 1e-9, relerr_prog=kp / r['k'] - 1)

if __name__ == '__main__':
    t = time.time()
    with Pool(4) as pool: out = pool.map(work, rows, chunksize=8)
    json.dump(out, open('verify/data/compare_result.json', 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    from collections import defaultdict
    agg = defaultdict(lambda: [0, 0, 0, 0.0])
    for o in out:
        a = agg[o['source']]; a[0] += 1; a[1] += o['ok_ref']; a[2] += o['ok_prog']
        if 'relerr_prog' in o: a[3] = min(a[3], o['relerr_prog'])
    for s, (N, okr, okp, mr) in sorted(agg.items()):
        print(f'{s:42s} n={N:4d}  Referenz-OK {okr:4d}  Programm-OK {okp:4d}  min. rel. Abw. Programm {100*mr:+.2f}%')
    bad = [o for o in out if not o['ok_ref']]
    print('Referenzimpl. weicht ab:', [(o['source'], o['n'], o['p'], o['conf'], o['k'], round(o['k_exact'], 4)) for o in bad][:20])
    print(f'{time.time()-t:.0f}s')
