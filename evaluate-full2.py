"""Held-out evaluation & promotion; incomplete/failed models never replace pilots."""
import os,json,random,time
os.environ['CUBE_USE_FULL']='1'
from server import solve_job
from models2 import ROOT
random.seed(918273)
cases=[]
for i in range(50):
 seq=[]
 for j in range(20):
  f=random.choice([f for f in 'UDLRBF' if not seq or f!=seq[-1][0]])
  seq.append(f+random.choice(['',"'",'2']))
 cases.append(seq)
folder=ROOT/'models/full-v1';(folder/'heldout.json').write_text(json.dumps(cases,indent=2))
report={};promoted=[]
for kind in ['deepcubea','alphacube']:
 results=[]
 for i,moves in enumerate(cases):
  t=time.monotonic()
  try:r=solve_job(kind,2,moves,1024);row=dict(index=i,ok=True,scramble=moves,result=r,seconds=time.monotonic()-t)
  except Exception as e:row=dict(index=i,ok=False,scramble=moves,error=str(e),seconds=time.monotonic()-t)
  results.append(row);print(json.dumps({'kind':kind,**row}),flush=True)
  (folder/f'{kind}-evaluation.json').write_text(json.dumps(results,indent=2))
 report[kind]=dict(solved=sum(r['ok'] for r in results),total=len(results),seconds=sum(r['seconds'] for r in results))
 if report[kind]['solved']==len(results):promoted.append(kind)
(folder/'summary.json').write_text(json.dumps(report,indent=2))
# First independently check ALL returned algorithms using the UI's engine.
import subprocess
subprocess.run(['node','verify-independent.mjs'],check=True,cwd=ROOT)
(folder/'promoted.json').write_text(json.dumps(promoted))
print('SUMMARY',json.dumps(report),flush=True)
