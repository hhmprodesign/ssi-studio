import puppeteer from 'puppeteer-core';
import fs from 'fs';
const seed = fs.readFileSync('seed.json','utf8');
const b = await puppeteer.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
const p = await b.newPage();
await p.setViewport({width:390,height:764,deviceScaleFactor:2,isMobile:true,hasTouch:true});
const base='http://localhost:8787', meta={};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function go(url,seeded){
  await p.goto(base+'/',{waitUntil:'networkidle0'});
  await p.evaluate((s,on)=>{localStorage.clear(); if(on) localStorage.setItem('ssi:progress:v1',s);},seed,seeded);
  await p.goto(base+url,{waitUntil:'networkidle0'}); await sleep(500);
}
const box=async(fn,arg)=>p.evaluate(fn,arg);
async function full(name){ // full page without the fixed nav (header strip + nav strip come from the viewport shot)
  await p.screenshot({path:`s/${name}_vp.png`});
  await p.addStyleTag({content:'nav.fixed{display:none!important} header.sticky{position:relative!important}'});
  await sleep(200);
  await p.screenshot({path:`s/${name}_full.png`,fullPage:true});
}
const textBox=(re)=>{const e=[...document.querySelectorAll('a,button,span,p,div,h1,h2,h3')].filter(e=>new RegExp(re,'i').test(e.textContent)&&e.children.length<3&&e.textContent.length<70)[0]; if(!e) return null; const r=e.getBoundingClientRect(); return [r.left,r.top+scrollY,r.width,r.height];};
fs.mkdirSync('s',{recursive:true});
// home
await go('/',0); await p.screenshot({path:'s/home.png'});
// day page
await go('/current-affairs/2026/11/27/',0); meta.src=await box(textBox,'^Official source: PIB$'); await full('day');
// quiz before / after tapping B
await go('/quiz/2026/11/27/',0);
meta.optB=await box(()=>{const e=[...document.querySelectorAll('button')].find(b=>/Patna/.test(b.textContent));const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height];});
await p.screenshot({path:'s/quiz0.png'});
await p.evaluate(()=>[...document.querySelectorAll('button')].find(b=>/Patna/.test(b.textContent)).click()); await sleep(500);
await p.screenshot({path:'s/quiz1.png'});
// mock test
await go('/mock-test/',0);
meta.start=await box(()=>{const e=[...document.querySelectorAll('button')].find(b=>/Start the test/.test(b.textContent));e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height];});
await sleep(300); await p.screenshot({path:'s/mock0.png'});
await p.evaluate(()=>[...document.querySelectorAll('button')].find(b=>/Start the test/.test(b.textContent)).click());
await sleep(300); await p.evaluate(()=>scrollTo(0,0));
for(let i=0;i<4;i++){ await p.screenshot({path:`s/mock_t${i}.png`}); await sleep(1000);} 
// revise + progress (seeded)
await go('/revise/',1); await p.screenshot({path:'s/revise.png'});
await go('/progress/',1); meta.streak=await box(textBox,'^Streak'); await p.screenshot({path:'s/progress.png'});
// GK
await go('/gk/important-days/',0); await full('days');
await go('/gk/who-is-who/',0); await p.screenshot({path:'s/who.png'});
fs.writeFileSync('s/meta.json',JSON.stringify(meta));
console.log(JSON.stringify(meta));
await b.close();
