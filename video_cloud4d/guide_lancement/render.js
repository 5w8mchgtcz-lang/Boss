const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + process.cwd() + '/guide.html'); await p.waitForTimeout(500);
  const ov=await p.evaluate(()=>[...document.querySelectorAll('.page')].map((e,i)=>{const f=e.querySelector('.foot');const last=[...e.children].filter(c=>!c.classList.contains('foot')&&!c.classList.contains('blob')).pop();const lb=last?last.getBoundingClientRect().bottom-e.getBoundingClientRect().top:0;const fb=f?f.getBoundingClientRect().top-e.getBoundingClientRect().top:e.clientHeight;return [i+1,Math.round(lb),Math.round(fb),lb>fb?'OVERFLOW':'ok']}));
  console.log(JSON.stringify(ov));
  await p.pdf({ path: 'Lance-nimporte-quel-produit.pdf', format: 'A4', printBackground: true, preferCSSPageSize: true });
  await b.close();
})();
