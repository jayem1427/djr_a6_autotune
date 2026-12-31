const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const dir=process.argv[2];
for(const n of process.argv.slice(3)){const p=await b.newPage({viewport:{width:1200,height:700},deviceScaleFactor:2});
await p.goto('file://'+dir+'/'+n+'.html');await p.evaluate(()=>document.fonts.ready);
await (await p.$('.viz')).screenshot({path:dir+'/'+n+'.png'});}
await b.close()})();
