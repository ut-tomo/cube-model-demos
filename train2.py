"""Small reproducible pilot: AVI (DeepCubeA-style), inverse scramble policy (AlphaCube-style)."""
import copy,json,time,torch,numpy as np
from models2 import SmallNet,permutations,checkpoint
from pathlib import Path

def train(kind,steps=1800):
 torch.manual_seed(20261205);np.random.seed(20261205);torch.set_num_threads(4)
 device='mps' if torch.backends.mps.is_available() else 'cpu'
 names,p=permutations(2,kind=='alphacube'); p=torch.tensor(p,device=device)
 goal=torch.arange(24,device=device)//4
 model=SmallNet(len(names) if kind=='alphacube' else 1).to(device)
 if kind=='deepcubea':
  torch.nn.init.zeros_(model.layers[-1].weight);torch.nn.init.zeros_(model.layers[-1].bias)
 target=copy.deepcopy(model).eval();opt=torch.optim.Adam(model.parameters(),lr=.001)
 started=time.time();batch=1024
 for step in range(steps):
  maxdepth=min(14,2+step//120);depths=torch.randint(0,maxdepth+1,(batch,),device=device)
  states=goal[None].repeat(batch,1);last=torch.zeros(batch,device=device,dtype=torch.long)
  for d in range(maxdepth):
   acts=torch.randint(len(names),(batch,),device=device)
   active=depths>d
   moved=states.gather(1,p[acts]);states=torch.where(active[:,None],moved,states);last=torch.where(active,acts,last)
  if kind=='alphacube':
   # predict LAST scramble action; inference maps it to its inverse (upstream convention).
   logits=model(states);mask=depths>0
   loss=torch.nn.functional.cross_entropy(logits[mask],last[mask])
  else:
   with torch.no_grad():
    children=states[:,p].reshape(-1,24)
    values=target(children).reshape(batch,len(names)).clamp(min=0)
    solved_child=(children==goal).all(1).reshape(batch,len(names))
    values[solved_child]=0
    y=1+values.min(1).values;y[(states==goal).all(1)]=0
   loss=torch.nn.functional.mse_loss(model(states).flatten(),y)
  opt.zero_grad();loss.backward();opt.step()
  if kind=='deepcubea' and (step+1)%50==0: target.load_state_dict(model.state_dict())
  if (step+1)%100==0:
   print(kind,step+1,'loss',round(loss.item(),4),'seconds',round(time.time()-started),flush=True)
  if (step+1)%300==0 or step==steps-1:
   path=checkpoint(kind);path.parent.mkdir(exist_ok=True)
   tmp=path.with_suffix('.tmp');torch.save({'state_dict':{k:v.cpu() for k,v in model.state_dict().items()},'steps':step+1,'seed':20261205,'kind':kind,'adaptation':True},tmp);tmp.replace(path)
train('deepcubea');train('alphacube')
