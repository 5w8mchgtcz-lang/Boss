const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  for (const k of ['vert','bleu']) {
    const p = await b.newPage(); await p.goto('file://' + process.cwd() + `/guide_${k}.html`); await p.waitForTimeout(700);
    const ov = await p.evaluate(()=>[...document.querySelectorAll('.page')].map((e,i)=>{const f=e.querySelector('.foot');const last=[...e.children].filter(c=>!c.classList.contains('foot')&&!c.classList.contains('glow')).pop();const lb=last?last.getBoundingClientRect().bottom-e.getBoundingClientRect().top:0;const fb=f?f.getBoundingClientRect().top-e.getBoundingClientRect().top:e.clientHeight;return lb>fb?`p${i+1} OVERFLOW ${Math.round(lb-fb)}`:null}).filter(Boolean));
    console.log(k, JSON.stringify(ov));
    await p.pdf({ path: `PROTOCOLE-${k}.pdf`, format: 'A4', printBackground: true, preferCSSPageSize: true });
  }
  await b.close();
})();
