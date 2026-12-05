import {chromium} from '@playwright/test';import fs from 'node:fs';
process.env.PW_TEST_SCREENSHOT_NO_FONTS_READY='1';
const browser=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:1000,height:1000}});const errors=[];page.on('pageerror',e=>{errors.push(e.message);console.log('ERROR',e.message);});page.on('requestfailed',r=>console.log('FAILED',r.url(),r.failure()?.errorText));
const base='https://ut-tomo.github.io/cube-model-demos/';const out='public-results';fs.mkdirSync(out,{recursive:true});const rows=[];
try{for(const kind of ['deepcubea','alphacube']){
 await page.goto(`${base}${kind}/`,{waitUntil:'domcontentloaded'});await page.evaluate(async()=>await document.querySelector('twisty-player').experimentalCurrentThreeJSPuzzleObject());
 for(const size of [3,2]){
 await page.locator(`[data-size="${size}"]`).click();await page.locator('#turns button').getByText('R',{exact:true}).click().catch(async()=>await page.locator('#turns button').filter({hasText:/^R$/}).click());
 if(!((await page.locator('#history').textContent()).includes('R')))throw Error('Move button failed');
 await page.locator('#reset').click();await page.locator('#moves').fill('R U F');await page.locator('#form button').click();await page.locator('#solve').click();
 await page.locator('#status').filter({hasText:/moves ·/}).waitFor({timeout:240000});const status=await page.locator('#status').innerText();console.log(kind,size,status);
 await page.locator('#play').click();await page.waitForFunction(()=>{const t=document.querySelector('#counter').textContent.split('/').map(Number);return t[0]===t[1];},{},{timeout:30000});
 const solved=await page.evaluate(async()=>(await document.querySelector('twisty-player').experimentalModel.currentPattern.get()).experimentalIsSolved({ignorePuzzleOrientation:true,ignoreCenterOrientation:true}));if(!solved)throw Error('Public replay did not solve cube');
 await page.screenshot({path:`${out}/${kind}-${size}.png`,fullPage:true});rows.push({kind,size,status,solved});
 }
}
await page.setViewportSize({width:390,height:844});await page.screenshot({path:`${out}/mobile.png`,fullPage:true});if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Overflow');
if(errors.length)throw Error('Page errors');fs.writeFileSync(`${out}/passed.json`,JSON.stringify({base,rows,errors},null,2));console.log('PUBLIC PASS');
}finally{await page.screenshot({path:`${out}/last-screen.png`,fullPage:true,timeout:5000}).catch(()=>{});await browser.close();}
