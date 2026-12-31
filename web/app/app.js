import { BEISPIELE } from './beispiele.js?v=@STAND@';
import { CHART_CSS, NAME, beschreibung, exportSvg, hauptgrafik, prozent, qqGrafik, zahl } from './chart.js?v=@STAND@';

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
document.head.append(Object.assign(document.createElement('style'), { textContent: CHART_CSS }));

let worker, bereit = false, lauf = null, nr = 0, uhr;
let r = null, zuletzt = null, gezeichnet = null;
const zeige = new Set();

// ── Worker ────────────────────────────────────────────────
function starte() {
  bereit = false;
  $('fortschritt').hidden = false;
  worker = new Worker('worker.js?v=@STAND@', { type: 'module' });
  worker.onmessage = ({ data: d }) => HANDLER[d.typ](d);
  worker.onerror = e => HANDLER.startfehler({ text: e.message || 'Worker lässt sich nicht starten' });
}
const HANDLER = {
  laden(d) { $('fortschritt').value = d.schritt; if (!lauf) status(d.text + ' …'); },
  bereit(d) {
    bereit = true;
    $('fortschritt').hidden = true;
    if (!lauf) status('Bereit.');
    $('mintab').innerHTML = '<thead><tr><th>p</th><th>Konfidenz</th><th>einseitig</th><th>zweiseitig</th></tr></thead><tbody>'
      + d.tabelle.map(z => `<tr><td>${z[0].toFixed(2).replace('.', ',')}</td><td>${z[1].toFixed(2).replace('.', ',')}</td><td>${z[2]}</td><td>${z[3]}</td></tr>`).join('') + '</tbody>';
    minN();
  },
  startfehler(d) {
    stopp();
    $('fortschritt').hidden = true;
    status('');
    fehler(location.protocol === 'file:'
      ? 'Die Seite muss über einen Webserver laufen, direkt aus dem Ordner geöffnet startet Python nicht.'
      : `Python ließ sich nicht starten: ${d.text}. Seite neu laden; hilft das nicht, einen aktuellen Browser verwenden.`);
  },
  protokoll(d) { if (lauf === d.id) { $('live').insertAdjacentHTML('beforeend', `<li>${esc(d.zeile)}</li>`); } },
  min_n(d) {
    const m = $('method').value, t = `n = ${d.wert} (${d.side === 'two-sided' ? 'zweiseitig' : 'einseitig'})`;
    $('minn').textContent = m === 'auto' || m === 'distribution_free'
      ? `Verteilungsfrei braucht mindestens ${t}.` : 'Methode vorgegeben, die Verteilung wird nicht geprüft.';
  },
  ergebnis(d) {
    if (lauf !== d.id) return;
    stopp();
    if (d.fehler !== undefined) { fehler(d.fehler); return; }
    r = d.ok;
    zeigeErgebnis();
  },
};

// ── Eingabe ───────────────────────────────────────────────
const wert = id => { const v = $(id).valueAsNumber; return Number.isFinite(v) ? v : null; };
const eingabe = () => ({
  text: $('daten').value,
  parameter: { p: wert('p'), conf: wert('conf'), alpha: $('method').value === 'auto' ? wert('alpha') : 0.05, side: $('side').value, method: $('method').value },
});
const status = t => { $('status').textContent = t; };
function fehler(t) {
  $('fehler').textContent = t;
  $('fehler').hidden = !t;
  if (t) { $('leer').hidden = true; $('fehler').scrollIntoView({ block: 'nearest' }); }
}

