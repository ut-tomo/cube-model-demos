const worker=new Worker(new URL('./solver-worker.js',import.meta.url),{type:'module'});
let serial=0;const pending=new Map();
worker.onmessage=({data})=>{const p=pending.get(data.id);if(!p)return;if(data.status){p.progress(data.status);return;}pending.delete(data.id);data.error?p.reject(Error(data.error)):p.resolve(data.result);};
worker.onerror=e=>{for(const p of pending.values())p.reject(Error(e.message||'Solver could not start. Please reload.'));pending.clear();};
export function solveCube(kind,size,moves,progress){return new Promise((resolve,reject)=>{const id=++serial;pending.set(id,{resolve,reject,progress});worker.postMessage({id,kind,size,moves});});}
