// Rechnet im Hintergrund: Python (Pyodide) mit dem unveränderten Rechenkern.
// Alle Dateien kommen vom selben Server; Messwerte werden nirgendwohin geschickt.
import { loadPyodide } from './pyodide-@PYODIDE@/pyodide.mjs';

const PAKETE = new URL('./pyodide-@PYODIDE@/', import.meta.url).href;
const melde = (typ, daten) => postMessage({ typ, ...daten });
let bridge;

const bereit = (async () => {
  melde('laden', { schritt: 1, text: 'Python wird geladen' });
  const py = await loadPyodide({ indexURL: PAKETE });
  melde('laden', { schritt: 2, text: 'numpy und scipy werden geladen' });
  await py.loadPackage(['numpy', 'scipy'], { messageCallback: () => {} });
  melde('laden', { schritt: 3, text: 'Rechenkern startet' });
  const antwort = await fetch(new URL('./kern.zip?v=@STAND@', import.meta.url));
  if (!antwort.ok) throw new Error('kern.zip fehlt (' + antwort.status + ')');
  py.unpackArchive(await antwort.arrayBuffer(), 'zip', { extractDir: '/home/pyodide/tiauto' });
  await py.runPythonAsync("import sys; sys.path.insert(0, '/home/pyodide/tiauto'); import bridge");
  bridge = py.pyimport('bridge');
  melde('bereit', { tabelle: JSON.parse(bridge.tabelle_json()) });
})();
bereit.catch(e => melde('startfehler', { text: String(e.message || e) }));

onmessage = async ({ data }) => {
  try { await bereit; } catch { return; }
  if (data.typ === 'rechne') {
    const json = bridge.berechne_json(data.text, JSON.stringify(data.parameter),
      zeile => melde('protokoll', { id: data.id, zeile }));
    melde('ergebnis', { id: data.id, ...JSON.parse(json) });
  } else if (data.typ === 'min_n') {
    melde('min_n', { wert: JSON.parse(bridge.min_n_json(data.p, data.conf, data.side)), side: data.side });
  }
};
