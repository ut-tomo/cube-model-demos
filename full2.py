"""2x2 full-capacity adapters; upstream architectures with only input/output resized."""
from models2 import *
from utils.pytorch_models import ResnetModel
from alphacube.model import Model_v1
class Alpha2(Model_v1):
 def __init__(self):super().__init__(embed_dim=1024,num_hidden_layers=7,input_dim=144,output_dim=18)
 def forward(self,x):
  x=torch.nn.functional.one_hot(x.long(),6).flatten(1).float()
  for layer in self.layers:x=layer(x)
  return x

def full_model(kind):
 return ResnetModel(24,6,5000,1000,4,1,True) if kind=='deepcubea' else Alpha2()
