import { solveCube } from './client-solver.js';
import { TwistyPlayer } from 'cubing/twisty';
import './style.css';
const $=s=>document.querySelector(s);
const kind=location.pathname.includes('alphacube')?'alphacube':'deepcubea';
$('#title').textContent=kind==='alphacube'?'AlphaCube':'DeepCubeA';document.title=$('#title').textContent;
$('#other').textContent=kind==='alphacube'?'DeepCubeA':'AlphaCube';$('#other').href=kind==='alphacube'?`${import.meta.env.BASE_URL}deepcubea/`:`${import.meta.env.BASE_URL}alphacube/`;
let size=3, history=[], solution=[],cursor=0,version=0,busy=false,playing=false,animating=false;
const player=new TwistyPlayer({puzzle:'3x3x3',alg:'',background:'none',controlPanel:'none',visualization:'PG3D',hintFacelets:'floating',cameraLatitude:27,cameraLongitude:30,tempoScale:2});
$('#cube').append(player);
function sync(){player.pause();player.experimentalSetupAlg=history.join(' ');player.alg='';$('#history').textContent=history.join(' ')||'Solved';}
function invalidate(){version++;playing=false;solution=[];cursor=0;$('#playback').hidden=true;$('#solution').textContent='';$('#status').textContent='Ready';$('#play').textContent='▶ Play';}
function add(moves){invalidate();history.push(...moves);sync();}
for(const f of 'URFDLB'){
 const group=document.createElement('div');
 for(const suffix of ['',"'",'2']){const b=document.createElement('button');b.textContent=f+suffix;b.onclick=()=>add([f+suffix]);group.append(b);}
 $('#turns').append(group);
}
document.querySelectorAll('[data-size]').forEach(b=>b.onclick=()=>{size=Number(b.dataset.size);invalidate();history=[];player.puzzle=`${size}x${size}x${size}`;document.querySelectorAll('[data-size]').forEach(x=>x.classList.toggle('selected',x===b));sync();checkStatus();});
$('#reset').onclick=()=>{invalidate();history=[];sync();};
$('#shuffle').onclick=()=>{const count=Math.max(1,Math.min(50,Number($('#length').value)||20));let seq=[],prev='';for(let i=0;i<count;i++){let f;do{f='URFDLB'[crypto.getRandomValues(new Uint32Array(1))[0]%6];}while(f===prev);prev=f;seq.push(f+['',"'",'2'][crypto.getRandomValues(new Uint32Array(1))[0]%3]);}invalidate();history=seq;sync();};
$('#form').onsubmit=e=>{e.preventDefault();const moves=$('#moves').value.trim().split(/\s+/).filter(Boolean);if(!moves.every(x=>/^[UDLRBF]('|2)?$/.test(x))){$('#status').textContent="Use U D L R B F, ' or 2 (e.g. R U R' U').";return;}add(moves);$('#moves').value='';};
$('#copy').onclick=async()=>{try{await navigator.clipboard.writeText(history.join(' '));$('#status').textContent='Scramble copied';}catch{$('#status').textContent='Copy: '+history.join(' ');}};
function counter(){$('#counter').textContent=`${cursor} / ${solution.length}`;$('#step').disabled=cursor>=solution.length||animating||playing;$('#play').disabled=cursor>=solution.length;}
async function next(){
 if(animating||cursor>=solution.length)return;
 animating=true;const token=version;counter();
 try{
  const move=solution[cursor];player.pause();player.experimentalSetupAlg=history.join(' ');player.alg=move;
  const range=await player.experimentalModel.timeRange.get();
  if(token!==version)return;
  player.jumpToStart();player.play();
  await new Promise(r=>setTimeout(r,Math.min(2000,(range.end-range.start)/2+70)));
  if(token!==version)return;
  player.pause();player.jumpToEnd();
  await player.experimentalModel.currentPattern.get();
  history.push(move);cursor++;$('#history').textContent=history.join(' ');
 }finally{animating=false;counter();}
}
$('#step').onclick=()=>next();
$('#play').onclick=async()=>{if(playing){playing=false;$('#play').textContent='▶ Play';return;}playing=true;$('#play').textContent='Ⅱ Pause';const token=version;$('#step').disabled=true;while(playing&&token===version&&cursor<solution.length){await next();}playing=false;$('#play').textContent='▶ Play';counter();};
$('#solve').onclick=async()=>{if(busy)return;playing=false;const token=++version;const snapshot=[...history];busy=true;$('#solve').disabled=true;$('#status').textContent='Solving…';$('#playback').hidden=true;$('#solution').textContent='';try{const data=await solveCube(kind,size,snapshot,status=>{if(token===version)$('#status').textContent=status;});if(token!==version)return;solution=data.moves;cursor=0;$('#solution').textContent=solution.join(' ');$('#status').textContent=solution.length?`${solution.length} moves · ${data.seconds.toFixed(2)} s${size===2?(data.checkpoint.startsWith('pilot')?' · 2×2 pilot':' · 2×2 trained'):''}`:'Already solved';$('#playback').hidden=!solution.length;counter();}catch(e){if(token===version)$('#status').textContent=e.message;}finally{busy=false;$('#solve').disabled=false;}};
function checkStatus(){if(size===2)$('#status').textContent='Ready';}
sync();checkStatus();