function rechne() {
  if (lauf) return;
  fehler('');
  const e = eingabe();
  zuletzt = JSON.stringify(e);
  lauf = ++nr;
  $('veraltet').hidden = true;
  $('live').innerHTML = '';
  $('leertext').textContent = bereit ? 'Rechnet …' : 'Der Rechner startet, danach wird sofort gerechnet.';
  $('leer').hidden = false;
  $('inhalt').hidden = true;
  $('los').disabled = true;
  $('abbrechen').hidden = false;
  const t0 = Date.now();
  uhr = setInterval(() => {
    const s = Math.round((Date.now() - t0) / 1000);
    if (bereit && s >= 1) status(`Rechnet seit ${s} s. Der Weibull-Test simuliert und dauert einige Sekunden.`);
  }, 500);
  worker.postMessage({ typ: 'rechne', id: lauf, ...e });
}
function stopp() {
  clearInterval(uhr);
  lauf = null;
  $('los').disabled = false;
  $('abbrechen').hidden = true;
  $('leer').hidden = true;
  status(bereit ? 'Bereit.' : '');
}
$('abbrechen').onclick = () => {              // Python lässt sich nur mit dem Worker beenden
  worker.terminate();
  stopp();
  if (r) { $('inhalt').hidden = false; geaendert(); }
  else { $('leer').hidden = false; $('leertext').textContent = 'Abgebrochen.'; $('live').innerHTML = ''; }
  starte();
};
function geaendert() {
  $('alpha').disabled = $('method').value !== 'auto';
  $('veraltet').hidden = !r || lauf !== null || JSON.stringify(eingabe()) === JSON.stringify(r.eingabe);
}
function minN() {
  const p = wert('p'), conf = wert('conf');
  if (!bereit || lauf) return;
  if (p >= 0.01 && p <= 0.999 && conf >= 0.5 && conf <= 0.999)
    worker.postMessage({ typ: 'min_n', p, conf, side: $('side').value });
  else $('minn').textContent = '';
}
$('form').addEventListener('submit', e => { e.preventDefault(); rechne(); });
$('form').addEventListener('input', e => {
  if (e.target.id === 'daten') $('beispiel').value = '';
  geaendert();
  if (['p', 'conf', 'side', 'method'].includes(e.target.id)) minN();
});
$('daten').addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); rechne(); } });
for (const b of BEISPIELE) $('beispiel').add(new Option(b.titel, b.key));
$('beispiel').onchange = () => {
  const b = BEISPIELE.find(q => q.key === $('beispiel').value);
  if (b) { $('daten').value = b.text; geaendert(); rechne(); }
};
$('leeren').onclick = () => { $('daten').value = ''; $('beispiel').value = ''; geaendert(); $('daten').focus(); };

async function lies(datei) {
  const roh = await datei.arrayBuffer();
  let t;
  try { t = new TextDecoder('utf-8', { fatal: true }).decode(roh); }
  catch { t = new TextDecoder('windows-1252').decode(roh); }   // deutsches Excel
  $('daten').value = t.replace(/\r\n?/g, '\n');
  $('beispiel').value = '';
  geaendert();
  status(`Geladen: ${datei.name}`);
}
$('oeffnen').onclick = () => $('datei').click();
$('datei').onchange = e => { if (e.target.files[0]) lies(e.target.files[0]); e.target.value = ''; };
const D = $('daten');
D.addEventListener('dragover', e => { if (e.dataTransfer.types.includes('Files')) { e.preventDefault(); D.classList.add('ziel'); } });
D.addEventListener('dragleave', () => D.classList.remove('ziel'));
D.addEventListener('drop', e => { D.classList.remove('ziel'); if (e.dataTransfer.files[0]) { e.preventDefault(); lies(e.dataTransfer.files[0]); } });

// ── Ergebnis ──────────────────────────────────────────────
const SEITE = { 'two-sided': 'zweiseitig', lower: 'einseitig unten', upper: 'einseitig oben' };
const DETAIL = {
  k_faktor: 'k-Faktor', mittelwert: 'Mittelwert x̄', std_abw: 'Std.abw. s', shapiro_wilk_p: 'Shapiro-Wilk p',
  mu_log: 'Mittelwert log(x)', s_log: 'Std.abw. log(x)', shapiro_wilk_p_log: 'Shapiro-Wilk p, log(x)',
  shape_c: 'Form c', scale_lambda: 'Skala λ', n_simulation: 'Simulationen',
  mc_standardfehler_konfidenz: 'Standardfehler der Konfidenz', ks_stat: 'KS-Statistik', ks_p_raw: 'KS p, unkorrigiert',
  einzel_konfidenz_quantilgrenzen: 'Einzelkonfidenz der Grenzen', ordnungsstatistiken: 'Ordnungsstatistiken',
  ordnungsstatistik: 'Ordnungsstatistik', 'tatsächliche_konfidenz': 'Tatsächliche Konfidenz', geforderte_konfidenz: 'Geforderte Konfidenz',
};
const komma = s => /^-?\d+\.\d+(e[-+]?\d+)?$/.test(s) ? String(s).replace('.', ',') : s;
const zeile = ([a, b]) => `<tr><th scope="row">${esc(a)}</th><td>${esc(b)}</td></tr>`;

