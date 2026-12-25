// browsers.cjs: every tuning sentence, measured in Chromium and WebKit against HarfBuzz. Needs playwright-core.
// Sentences go in with the unbreakable space and hyphen, as on the page: WebKit redraws ordinary spaces at full width and measures a line one word at a time.
const pw = require('playwright-core'), fs = require('fs'), path = require('path'), root = path.join(__dirname, '..');
const J = JSON.parse(fs.readFileSync(root + '/proofs/widths.json')), font = fs.readFileSync(root + '/fonts/LinguaFranklin.woff2').toString('base64');
const page = `<!doctype html><meta charset=utf-8><style>@font-face{font-family:L;src:url(data:font/woff2;base64,${font})}body{font:100px L;white-space:nowrap}span{position:absolute}</style><body>`;
Promise.all(['chromium', 'webkit'].map(async n => {
  const b = await pw[n].launch();
  try {
    const p = await b.newPage(); await p.setContent(page); await p.evaluate(() => document.fonts.load('100px L'));
    const r = await p.evaluate(J => { const t0 = performance.now(), out = J.map(([s]) => { const e = document.createElement('span'); e.textContent = s.replaceAll(' ', '\u202f').replaceAll('-', '\u2011'); document.body.append(e); const w = e.getBoundingClientRect().width; e.remove(); return w; }); return { ms: performance.now() - t0, out }; }, J);
    const bad = J.filter(([s, w], i) => Math.abs(r.out[i] - w * 100) > 1.5).map(([s, w]) => [s, +(w * 100).toFixed(1), +r.out[J.findIndex(x => x[0] === s)].toFixed(1)]);
    console.log(n, b.version(), J.length - bad.length, 'of', J.length, 'match,', (r.ms / J.length).toFixed(2), 'ms per sentence'); bad.slice(0, 6).forEach(x => console.log('  ', ...x));
  } finally { await b.close(); }
})).catch(e => { console.error(e.message); process.exit(1); });
