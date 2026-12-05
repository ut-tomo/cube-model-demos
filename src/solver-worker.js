import * as ort from 'onnxruntime-web/wasm';
ort.env.wasm.numThreads=1;
ort.env.wasm.wasmPaths=new URL(`${import.meta.env.BASE_URL}ort/`,self.location.origin).href;
let manifest, session, loadedKey;
const keyOf=s=>String.fromCharCode(...s);
const equal=(s,g)=>s.every((v,i)=>v===g[i]);
const move=(s,p)=>Uint8Array.from(p,i=>s[i]);
class Heap{
 constructor(){this.a=[];this.serial=0;}
 push(node){node.serial=this.serial++;let a=this.a,i=a.length;a.push(node);while(i){const p=(i-1)>>1;if(this.less(a[p],node))break;a[i]=a[p];i=p;}a[i]=node;}
 less(a,b){return a.cost<b.cost||(a.cost===b.cost&&a.serial<b.serial);}
 pop(){const a=this.a,top=a[0],end=a.pop();if(a.length){let i=0;while(i*2+1<a.length){let j=i*2+1;if(j+1<a.length&&this.less(a[j+1],a[j]))j++;if(this.less(end,a[j]))break;a[i]=a[j];i=j;}a[i]=end;}return top;}
 get length(){return this.a.length;}
}
async function predict(states,dim){
 const result=[];for(let offset=0;offset<states.length;offset+=1024){const batch=states.slice(offset,offset+1024);const input=new Float32Array(batch.length*dim*6);batch.forEach((s,i)=>s.forEach((c,j)=>{input[i*dim*6+j*6+c]=1;}));const out=await session.run({input:new ort.Tensor('float32',input,[batch.length,dim*6])});result.push(...out.output.data);out.output.dispose();}return result;
}
async function search(kind,size,history,id){
 const key=`${kind}-${size}`;
 if(!manifest){const r=await fetch(new URL(`${import.meta.env.BASE_URL}models/manifest.json`,self.location.origin));if(!r.ok)throw Error('Model manifest could not be loaded.');manifest=await r.json();}
 const cfg=manifest[key],goal=Uint8Array.from({length:cfg.dim},(_,i)=>Math.floor(i/(size*size)));
 let state=goal.slice();for(const m of history){let index=cfg.names.indexOf(m);if(index>=0)state=move(state,cfg.perms[index]);else if(m.endsWith('2')){index=cfg.names.indexOf(m[0]);state=move(move(state,cfg.perms[index]),cfg.perms[index]);}else throw Error('Unsupported move');}
 if(equal(state,goal))return {moves:[],nodes:0,seconds:0};
 if(loadedKey!==key){self.postMessage({id,status:`Loading model (${Math.round(cfg.bytes/1e6)} MB)…`});if(session)await session.release();session=await ort.InferenceSession.create(new URL(`${import.meta.env.BASE_URL}models/${cfg.file}`,self.location.origin).href,{executionProviders:['wasm'],graphOptimizationLevel:'all'});loadedKey=key;}
 const start=performance.now();let nodes=0,solution;
 const progress=()=>{if(performance.now()-start>120000)throw Error('Search time limit reached. Try a new shuffle.');self.postMessage({id,status:`Solving… ${nodes.toLocaleString()} nodes`});};
 if(kind==='deepcubea'){
  const heap=new Heap();heap.push({s:state,path:[],cost:0});const seen=new Map([[keyOf(state),0]]),batchSize=size===2?64:96,weight=size===2?.8:.1;
  outer:while(heap.length){
   const batch=[];for(let i=0,n=Math.min(batchSize,heap.length);i<n;i++)batch.push(heap.pop());
   const children=[];for(const node of batch){
    if(equal(node.s,goal)){solution=node.path;break outer;}
    for(let a=0;a<cfg.names.length;a++){
     const s=move(node.s,cfg.perms[a]),g=node.path.length+1,k=keyOf(s);
     if((seen.get(k)??Infinity)<=g)continue;
     seen.set(k,g);const path=[...node.path,a];nodes++;
     if(equal(s,goal)){solution=path;break outer;}
     children.push({s,path});
    }
   }
   if(children.length){const values=await predict(children.map(c=>c.s),cfg.dim);children.forEach((c,i)=>heap.push({...c,cost:weight*c.path.length+Math.max(0,values[i])}));}
   if(nodes>600000)throw Error('Search budget reached. Try a new shuffle.');progress();
  }
 }else{
  let states=[state],paths=[[]],scores=[0];const seen=new Set([keyOf(state)]),width=1024;
  const inverse=cfg.names.map((m,i)=>m.endsWith('2')?i:cfg.names.indexOf(m[0]+(m.endsWith("'")?'':"'")));
  outer:for(let depth=0;depth<35;depth++){
   const logits=await predict(states,cfg.dim),candidates=[];
   for(let i=0;i<states.length;i++){
    const row=logits.slice(i*18,i*18+18),max=Math.max(...row),z=max+Math.log(row.reduce((sum,x)=>sum+Math.exp(x-max),0));
    for(let a=0;a<18;a++)candidates.push({parent:i,act:a,score:scores[i]+row[inverse[a]]-z});
   }
   candidates.sort((a,b)=>b.score-a.score);const next=[],nextPaths=[],nextScores=[];
   for(const c of candidates){const s=move(states[c.parent],cfg.perms[c.act]);nodes++;const path=[...paths[c.parent],c.act];if(equal(s,goal)){solution=path;break outer;}const k=keyOf(s);if(seen.has(k))continue;seen.add(k);next.push(s);nextPaths.push(path);nextScores.push(c.score);if(next.length>=width)break;}
   if(!next.length)break;states=next;paths=nextPaths;scores=nextScores;progress();
  }
 }
 if(!solution)throw Error('No solution within the search budget. Try a new shuffle.');
 let checked=state.slice();for(const a of solution)checked=move(checked,cfg.perms[a]);if(!equal(checked,goal))throw Error('Solution verification failed.');
 return {moves:solution.map(a=>cfg.names[a]),nodes,seconds:(performance.now()-start)/1000,checkpoint:size===2?'full-v1-20000':'official'};
}
self.onmessage=async({data})=>{try{const result=await search(data.kind,data.size,data.moves,data.id);self.postMessage({id:data.id,result});}catch(e){self.postMessage({id:data.id,error:e.message});}};
