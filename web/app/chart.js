// Zeichnet nur. Jede Zahl kommt fertig aus Python (bridge.py).

export const NAME = {
  normal: 'Normal', lognormal: 'Lognormal', weibull: 'Weibull',
  distribution_free: 'Verteilungsfrei', fallback: 'Notbehelf',
};

export function zahl(v, stellen = 6) {
  if (v === null || v === undefined) return 'n/a';
  let s = Number(v).toPrecision(stellen);
  if (s.includes('e')) {
    let [m, e] = s.split('e');
    if (m.includes('.')) m = m.replace(/\.?0+$/, '');
    s = `${m}e${e}`;
  } else if (s.includes('.')) s = s.replace(/\.?0+$/, '');
  return s.replace('.', ',').replace('-', '−');
}
export function prozent(a, stellen = 1) {
  const v = a * 100;
  if (v > 0 && v < 0.05) return '< 0,1 %';
  if (v < 100 && v > 99.95) return '> 99,9 %';
  return v.toFixed(stellen).replace('.', ',').replace(/,0+$/, '') + ' %';
}

// Farben auch für den Export, der ohne style.css auskommen muss
export const HELL = {
  '--flaeche': '#ffffff', '--tinte': '#17212b', '--tinte2': '#5b6773', '--linie': '#d5dbe1',
  '--balken': '#dde3e9', '--normal': '#257de0', '--lognormal': '#00b894', '--weibull': '#f47230',
  '--frei': '#6a4ce2', '--aussen': '#d8303c',
};
export const CHART_CSS = `
.c-txt{fill:var(--tinte2);font-size:12px}
.c-zahl{fill:var(--tinte);font-size:18px;font-weight:700}
.c-mass{fill:var(--tinte);font-size:13px}
.c-halo{paint-order:stroke;stroke:var(--flaeche);stroke-width:4px;stroke-linejoin:round}
.c-achse{stroke:var(--tinte2);stroke-width:1}
.c-gitter{stroke:var(--linie);stroke-width:1}
.c-balken{fill:var(--balken)}
.c-mlinie{stroke:var(--tinte);stroke-width:1;fill:none}
.c-spitze{fill:var(--tinte)}
.c-grenze{stroke:var(--h);stroke-width:2.5}
.c-mitte{stroke:var(--tinte2);stroke-width:1;stroke-dasharray:9 3 2 3}
.c-innen{fill:var(--h);fill-opacity:.2}
.c-aussen{fill:url(#schraffur)}
.c-schraff{stroke:var(--aussen);stroke-width:1.8}
.c-kurve{fill:none;stroke-width:2.5}
.c-neben{stroke-width:1.75;opacity:.85}
.c-pkt{fill:var(--h);stroke:var(--flaeche);stroke-width:1}
.c-pktaus{fill:var(--flaeche);stroke:var(--aussen);stroke-width:2}
.c-rang{fill:none;stroke:var(--h);stroke-width:2}
.c-diag{stroke:var(--tinte2);stroke-width:1.25}
`;
const STRICH = { normal: '', lognormal: '7 4', weibull: '2 3' };

const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const f1 = v => (Math.round(v * 10) / 10);

