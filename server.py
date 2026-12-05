from pathlib import Path
import os,re,time,threading,sys
from concurrent.futures import ProcessPoolExecutor,TimeoutError
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
ROOT=Path(__file__).resolve().parent
app=FastAPI(docs_url=None,redoc_url=None)
lock=threading.Lock()
class Request(BaseModel):
 size:int=Field(ge=2,le=3)
 moves:list[str]=Field(max_length=500)
 budget:int=Field(default=1024,ge=64,le=4096)

def solve_job(kind,size,moves,budget):
 import numpy as np,torch
 from models2 import Cube2,Cube3,permutations,SmallNet,checkpoint
 torch.set_num_threads(4)
 if size==3 and kind=='alphacube':
  import alphacube
  if not hasattr(alphacube.solver,'model'): alphacube.load('small')
  from alphacube.env import Cube3 as AlphaEnv
  env=AlphaEnv(False);env.apply_scramble(' '.join(moves))
  if env.is_solved():return {'moves':[],'nodes':0,'checkpoint':'official-small'}
  # bounded upstream beam search, without wide moves
  from alphacube.search import beam_search
  result=beam_search(env,alphacube.solver.model,budget,max_depth=30)
  if not result:raise RuntimeError('探索予算内で解法が見つかりませんでした。')
  sol=result['solutions'][0].split()
  env.apply_scramble(' '.join(sol))
  assert env.is_solved(),'invalid AlphaCube solution'
  return {'moves':sol,'nodes':result['num_nodes'],'checkpoint':'official-small'}
 if size==3:
  from utils.nnet_utils import load_heuristic_fn
  from search_methods.astar import AStar,get_path
  env=Cube3();state=env.generate_goal_states(1)
  for move in moves:
   action=env.moves.index(move[0]+str(-1 if "'" in move else 1))
   for _ in range(2 if '2' in move else 1):state=env.next_state(state,action)[0]
  if not hasattr(solve_job,'deep_heur'):
   solve_job.deep_heur=load_heuristic_fn(str(ROOT/'vendor/DeepCubeA/saved_models/cube3/current'),torch.device('cpu'),False,env.get_nnet_model(),env,clip_zero=True,batch_size=4096)
  h=solve_job.deep_heur
  astar=AStar(state,env,h,[.2]);started=time.monotonic()
  while not astar.instances[0].goal_nodes:
   if time.monotonic()-started>75 or astar.instances[0].num_nodes_generated>3000000:raise RuntimeError('探索予算内で解法が見つかりませんでした。')
   astar.step(h,min(budget,2048))
  _,actions,_=get_path(astar.instances[0].goal_nodes[0])
  checked=state
  for action in actions:checked=env.next_state(checked,action)[0]
  assert env.is_solved(checked)[0]
  sol=[env.moves[a][0]+("'" if env.moves[a].endswith('-1') else '') for a in actions]
  return {'moves':sol,'nodes':astar.instances[0].num_nodes_generated,'checkpoint':'official-cube3'}
 # 2x2 pilot adapters: never silently substitute a classical solver or undo history.
 import heapq
 path=checkpoint(kind)
 if not path.exists():raise RuntimeError('2×2×2専用モデルを学習中です。')
 data=torch.load(path,map_location='cpu',weights_only=True)
 names,p=permutations(2,kind=='alphacube');goal=np.arange(24,dtype=np.uint8)//4
 state=goal.copy()
 for m in moves:state=state[p[names.index(m)]] if m in names else state[p[names.index(m[0])]][p[names.index(m[0])]]
 if np.array_equal(state,goal):return {'moves':[],'nodes':0,'checkpoint':f'{data.get("architecture","pilot")}-{data["steps"]}'}
 from full2 import full_model
 model=full_model(kind) if data.get('architecture')=='full-v1' else SmallNet(len(names) if kind=='alphacube' else 1)
 model.load_state_dict(data['state_dict']);model.eval()
 started=time.monotonic();nodes=0
 with torch.inference_mode():
  if kind=='alphacube':
   states=state[None];paths=[[]];scores=np.zeros(1);seen=set()
   inverse=np.array([names.index(m[0]+('' if "'" in m else "'")) if '2' not in m else i for i,m in enumerate(names)])
   for depth in range(25):
    logits=model(torch.tensor(states.astype(np.int64))).log_softmax(-1).numpy()[:,inverse]
    scores_new=(scores[:,None]+logits).flatten()
    indices=np.argsort(-scores_new)[:budget*3]
    next_states=[];next_paths=[];next_scores=[]
    for idx in indices:
     parent,act=divmod(int(idx),len(names));s=states[parent][p[act]];nodes+=1
     newpath=paths[parent]+[names[act]]
     if np.array_equal(s,goal):
      sol=newpath;break
     key=s.tobytes()
     if key in seen:continue
     seen.add(key);next_states.append(s);next_paths.append(newpath);next_scores.append(scores_new[idx])
     if len(next_states)>=budget:break
    else:sol=None
    if sol is not None:break
    if not next_states or time.monotonic()-started>50:raise RuntimeError('2×2×2の試行モデルは探索予算内に解けませんでした。')
    states=np.array(next_states);paths=next_paths;scores=np.array(next_scores)
   else:raise RuntimeError('2×2×2の試行モデルは探索予算内に解けませんでした。')
  else:
   queue=[(0,0,0,state,[])];seen={state.tobytes():0};serial=0;sol=None
   while queue:
    batch=[heapq.heappop(queue) for _ in range(min(64,len(queue)))];children=[];metadata=[]
    for _,_,g,s,pathmoves in batch:
     if np.array_equal(s,goal):sol=pathmoves;break
     for act,name in enumerate(names):
      child=s[p[act]];key=child.tobytes();ng=g+1
      if seen.get(key,999)<=ng:continue
      seen[key]=ng;children.append(child);metadata.append((ng,pathmoves+[name]))
    if sol is not None:break
    if children:
     h=model(torch.tensor(np.array(children,dtype=np.int64))).flatten().clamp(min=0).numpy()
     for child,(g,pathmoves),v in zip(children,metadata,h):
      serial+=1;heapq.heappush(queue,(.8*g+float(v),serial,g,child,pathmoves))
     nodes+=len(children)
    if nodes>250000 or time.monotonic()-started>50:raise RuntimeError('2×2×2の試行モデルは探索予算内に解けませんでした。')
   if sol is None:raise RuntimeError('解法が見つかりませんでした。')
  check=state.copy()
  for m in sol:check=check[p[names.index(m)]]
  assert np.array_equal(check,goal),'invalid 2x2 solution'
 return {'moves':sol,'nodes':nodes,'checkpoint':f'{data.get("architecture","pilot")}-{data["steps"]}'}

