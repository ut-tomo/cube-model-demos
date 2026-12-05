import {chromium} from '@playwright/test';
import fs from 'node:fs';
const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{}),args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
const page=await browser.newPage({viewport:{width:1000,height:1000}});const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',msg=>{if(msg.type()==='error')console.log('console',msg.text());});
const base=process.env.SITE_URL||'http://127.0.0.1:4173/cube-model-demos/';
const out=process.env.OUTPUT_DIR||'browser-results';fs.mkdirSync(out,{recursive:true});
try{
for(const kind of ['deepcubea','alphacube']){
 await page.goto(`${base}${kind}/`);await page.locator('twisty-player').waitFor();
 await page.locator('twisty-player canvas').waitFor({timeout:60000});
 for(const size of [3,2]){
  await page.locator(`[data-size="${size}"]`).click();
  await page.locator('#moves').fill('R U F');await page.locator('#form button').click();
  await page.locator('#solve').click();await page.locator('#status').filter({hasText:/moves ·/}).waitFor({timeout:240000});
  console.log(kind,size,await page.locator('#status').innerText(),await page.locator('#solution').innerText());
  await page.screenshot({path:`${out}/${kind}-${size}.png`,fullPage:true});
  await page.locator('#step').click();await page.waitForTimeout(700);
  if((await page.locator('#counter').innerText()).split('/')[0].trim()!=='1')throw Error('Next step failed');
  await page.locator('#play').click();
  await page.waitForFunction(()=>{const t=document.querySelector('#counter').textContent.split('/').map(Number);return t[0]===t[1];},{},{timeout:30000});
  await page.waitForTimeout(700);
  const solved=await page.evaluate(async()=>{const p=await document.querySelector('twisty-player').experimentalModel.currentPattern.get();return p.experimentalIsSolved({ignorePuzzleOrientation:true,ignoreCenterOrientation:true});});
  if(!solved)throw Error('Rendered cube is not solved');
  await page.locator('#length').fill('20');await page.locator('#shuffle').click();
  await page.locator('#solve').click();await page.locator('#status').filter({hasText:/moves ·/}).waitFor({timeout:240000});
  console.log('random20',kind,size,await page.locator('#status').innerText());
  await page.locator('#play').click();await page.waitForFunction(()=>{const t=document.querySelector('#counter').textContent.split('/').map(Number);return t[0]===t[1];},{},{timeout:60000});await page.waitForTimeout(700);
  if(!await page.evaluate(async()=>(await document.querySelector('twisty-player').experimentalModel.currentPattern.get()).experimentalIsSolved({ignorePuzzleOrientation:true,ignoreCenterOrientation:true})))throw Error('Random solved playback failed');
  await page.screenshot({path:`${out}/${kind}-${size}-solved.png`,fullPage:true});
  await page.locator('#moves').fill('BAD');await page.locator('#form button').click();if(!(await page.locator('#status').innerText()).includes('Use U'))throw Error('Invalid notation accepted');
 }
}
await page.setViewportSize({width:390,height:844});await page.screenshot({path:`out/mobile.png`.replace('out/',`${out}/`),fullPage:true});
if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Mobile horizontal overflow');
console.log('page errors',errors);if(errors.length)throw Error('Browser errors');fs.writeFileSync(`${out}/passed.json`,JSON.stringify({base,tests:'2 models × 2 sizes: model load, manual turns, solve, next, playback, random20, independent rendered-state solved check, invalid input, mobile',errors},null,2));
}finally{await page.screenshot({path:`${out}/last-screen.png`,fullPage:true});await browser.close();}
