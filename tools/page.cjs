// page.cjs: types into the page at three widths in Chromium and WebKit. Reports layout shift, overflow and errors, and saves pictures in proofs/.
const pw = require('playwright-core'), path = require('path'), http = require('http'), fs = require('fs'), site = path.join(__dirname, '../site');
const srv = http.createServer((q, r) => { const f = path.join(site, q.url === '/' ? 'index.html' : path.basename(q.url)); if (!fs.existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': f.endsWith('html') ? 'text/html' : 'font/woff2' }).end(fs.readFileSync(f)); }).listen(0, async () => {
  const url = `http://localhost:${srv.address().port}/`; let bad = 0;
  for (const n of ['chromium', 'webkit']) { const b = await pw[n].launch(); try { for (const [w, h] of [[1440, 900], [730, 900], [390, 780]]) {
    const p = await b.newPage({ viewport: { width: w, height: h } }), err = []; p.on('pageerror', e => err.push(e.message));
    await p.addInitScript(() => { window.__cls = 0; try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: 'layout-shift', buffered: true }); } catch {} });
    await p.goto(url); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800); await p.screenshot({ path: path.join(__dirname, `../proofs/page-${n}-${w}.png`) });
    await p.fill('#en', ''); await p.type('#en', 'Where is my red car? I bought it yesterday.'); const over = await p.evaluate(() => Math.max(...[...document.querySelectorAll('#es div')].map(e => e.getBoundingClientRect().right)) - innerWidth);
    await p.screenshot({ path: path.join(__dirname, `../proofs/typed-${n}-${w}.png`) }); const cls = await p.evaluate(() => window.__cls); if (cls > .01 || over > 0 || err.length) bad = 1;
    console.log(n, w, 'shift', cls.toFixed(4), 'right edge', Math.round(over), err.join(' ')); await p.close();
  } } finally { await b.close(); } }
  srv.close(); process.exit(bad);
});