pool=None
@app.on_event('startup')
def startup():
 global pool
 pool=ProcessPoolExecutor(max_workers=1)
@app.on_event('shutdown')
def shutdown():
 if pool:pool.shutdown(wait=False,cancel_futures=True)
@app.get('/api/status')
def status():
 return {'two':{k:(ROOT/'models'/f'{k}-2.pt').exists() for k in ['deepcubea','alphacube']}}
@app.post('/api/{kind}/solve')
def solve(kind:str,body:Request):
 if kind not in ['deepcubea','alphacube']:raise HTTPException(404)
 if any(not re.fullmatch(r"[UDLRBF](?:'|2)?",m) for m in body.moves):raise HTTPException(400,'U D L R B F と逆回転・180度回転だけを入力してください。')
 if not lock.acquire(False):raise HTTPException(429,'別の解法を計算中です。少し待ってください。')
 started=time.monotonic()
 try:
  result=pool.submit(solve_job,kind,body.size,body.moves,body.budget).result(timeout=100)
  return {**result,'seconds':round(time.monotonic()-started,3)}
 except TimeoutError:
  # Replace the timed-out process; do not leave an unbounded request running.
  for p in pool._processes.values():p.terminate()
  pool.shutdown(wait=False,cancel_futures=True)
  globals()['pool']=ProcessPoolExecutor(max_workers=1)
  raise HTTPException(504,'計算時間の上限に達しました。')
 except Exception as e:raise HTTPException(422,str(e))
 finally:lock.release()
@app.get('/')
def index():return FileResponse(ROOT/'docs/index.html')
@app.get('/{kind}/')
def page(kind:str):
 if kind not in ['deepcubea','alphacube']:raise HTTPException(404)
 return FileResponse(ROOT/'docs/index.html')
app.mount('/assets',StaticFiles(directory=ROOT/'docs/assets',check_dir=False),name='assets')

app.mount('/cube-model-demos',StaticFiles(directory=ROOT/'docs',html=True),name='browser-site')
