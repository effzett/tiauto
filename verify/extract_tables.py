"""Extrahiert Tabellenwerte aus den Test-Dateien des MIT-lizenzierten Pakets
toleranceinterval 1.0.3 (J. Ludlow / C. Jekel) per AST, ohne Code auszuführen."""
import ast, json, sys, math
src_dir, out = sys.argv[1], sys.argv[2]

def lit(node):
    if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') in ('array', 'arange'):
        if node.func.attr == 'arange':
            a = [lit(x) for x in node.args]; return list(range(*a))
        return lit(node.args[0])
    if isinstance(node, ast.Attribute) and node.attr == 'inf': return math.inf
    if isinstance(node, ast.Attribute) and node.attr == 'nan': return math.nan
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub):
        l, r = lit(node.left), lit(node.right)
        return [x - r for x in l]
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -lit(node.operand)
    if isinstance(node, ast.List): return [lit(e) for e in node.elts]
    if isinstance(node, ast.Constant): return node.value
    raise ValueError(ast.dump(node)[:80])

res = {}
for fn in ['test_twoside_normal_factor_mhe.py', 'test_twoside_normal_factor_iso.py',
           'test_oneside_normal.py', 'test_oneside_nonparmetric.py']:
    tree = ast.parse(open(f'{src_dir}/{fn}').read())
    for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
        d = {}
        for st in cls.body:
            if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name):
                try: d[st.targets[0].id] = lit(st.value)
                except ValueError: pass
        if d: res[f'{fn}:{cls.name}'] = d
json.dump(res, open(out, 'w'), indent=0, default=str)
print({k: list(v) for k, v in res.items()})
