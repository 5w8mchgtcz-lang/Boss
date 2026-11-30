const { chromium } = require('playwright'); const fs = require('fs'); const http = require('http'); const path = require('path');
const [,, mode, outDir, w, h, ...rest] = process.argv; fs.mkdirSync(outDir, { recursive: true });
const srv = http.createServer((q, r) => { const f = path.join(__dirname, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; r.end(); } else { r.setHeader('Content-Type', f.endsWith('.js') || f.endsWith('.mjs') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream'); r.end(d); } }); }).listen((+process.env.PORT||8123), async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
  const p = await b.newPage({ viewport: { width: +w, height: +h } }); p.on('console', m => console.log('page:', m.text())); p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto(`http://localhost:${process.env.PORT||8123}/scene.html?w=${w}&h=${h}`); await p.waitForFunction('window.READY === true', null, { timeout: 60000 });
  let times = [];
  if (mode === 'test') times = rest.map(Number); else { const fps = 30, dur = +rest[0], a = +(rest[1] || 0), z = +(rest[2] || dur * fps); for (let i = a; i < z; i++) times.push(i / fps); }
  const t0 = Date.now();
  for (const t of times) { const idx = mode === 'test' ? t.toFixed(2) : String(Math.round(t * 30)).padStart(4, '0'); const f = path.join(outDir, `f_${idx}.jpg`); if (mode !== 'test' && fs.existsSync(f)) continue;
    await p.evaluate(t => window.renderAt(t), t); const d = await p.evaluate(() => window.frameJPEG(0.93)); fs.writeFileSync(f, Buffer.from(d, 'base64')); }
  console.log('done', times.length, 'frames in', (Date.now() - t0) / 1000, 's'); await b.close(); srv.close();
});
