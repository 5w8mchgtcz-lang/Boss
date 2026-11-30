const { chromium } = require('playwright'); const fs = require('fs'); const http = require('http'); const path = require('path');
const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
const srv = http.createServer((q, r) => { const f = path.join(__dirname, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; r.end(); } else { r.setHeader('Content-Type', f.endsWith('.js') || f.endsWith('.mjs') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream'); r.end(d); } }); }).listen(8301, async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 400, height: 400 } }); await p.goto('http://localhost:8301/scene.html?w=64&h=64'); await p.waitForFunction('window.READY === true', null, { timeout: 60000 });
  for (let k = 0; k < 3; k++) fs.writeFileSync(path.join(out, `card_${k}.png`), Buffer.from(await p.evaluate(k => window.cardPNG(k), k), 'base64'));
  for (let i = 0; i < 300; i++) fs.writeFileSync(path.join(out, `s_${String(i).padStart(4, '0')}.png`), Buffer.from(await p.evaluate(t => window.flatFrame(t), i / 30), 'base64'));
  console.log('done'); await b.close(); srv.close();
});
