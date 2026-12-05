from pathlib import Path
import json,copy,numpy as np,torch,onnxruntime as ort
from torch import nn
from models2 import ROOT,checkpoint,permutations,Cube3
from full2 import full_model
from utils.nnet_utils import load_nnet
import alphacube
from alphacube.model import load_model
out=ROOT/'public/models';out.mkdir(exist_ok=True)
torch.set_num_threads(4)
class Policy(nn.Module):
 def __init__(self,m):super().__init__();self.layers=m.layers
 def forward(self,x):
  for layer in self.layers:x=layer(x)
  return x
manifest={}
for kind in ['deepcubea','alphacube']:
 for size in [2,3]:
  if size==2:
   data=torch.load(checkpoint(kind),map_location='cpu',weights_only=True)
   model=full_model(kind);model.load_state_dict(data['state_dict'])
  elif kind=='deepcubea':model=load_nnet(str(ROOT/'vendor/DeepCubeA/saved_models/cube3/current/model_state_dict.pt'),Cube3().get_nnet_model(),torch.device('cpu'))
  else:model=load_model('small',quantize=False)
  model=model.float().eval()
  if kind=='deepcubea':model.one_hot_depth=0;web=model
  else:web=Policy(model)
  web.eval();dim=6*size*size;example=torch.nn.functional.one_hot(torch.randint(6,(2,dim)),6).float().flatten(1)
  file=out/f'{kind}-{size}.onnx'
  torch.onnx.export(web,example,str(file),opset_version=17,input_names=['input'],output_names=['output'],dynamic_axes={'input':{0:'batch'},'output':{0:'batch'}},dynamo=False)
  sess=ort.InferenceSession(str(file),providers=['CPUExecutionProvider'])
  with torch.no_grad():expected=web(example).numpy()
  actual=sess.run(None,{'input':example.numpy()})[0]
  error=float(np.max(np.abs(expected-actual)));assert np.allclose(expected,actual,rtol=1e-3,atol=2e-4),(kind,size,error)
  names,p=permutations(size,kind=='alphacube')
  manifest[f'{kind}-{size}']=dict(file=file.name,dim=dim,names=names,perms=p.tolist(),max_abs_export_error=error,bytes=file.stat().st_size)
  print(kind,size,file.stat().st_size,error,flush=True)
(out/'manifest.json').write_text(json.dumps(manifest))
