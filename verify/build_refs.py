import json, math, sys
raw = json.load(open('verify/data/published_tables.json'))
rows = []
for key, d in raw.items():
    if 'J5' in key:
        src = 'Meeker/Hahn/Escobar 2017, Tab. ' + key.split('Escobar')[1]
        ncol = len(d['coverage'])
        for i, n in enumerate(d['sample_size']):
            for j in range(ncol):
                rows.append(dict(source=src, side='two-sided', n=n, p=d['coverage'][j], conf=d['confidence'][j], k=d['factor_g'][i*ncol+j], decimals=3))
    elif 'Iso' in key:
        m = len(d['number_of_samples'])
        for i, n in enumerate(d['sample_size']):
            rows.append(dict(source='ISO 16269-6:2014 Anh. F, Tab. ' + key.split('Iso')[1], side='two-sided', n=n, p=d['coverage'], conf=d['confidence'], k=d['factor_k5'][i*m], decimals=4, rounding='ceil'))
    elif 'oneside_normal' in key:
        ncol = len(d['P'])
        for i, n in enumerate(d['sample_sizes']):
            for j in range(ncol):
                rows.append(dict(source='Montgomery/Runger 2018, Tab. XII', side='one-sided', n=n, p=d['P'][j], conf=d['G'][j], k=d['K'][i*ncol+j], decimals=3))
    elif 'nonparmetric' in key:
        ncol = len(d['P'])
        for i, n in enumerate(d['sample_sizes']):
            for j in range(ncol):
                v = d['K'][i*ncol+j]
                # Tabelle J.11 (nach -1 in Quelldatei wieder +1): Index der Ordnungsstatistik von unten für untere Grenze
                rows.append(dict(source='Meeker/Hahn/Escobar 2017, Tab. J.11', side='one-sided-df', n=n, p=d['P'][j], conf=d['G'][j], l=(None if (isinstance(v,float) and math.isnan(v)) else int(round(v+1)))))
rows = [r for r in rows if not (isinstance(r['n'], float) and math.isinf(r['n']))]
json.dump(rows, open('verify/data/reference_values.json','w'), indent=1)
from collections import Counter; print(Counter(r['source'] for r in rows), len(rows))
