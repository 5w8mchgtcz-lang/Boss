const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage(); await p.goto('file://' + process.cwd() + '/charte.html'); await p.waitForTimeout(800);
  const ov = await p.evaluate(()=>[...document.querySelectorAll('.page')].map((e,i)=>{const f=e.querySelector('.foot');const last=[...e.children].filter(c=>!c.classList.contains('foot')).pop();const lb=last?last.getBoundingClientRect().bottom-e.getBoundingClientRect().top:0;const fb=f?f.getBoundingClientRect().top-e.getBoundingClientRect().top:e.clientHeight;return lb>fb?`p${i+1} OVERFLOW ${Math.round(lb-fb)}px`:null}).filter(Boolean));
  console.log('overflow', JSON.stringify(ov));
  await p.pdf({ path: 'charte-nosleepinboy.pdf', format: 'A4', printBackground: true, preferCSSPageSize: true });
  for (const [k,c] of [['vert','#95bf47'],['bleu','#4aa3ff']]) {
    const a = await b.newPage({viewport:{width:1080,height:1080}});
    await a.setContent(`<body style="margin:0;background:#0a0c0c"><div style="width:1080px;height:1080px;position:relative"><div style="position:absolute;left:290px;top:290px;width:500px;height:500px;border-radius:50%;border:14px solid ${k==='vert'?'#566e2c':'#265292'}"></div><div style="position:absolute;left:400px;top:400px;width:280px;height:280px;border-radius:50%;background:${c}"></div></div></body>`);
    await a.screenshot({path:`avatar-${k}.png`});
  }
  await b.close();
})();