function ticks(von, bis, ziel) {
  const roh = (bis - von) / Math.max(1, ziel);
  const z = 10 ** Math.floor(Math.log10(roh));
  const s = [1, 2, 2.5, 5, 10].find(k => k * z >= roh) * z;
  const aus = [];
  for (let i = Math.ceil(von / s - 1e-9); i * s <= bis + 1e-9 * s; i++) aus.push(+(i * s).toPrecision(12));
  return aus;
}
function logTicks(von, bis, ziel) {             // von/bis in log10
  for (const m of [[1, 2, 3, 5, 7], [1, 2, 5], [1, 3], [1]]) {
    const a = [];
    for (let e = Math.floor(von); e <= Math.ceil(bis); e++)
      for (const k of m) { const t = Math.log10(k) + e; if (t >= von && t <= bis) a.push(+(k * 10 ** e).toPrecision(6)); }
    if (a.length <= ziel) return a.length > 1 ? a : ticks(10 ** von, 10 ** bis, ziel).filter(v => v > 0);
  }
  const s = Math.ceil((bis - von) / ziel), a = [];
  for (let e = Math.ceil(von / s) * s; e <= bis; e += s) a.push(10 ** e);
  return a;
}
const interp = (t, ys, x) => {
  const i = Math.max(0, Math.min(t.length - 2, Math.floor((x - t[0]) / (t[1] - t[0]))));
  const w = (x - t[i]) / (t[i + 1] - t[i]);
  return ys[i] === null || ys[i + 1] === null ? null : ys[i] * (1 - w) + ys[i + 1] * w;
};

