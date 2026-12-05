"""Explicit 2x2 adaptations; NOT the authors' published 3x3 checkpoints."""
from pathlib import Path
import sys, numpy as np, torch
from torch import nn
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor/DeepCubeA'))
# Compatibility for the upstream environment on NumPy >=1.24.
if 'float' not in np.__dict__: np.float=float
from environments.cube3 import Cube3, Cube3State
# NumPy 2.4 removed ndarray.tostring; preserve upstream hash semantics.
Cube3State.__hash__ = lambda self: hash(self.colors.tobytes())
class Cube2(Cube3):
 def __init__(self):
  self.dtype=np.uint8; self.fixed_actions=True; self.cube_len=2
  self.goal_colors=np.arange(24,dtype=np.uint8)
  self._get_adj(); self.rotate_idxs_new,self.rotate_idxs_old=self._compute_rotation_idxs(2,self.moves)

def permutations(n=2, half=False):
 env=Cube2() if n==2 else Cube3()
 names=[]; perms=[]
 for f in 'UDLRBF':
  for suf,sign in [('',1),("'",-1)]+([('2',1)] if half else []):
   p=np.arange(n*n*6)
   p[env.rotate_idxs_new[f+str(sign)]]=np.arange(n*n*6)[env.rotate_idxs_old[f+str(sign)]]
   if suf=='2': p=p[p]
   names.append(f+suf);perms.append(p)
 return names,np.array(perms)

class SmallNet(nn.Module):
 def __init__(self,out):
  super().__init__();self.layers=nn.Sequential(nn.Linear(144,256),nn.ReLU(),nn.Linear(256,256),nn.ReLU(),nn.Linear(256,128),nn.ReLU(),nn.Linear(128,out))
 def forward(self,x):
  return self.layers(torch.nn.functional.one_hot(x.long(),6).float().flatten(1))

def checkpoint(kind):
 import os,json
 full=ROOT/'models/full-v1'/f'{kind}-2.pt'
 promoted=ROOT/'models/full-v1/promoted.json'
 if full.exists() and (os.environ.get('CUBE_USE_FULL')=='1' or (promoted.exists() and kind in json.loads(promoted.read_text()))): return full
 return ROOT/'models'/f'{kind}-2.pt' 