function satz() {
  if (r.key === 'fallback') {
    const g = r.side === 'two-sided' ? `von ${zahl(r.L)} bis ${zahl(r.U)}` : r.side === 'lower' ? `ab ${zahl(r.L)}` : `bis ${zahl(r.U)}`;
    return `Notbehelf: Normal-Intervall ${g}. Die ${prozent(r.conf_soll)} Konfidenz ist nicht gesichert.`;
  }
  const kopf = `Mit ${prozent(r.conf)} Konfidenz liegen mindestens ${prozent(r.p)} der Grundgesamtheit `;
  if (r.side === 'two-sided') return `${kopf}zwischen ${zahl(r.L)} und ${zahl(r.U)}.`;
  return r.side === 'lower' ? `${kopf}über ${zahl(r.L)}.` : `${kopf}unter ${zahl(r.U)}.`;
}
function zeigeErgebnis() {
  r.eingabe = JSON.parse(zuletzt);
  $('leer').hidden = true;
  $('inhalt').hidden = false;
  $('aussage').textContent = satz();
  $('untertitel').textContent = `${r.method.replace(/ \[.*\]/, '')}, ${SEITE[r.side]}, n = ${r.n}. Eingabe gelesen mit: ${r.einlesen}.`;
  const w = [];
  if (r.key === 'fallback') w.push('Keine Verteilung passt, und für ein verteilungsfreies Intervall reichen die Werte nicht. Mit mehr Messwerten wird ein verteilungsfreies Intervall möglich (ab n = ' + r.min_n + ').');
  else if (r.key !== 'distribution_free') w.push(r.details.hinweis_modellwahl
    || 'Methode vorgegeben: Die Konfidenz gilt nur, wenn die Messwerte wirklich dieser Verteilung folgen.');
  $('warnung').textContent = w.join(' ');
  $('warnung').hidden = !w.length;

  zeige.clear();
  $('logwahl').hidden = !r.achsen.log;
  $('log').checked = r.log_empfohlen;
  legende();
  zeichne();

  $('wegteil').hidden = !r.weg;
  const STATUS = { abgelehnt: 'abgelehnt', gewaehlt: 'gewählt', entfaellt: 'übersprungen', offen: 'nicht geprüft' };
  $('weg').innerHTML = (r.weg || []).map(s => {
    const f = s.key === 'distribution_free' ? 'frei' : s.key === 'fallback' ? 'normal' : s.key;
    const st = s.key === 'distribution_free' && s.status === 'abgelehnt' ? 'zu wenige Werte' : STATUS[s.status];
    return `<li class="${s.status}" style="--f:var(--${f})"><b>${NAME[s.key]}</b><span>${st}</span><span>${s.status === 'offen' ? '' : esc(s.text)}</span></li>`;
  }).join('');

  const det = Object.entries(r.details).filter(([k]) => !k.startsWith('hinweis') && k !== 'warnung')
    .map(([k, v]) => [DETAIL[k] || k, komma(String(v))]);
  $('details').innerHTML = [['Untere Grenze L', r.L === null ? 'offen' : zahl(r.L)], ['Obere Grenze U', r.U === null ? 'offen' : zahl(r.U)],
    ['Abdeckung p', prozent(r.p)], ['Konfidenz', prozent(r.conf_soll)],
    ...(r.method_wahl === 'auto' ? [['Testniveau α', zahl(r.alpha)]] : []), ...det].map(zeile).join('');
  $('kennwerte').innerHTML = r.kennwerte.map(zeile).join('');
  $('protokoll').textContent = r.log;
  $('roh').textContent = r.werte.map(v => zahl(v)).join('   ');
  geaendert();
  minN();
}

