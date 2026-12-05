import argparse,copy,json,time,os
from pathlib import Path
import numpy as np,torch
from full2 import full_model
from models2 import permutations,ROOT
ap=argparse.ArgumentParser();ap.add_argument('--steps',type=int,default=20000);ap.add_argument('--kind',choices=['deepcubea','alphacube','both'],default='both');ap.add_argument('--benchmark',action='store_true');ap.add_argument('--seed',type=int,default=20261205);args=ap.parse_args()
torch.set_num_threads(4);device='mps' if torch.backends.mps.is_available() else 'cpu'
output=ROOT/'models/full-v1';output.mkdir(parents=True,exist_ok=True)
for kind in (['deepcubea','alphacube'] if args.kind=='both' else [args.kind]):
 torch.manual_seed(args.seed);np.random.seed(args.seed)
 names,perms=permutations(2,kind=='alphacube');p=torch.tensor(perms,device=device)
 goal=torch.arange(24,device=device)//4;batch=512
 model=full_model(kind).to(device)
 if kind=='deepcubea':
  torch.nn.init.zeros_(model.fc_out.weight);torch.nn.init.zeros_(model.fc_out.bias)
 target=copy.deepcopy(model).eval() if kind=='deepcubea' else None
 opt=torch.optim.Adam(model.parameters(),lr=.001)
 records=[];started=time.perf_counter();train_started=None
 for step in range(args.steps):
  maxdepth=14 if args.benchmark else min(14,2+step//1000)
  depths=torch.randint(0,maxdepth+1,(batch,),device=device);states=goal[None].repeat(batch,1);last=torch.zeros(batch,device=device,dtype=torch.long)
  for d in range(maxdepth):
   acts=torch.randint(len(names),(batch,),device=device);active=depths>d
   states=torch.where(active[:,None],states.gather(1,p[acts]),states);last=torch.where(active,acts,last)
  model.train()
  if kind=='alphacube':
   mask=depths>0;logits=model(states);loss=torch.nn.functional.cross_entropy(logits[mask],last[mask])
  else:
   with torch.no_grad():
    children=states[:,p].reshape(-1,24)
    v=torch.cat([target(c).flatten() for c in children.split(2048)]).reshape(batch,len(names)).clamp(min=0)
    v[(children==goal).all(1).reshape(batch,len(names))]=0
    y=1+v.min(1).values;y[(states==goal).all(1)]=0
   loss=torch.nn.functional.mse_loss(model(states).flatten(),y)
  opt.zero_grad();loss.backward();opt.step()
  if target is not None and (step+1)%200==0:target.load_state_dict(model.state_dict())
  if step==9:
   if device=='mps':torch.mps.synchronize()
   train_started=time.perf_counter()
  if (step+1)%50==0 or step==args.steps-1:
   if device=='mps':torch.mps.synchronize()
   now=time.perf_counter();elapsed=now-started;rate=(step+1-10)/(now-train_started) if train_started else 0
   record=dict(kind=kind,step=step+1,loss=float(loss.item()),seconds=elapsed,steps_per_second=rate,max_depth=maxdepth,batch=batch,parameters=sum(t.numel() for t in model.parameters()),seed=args.seed)
   records.append(record);print(json.dumps(record),flush=True)
   (output/f'{kind}-progress.json').write_text(json.dumps(record,indent=2))
  if not args.benchmark and ((step+1)%1000==0 or step==args.steps-1):
   model.eval();path=output/f'{kind}-2.pt';tmp=path.with_suffix('.tmp')
   torch.save(dict(state_dict={k:v.detach().cpu() for k,v in model.state_dict().items()},steps=step+1,seed=args.seed,kind=kind,architecture='full-v1',adaptation=True),tmp);tmp.replace(path)
  if not args.benchmark and (step+1)%5000==0:
   for group in opt.param_groups:group['lr']*=.6
 (output/f'{kind}-'+('benchmark' if args.benchmark else 'training')+'.json') if False else None
 (output/f'{kind}-{"benchmark" if args.benchmark else "training"}.json').write_text(json.dumps(records,indent=2))
 del model,target,opt
 if device=='mps':torch.mps.empty_cache()