/** Hauptgrafik als SVG-Text. opt: { breite, log, zeige:Set } */
export function hauptgrafik(r, opt) {
  const W = Math.max(320, Math.round(opt.breite)), schmal = W < 560;
  const A = opt.log ? r.achsen.log : r.achsen.lin;
  const f = opt.log ? Math.log10 : v => v;
  const m = { l: 14, r: 14 };
  const yO = 80, yB = schmal ? 330 : 390, H = yB + 88;
  const X = t => m.l + (t - A.von) / (A.bis - A.von) * (W - m.l - m.r);
  const px = v => (opt.log && v <= 0 ? m.l : Math.max(m.l, Math.min(W - m.r, X(f(v)))));
  const Y = d => yB - Math.min(d / A.ymax, 3) * (yB - yO - 44);
  const haupt = r.haupt, farbe = `var(--${haupt || 'frei'})`;
  const xL = r.L === null ? m.l : px(r.L), xU = r.U === null ? W - m.r : px(r.U);
  const s = [];

  const linie = name => {
    let d = '', auf = false;
    A.kurven[name].forEach((v, i) => {
      if (v === null) { auf = false; return; }
      d += `${auf ? 'L' : 'M'}${f1(X(A.t[i]))} ${f1(Y(v))}`; auf = true;
    });
    return d;
  };

  s.push(`<defs>
    <pattern id="schraffur" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="c-schraff" x1="0" y1="0" x2="0" y2="7"/></pattern>
    <clipPath id="plot"><rect x="${m.l}" y="${yO}" width="${W - m.l - m.r}" height="${yB - yO}"/></clipPath>
    <clipPath id="cin"><rect x="${f1(xL)}" y="${yO}" width="${f1(Math.max(0, xU - xL))}" height="${yB - yO}"/></clipPath>
    <clipPath id="cout"><rect x="${m.l}" y="${yO}" width="${f1(xL - m.l)}" height="${yB - yO}"/><rect x="${f1(xU)}" y="${yO}" width="${f1(W - m.r - xU)}" height="${yB - yO}"/></clipPath>
  </defs>`);

  // Achse
  const tk = opt.log ? logTicks(A.von, A.bis, W / 60) : ticks(A.von, A.bis, W / 90);
  for (const v of tk) {
    const x = f1(X(f(v)));
    s.push(`<line class="c-gitter" x1="${x}" x2="${x}" y1="${yO + 26}" y2="${yB}"/>`);
    const anker = x < 34 ? 'start' : x > W - 34 ? 'end' : 'middle';
    s.push(`<text class="c-txt" x="${x}" y="${yB + 58}" text-anchor="${anker}">${zahl(v)}</text>`);
  }
  // Histogramm
  if (A.hist) A.hist.anzahl.forEach((n, i) => {
    if (!n) return;
    const a = X(A.hist.kanten[i]), b = X(A.hist.kanten[i + 1]), y = Y(A.hist.dichte[i]);
    s.push(`<rect class="c-balken" x="${f1(a + 1)}" y="${f1(y)}" width="${f1(Math.max(1, b - a - 2))}" height="${f1(yB - y)}"/>`);
  });
  // Flächen: Intervall farbig, außerhalb schraffiert
  if (haupt) {
    const e = A.kurven[haupt].map((v, i) => [v, i]).filter(q => q[0] !== null).map(q => q[1]);
    const d = `${linie(haupt)}L${f1(X(A.t[e.at(-1)]))} ${yB}L${f1(X(A.t[e[0]]))} ${yB}Z`;
    s.push(`<path class="c-innen" d="${d}" clip-path="url(#cin)"/><path class="c-aussen" d="${d}" clip-path="url(#cout)"/>`);
  } else {
    s.push(`<rect class="c-innen" x="${f1(xL)}" y="${yO + 26}" width="${f1(Math.max(1, xU - xL))}" height="${yB - yO - 26}"/>`);
  }
  // Kurven
  for (const k of ['normal', 'lognormal', 'weibull']) {
    if (k === haupt || !A.kurven[k] || !opt.zeige.has(k)) continue;
    s.push(`<path class="c-kurve c-neben" style="stroke:var(--${k})" stroke-dasharray="${STRICH[k]}" d="${linie(k)}" clip-path="url(#plot)"/>`);
  }
  if (haupt) s.push(`<path class="c-kurve" style="stroke:${farbe}" d="${linie(haupt)}" clip-path="url(#plot)"/>`);
  s.push(`<line class="c-achse" x1="${m.l}" x2="${W - m.r}" y1="${yB}" y2="${yB}"/>`);

  // Maßlinien wie in einer technischen Zeichnung
  const spitze = (x, y, r) => `<path class="c-spitze" d="M${f1(x)} ${y}l${r * 10} -3.5v7z"/>`;
  const breit = (t, g) => t.length * g * 0.56;
  if (haupt) {
    const M = r.fits[haupt].mitte, xM = px(M), txt = `${r.fits[haupt].mitte_name} = ${zahl(M, 5)}`;
    s.push(`<line class="c-mitte" x1="${f1(xM)}" x2="${f1(xM)}" y1="${yO + 4}" y2="${yB}"/>`);
    const ks = haupt === 'normal' && r.details.k_faktor;
    const y = yO + 18, ziel = r.U !== null ? xU : xL, rechts = r.U !== null;
    if (ks && Math.abs(ziel - xM) > 110) {
      const abst = Math.abs((rechts ? r.U : r.L) - M);
      s.push(`<line class="c-mlinie" x1="${f1(xM)}" x2="${f1(ziel)}" y1="${y}" y2="${y}"/>`,
        spitze(xM, y, rechts ? 1 : -1), spitze(ziel, y, rechts ? -1 : 1));
      s.push(`<text class="c-mass c-halo" x="${f1((xM + ziel) / 2)}" y="${y + 17}" text-anchor="middle">k·s = ${zahl(abst, 5)}</text>`);
      s.push(`<text class="c-mass c-halo" x="${f1(xM + (rechts ? -7 : 7))}" y="${y + 4}" text-anchor="${rechts ? 'end' : 'start'}">${esc(txt)}</text>`);
    } else {
      const li = xM > W / 2;
      s.push(`<text class="c-mass c-halo" x="${f1(xM + (li ? -7 : 7))}" y="${y}" text-anchor="${li ? 'end' : 'start'}">${esc(txt)}</text>`);
    }
  }
  // Grenzen
  const grenze = (x, v, n, links) => {
    const t = `${n} = ${zahl(v)}`, b = breit(t, 18);
    let anker = links ? 'end' : 'start';
    if (links && x - b < 2) anker = 'start';
    if (!links && x + b > W - 2) anker = 'end';
    s.push(`<line class="c-mlinie" x1="${f1(x)}" x2="${f1(x)}" y1="26" y2="${yO}"/>`,
      `<line class="c-grenze" x1="${f1(x)}" x2="${f1(x)}" y1="${yO}" y2="${yB + 34}"/>`,
      `<text class="c-zahl" x="${f1(xU - xL < 24 ? x + (links ? -6 : 6) : x)}" y="18" text-anchor="${anker}">${t}</text>`);
  };
  if (r.L !== null) grenze(xL, r.L, 'L', true);
  if (r.U !== null) grenze(xU, r.U, 'U', false);
  if (xU - xL > 24) {
    s.push(`<line class="c-mlinie" x1="${f1(xL)}" x2="${f1(xU)}" y1="38" y2="38"/>`);
    s.push(spitze(xL, 38, 1), spitze(xU, 38, -1));
  }
  const satz = r.key === 'fallback' ? 'Notbehelf, nicht gesichert' : `mindestens ${prozent(r.p)} der Grundgesamtheit`;
  const kurz = xU - xL < breit(satz, 13) + 24 ? (r.key === 'fallback' ? 'Notbehelf' : `≥ ${prozent(r.p)}`) : satz;
  const cx = Math.max(breit(kurz, 13) / 2 + 4, Math.min(W - breit(kurz, 13) / 2 - 4, (xL + xU) / 2));
  if (xU - xL >= 24) s.push(`<text class="c-mass c-halo" x="${f1(cx)}" y="57" text-anchor="middle">${kurz}</text>`);
  // Anteile außerhalb (unter der angepassten Kurve)
  if (r.anteile) {
    const rand = (x0, x1, a) => {
      const t = prozent(a);
      if (x1 - x0 < breit(t, 13) + 6) return;
      s.push(`<text class="c-mass c-halo" x="${f1((x0 + x1) / 2)}" y="${yB - 46}" text-anchor="middle">${t}</text>`);
    };
    if (r.L !== null) rand(m.l, xL, r.anteile.unter);
    if (r.U !== null) rand(xU, W - m.r, r.anteile.ueber);
  }

  // Messwerte als Punkte, dichte Stellen gestapelt bzw. ausgedünnt
  const y0 = yB + 12, belegt = [[], [], []];
  const n = r.werte.length, schritt = n > 1500 ? Math.ceil(n / 1500) : 1;
  r.werte.forEach((v, i) => {
    const innen = !((r.L !== null && v < r.L) || (r.U !== null && v > r.U));
    if (innen && i % schritt) return;
    const x = px(v);
    let z = belegt.findIndex(b => b.length === 0 || x - b.at(-1) > 7.5);
    if (z < 0) z = i % 3;
    belegt[z].push(x);
    const y = y0 + z * 9;
    s.push(innen ? `<circle class="c-pkt" cx="${f1(x)}" cy="${y}" r="4"/>`
      : `<path class="c-pktaus" d="M${f1(x)} ${y - 5}l5 5l-5 5l-5 -5z"/>`);
  });
  if (r.key === 'distribution_free')            // die Messwerte, die die Grenzen bilden
    for (const v of [r.L, r.U]) if (v !== null) s.push(`<circle class="c-rang" cx="${f1(px(v))}" cy="${y0}" r="8"/>`);
  s.push(`<text class="c-txt" x="${W / 2}" y="${H - 8}" text-anchor="middle">Messwert${opt.log ? ' (logarithmisch)' : ''}</text>`);

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" style="--h:${farbe}" role="img" aria-label="${esc(beschreibung(r))}">${s.join('')}</svg>`;
  const lies = xp => {                           // für das Fadenkreuz
    const t = A.von + (xp - m.l) / (W - m.l - m.r) * (A.bis - A.von);
    if (t < A.von || t > A.bis) return null;
    const x = opt.log ? 10 ** t : t;
    return { x, cdf: A.cdf ? interp(A.t, A.cdf, t) : null, bis: r.werte.filter(v => v <= x).length };
  };
  return { svg, W, H, lies, oben: yO, unten: yB };
}