const strich = (f, d) => `<svg width="26" height="10" aria-hidden="true"><path class="c-kurve" d="M1 5h24" style="stroke:var(--${f})" stroke-dasharray="${d}"/></svg>`;
function legende() {
  const h = r.haupt || 'frei', t = [];
  if (r.haupt) t.push(`<span>${strich(r.haupt, '')}${NAME[r.haupt]}, an die Werte angepasst</span>`);
  if (r.anteile) {
    t.push(`<span><svg width="16" height="14" style="--h:var(--${h})" aria-hidden="true"><rect class="c-innen" width="16" height="14"/></svg>${prozent(r.anteile.innen)} der Kurve im Intervall</span>`);
    t.push(`<span><svg width="16" height="14" aria-hidden="true"><path class="c-schraff" d="M0 14L14 0M-4 8L4 0M6 18L20 4"/></svg>${prozent(1 - r.anteile.innen)} außerhalb</span>`);
  }
  const aus = r.unter + r.ueber;
  t.push(`<span><svg width="12" height="12" style="--h:var(--${h})" aria-hidden="true"><circle class="c-pkt" cx="6" cy="6" r="5"/></svg>${r.n - aus} ${r.n - aus === 1 ? 'Messwert' : 'Messwerte'} im Intervall</span>`);
  if (aus) t.push(`<span><svg width="14" height="14" aria-hidden="true"><path class="c-pktaus" d="M7 2l5 5l-5 5l-5 -5z"/></svg>${aus} außerhalb</span>`);
  if (r.key === 'distribution_free') t.push(`<span><svg width="18" height="18" style="--h:var(--frei)" aria-hidden="true"><circle class="c-rang" cx="9" cy="9" r="7"/></svg>Messwerte, die die Grenzen bilden</span>`);
  if (r.achsen.lin.hist) t.push('<span><svg width="12" height="14" aria-hidden="true"><rect class="c-balken" width="12" height="14"/></svg>Häufigkeit</span>');
  const D = { normal: '', lognormal: '7 4', weibull: '2 3' };
  for (const k of Object.keys(r.fits)) if (k !== r.haupt)
    t.push(`<label class="${zeige.has(k) ? '' : 'aus'}"><input type="checkbox" data-k="${k}" ${zeige.has(k) ? 'checked' : ''}>${strich(k, D[k])}${NAME[k]} zum Vergleich</label>`);
  $('legende').innerHTML = t.join('');
}
$('legende').addEventListener('change', e => {
  const k = e.target.dataset.k;
  e.target.checked ? zeige.add(k) : zeige.delete(k);
  e.target.closest('label').classList.toggle('aus', !e.target.checked);
  zeichne();
});
$('log').onchange = zeichne;

function zeichne(breite) {
  if (!r || $('inhalt').hidden) return;
  const b = typeof breite === 'number' ? breite : $('grafik').clientWidth;
  gezeichnet = hauptgrafik(r, { breite: b, log: $('log').checked && !!r.achsen.log, zeige });
  $('grafik').innerHTML = gezeichnet.svg;
  $('tip').hidden = true;
  const namen = Object.keys(r.qq);
  $('qqteil').hidden = !namen.length;
  const p = k => (r.weg || []).find(s => s.key === k);
  $('qq').innerHTML = namen.map(k => {
    const s = p(k);
    const t = s && s.p !== null ? `${s.status === 'abgelehnt' ? 'abgelehnt' : 'nicht abgelehnt'}, ${s.text}` : 'nicht getestet';
    return `<div><h3>${NAME[k]}</h3><p>${t}</p>${qqGrafik(r, k, 300)}</div>`;
  }).join('');
}
let letzte = 0;
new ResizeObserver(([e]) => { const b = Math.round(e.contentRect.width); if (b && b !== letzte) { letzte = b; zeichne(); } }).observe($('grafik'));

