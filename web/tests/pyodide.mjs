// Lässt die Tests des Repositorys und der Webbrücke in derselben Python-Umgebung
// laufen, die auch im Browser rechnet. Aufruf: python3 web/build.py --test
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const web = resolve(dirname(fileURLToPath(import.meta.url)), '..'), repo = resolve(web, '..');
const v = JSON.parse(readFileSync(`${web}/dist/version.json`));
const sha = createHash('sha256').update(readFileSync(`${repo}/src/tolerance_intervals.py`)).digest('hex');
if (sha !== v.kern_sha256) { console.error('dist/ enthält einen anderen Rechenkern als src/. Neu bauen.'); process.exit(1); }

const { loadPyodide } = await import(pathToFileURL(`${web}/vendor/${v.pyodide}/pyodide.mjs`));
const py = await loadPyodide({ indexURL: `${web}/vendor/${v.pyodide}/` });
await py.loadPackage(['numpy', 'scipy', 'pytest'], { messageCallback: () => {} });

// Kern und Brücke aus dem ausgelieferten kern.zip, Tests aus dem Repository
const FS = py.FS;
FS.mkdirTree('/t');
py.unpackArchive(new Uint8Array(readFileSync(`${web}/dist/kern.zip`)), 'zip', { extractDir: '/t' });
const kopiere = (von, nach) => {
  FS.mkdirTree(nach);
  for (const e of readdirSync(von, { withFileTypes: true })) {
    if (e.name === '__pycache__') continue;
    if (e.isDirectory()) kopiere(`${von}/${e.name}`, `${nach}/${e.name}`);
    else FS.writeFile(`${nach}/${e.name}`, readFileSync(`${von}/${e.name}`));
  }
};
kopiere(`${repo}/tests`, '/t/tests');
FS.writeFile('/t/pyproject.toml', readFileSync(`${repo}/pyproject.toml`));
kopiere(`${web}/tests`, '/t/web/tests');
kopiere(`${web}/app`, '/t/web/app');
await py.runPythonAsync("import os, shutil; shutil.copy('/t/bridge.py', '/t/web/bridge.py'); os.chdir('/t')");
const code = await py.runPythonAsync(
  "import pytest; int(pytest.main(['-q', '-p', 'no:cacheprovider', '--import-mode=importlib', 'tests', 'web/tests']))");
process.exit(code);