export function beschreibung(r) {
  const teile = [];
  if (r.L !== null) teile.push(`untere Grenze ${zahl(r.L)}`);
  if (r.U !== null) teile.push(`obere Grenze ${zahl(r.U)}`);
  return `Verteilung von ${r.n} Messwerten mit Toleranzintervall: ${teile.join(', ')}.`;
}

/** Q-Q-Diagramm: gemessener Wert gegen den vom Modell erwarteten Wert */
export function qqGrafik(r, name, breite) {
  const q = r.qq[name], log = name !== 'normal';
  const f = log ? Math.log10 : v => v;
  const W = Math.round(breite), H = W, m = { l: 52, r: 10, o: 10, u: 44 };
  const alle = [...q.soll, ...q.ist].filter(v => v !== null && (!log || v > 0)).map(f);
  let a = Math.min(...alle), b = Math.max(...alle);
  const p = (b - a) * 0.05 || 1; a -= p; b += p;
  const X = v => m.l + (f(v) - a) / (b - a) * (W - m.l - m.r);
  const Y = v => H - m.u - (f(v) - a) / (b - a) * (H - m.o - m.u);
  const s = [];
  const tk = log ? logTicks(a, b, 5) : ticks(a, b, 4);
  for (const v of tk) {
    s.push(`<line class="c-gitter" x1="${f1(X(v))}" x2="${f1(X(v))}" y1="${m.o}" y2="${H - m.u}"/><line class="c-gitter" x1="${m.l}" x2="${W - m.r}" y1="${f1(Y(v))}" y2="${f1(Y(v))}"/>`,
      `<text class="c-txt" x="${f1(X(v))}" y="${H - m.u + 16}" text-anchor="middle">${zahl(v, 4)}</text><text class="c-txt" x="${m.l - 6}" y="${f1(Y(v) + 4)}" text-anchor="end">${zahl(v, 4)}</text>`);
  }
  s.push(`<line class="c-diag" x1="${m.l}" y1="${H - m.u}" x2="${W - m.r}" y2="${m.o}"/>`);
  q.soll.forEach((v, i) => {
    if (v === null || (log && v <= 0)) return;
    s.push(`<circle class="c-pkt" cx="${f1(X(v))}" cy="${f1(Y(q.ist[i]))}" r="3.5"><title>gemessen ${zahl(q.ist[i])}, erwartet ${zahl(v)}</title></circle>`);
  });
  s.push(`<text class="c-txt" x="${(m.l + W - m.r) / 2}" y="${H - 8}" text-anchor="middle">erwartet</text>`,
    `<text class="c-txt" x="12" y="${(H - m.u) / 2}" text-anchor="middle" transform="rotate(-90 12 ${(H - m.u) / 2})">gemessen</text>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" style="--h:var(--${name})" role="img" aria-label="Q-Q-Diagramm ${NAME[name]}">${s.join('')}</svg>`;
}

/** Eigenständiges SVG (helle Farben, Überschrift und Legende im Bild) */
export function exportSvg(r, opt, zeilen) {
  const g = hauptgrafik(r, { ...opt, breite: 1000 });
  const kopf = 72, H = g.H + kopf + 30;
  const vars = Object.entries(HELL).map(([k, v]) => `${k}:${v}`).join(';');
  const innen = g.svg.replace('<svg ', `<svg x="20" y="${kopf}" `);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="${H}" viewBox="0 0 1040 ${H}" style="${vars};font-family:Bahnschrift,'DIN Alternate','Segoe UI',Helvetica,Arial,sans-serif">
<style>${CHART_CSS}</style><rect width="1040" height="${H}" fill="#ffffff"/>
<text x="34" y="32" font-size="19" font-weight="700" fill="#17212b">${esc(zeilen[0])}</text>
<text x="34" y="54" font-size="13" fill="#5b6773">${esc(zeilen[1])}</text>${innen}
<text x="34" y="${H - 14}" font-size="12" fill="#5b6773">${esc(zeilen[2])}</text></svg>`;
  return { svg, breite: 1040, hoehe: H };
}