// Fadenkreuz mit Ablesewerten
let faden = null;
function ablesen(xp) {
  const a = gezeichnet && gezeichnet.lies(xp), svg = $('grafik').firstElementChild;
  svg?.querySelector('#faden')?.remove();
  if (!a) { $('tip').hidden = true; return; }
  faden = xp;
  svg.insertAdjacentHTML('beforeend', `<line id="faden" x1="${xp}" x2="${xp}" y1="${gezeichnet.oben}" y2="${gezeichnet.unten + 34}"/>`);
  $('tip').innerHTML = `<b>${zahl(a.x, 5)}</b>${a.cdf !== null ? `<br>darunter liegen ${prozent(a.cdf)} der Kurve` : ''}<br>und ${a.bis} von ${r.n} Messwerten`.replace(a.cdf === null ? '<br>und' : '\0', '<br>darunter liegen');
  $('tip').hidden = false;
  const sk = svg.getBoundingClientRect().width / gezeichnet.W, tw = $('tip').offsetWidth;
  const l = xp * sk + 14 + tw > gezeichnet.W * sk ? xp * sk - tw - 14 : xp * sk + 14;
  $('tip').style.transform = `translate(${Math.max(0, l)}px,${gezeichnet.oben * sk + 50}px)`;
}
const G = $('grafik');
G.addEventListener('pointermove', e => { const b = G.firstElementChild.getBoundingClientRect(); ablesen((e.clientX - b.left) * gezeichnet.W / b.width); });
G.addEventListener('pointerleave', () => ablesen(-1));
G.addEventListener('blur', () => ablesen(-1));
G.addEventListener('keydown', e => {
  const d = { ArrowLeft: -8, ArrowRight: 8 }[e.key];
  if (!d) return;
  e.preventDefault();
  ablesen(Math.max(15, Math.min(gezeichnet.W - 15, (faden ?? gezeichnet.W / 2) + d)));
});

// ── Ausgabe ───────────────────────────────────────────────
function sichere(blob, name) {
  const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
const bild = () => {
  const teile = [];
  if (r.anteile) teile.push(`${prozent(r.anteile.innen)} der angepassten Kurve (${NAME[r.haupt]}) im Intervall`);
  teile.push(`${r.n - r.unter - r.ueber} von ${r.n} Messwerten im Intervall`);
  if (r.key === 'fallback') teile.push('Notbehelf, keine Verteilung passt');
  return exportSvg(r, { log: $('log').checked && !!r.achsen.log, zeige }, [satz(),
    `${r.method.replace(/ \[.*\]/, '')}, ${SEITE[r.side]}, n = ${r.n}`,
    `${teile.join('; ')}. Toleranzintervall-Rechner, Kern ${r.kern}`]);
};
$('svg').onclick = () => sichere(new Blob([bild().svg], { type: 'image/svg+xml' }), 'toleranzintervall.svg');
$('png').onclick = async () => {
  const b = bild(), url = URL.createObjectURL(new Blob([b.svg], { type: 'image/svg+xml' }));
  const img = new Image();
  img.src = url;
  await img.decode();
  const c = Object.assign(document.createElement('canvas'), { width: b.breite * 2, height: b.hoehe * 2 });
  c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
  URL.revokeObjectURL(url);
  c.toBlob(x => sichere(x, 'toleranzintervall.png'), 'image/png');
};
let offenVorher = [];
$('druck').onclick = () => print();
addEventListener('beforeprint', () => {
  offenVorher = [...document.querySelectorAll('#inhalt details')].map(d => [d, d.open]);
  offenVorher.forEach(([d]) => { d.open = true; });
  $('druckzeile').textContent = `Bericht vom ${new Date().toLocaleString('de-DE', { dateStyle: 'medium', timeStyle: 'short' })}`;
  if (r) zeichne(700);
});
addEventListener('afterprint', () => { offenVorher.forEach(([d, o]) => { d.open = o; }); zeichne(); });

// ── Los ───────────────────────────────────────────────────
$('daten').value = BEISPIELE[0].text;
$('beispiel').value = BEISPIELE[0].key;
starte();
rechne();
