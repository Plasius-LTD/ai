"""Forward-free rotary layout candidate; original affine INT4 model maths."""
import argparse,json
import export_quantized as q

def rotary_layout(heads):
 import numpy as np
 if type(heads)is not int or not 1<=heads<=256:raise ValueError('Invalid complete rotary head count')
 rotation=np.concatenate([np.arange(h*64+32,h*64+64).tolist()+np.arange(h*64,h*64+32).tolist() for h in range(heads)])
 return rotation,np.tile(np.arange(64),heads),np.tile(np.r_[-np.ones(32),np.ones(32)],heads).astype(np.float32)

class GroupedRotaryGraph(q.QuantizedGraph):
 def project_rope(self,value,heads,cosine,sine):
  rotate,expand,signs=rotary_layout(heads)
  # Gather rearranges complete data vectors; no semantic/position information changes.
  rotated=self.op('Mul',[self.op('Gather',[value,self.const(rotate)],axis=1),self.const(signs,signs.dtype)])
  columns=self.const(expand)
  c=self.op('Gather',[cosine,columns],axis=1);s=self.op('Gather',[sine,columns],axis=1)
  return self.op('Add',[self.op('Mul',[value,c]),self.op('Mul',[rotated,s])])

def export(base,checkpoint,output):return q.export(base,checkpoint,output,graph_type=GroupedRotaryGraph)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for f in ['base','checkpoint','output']:p.add_argument('--'+f,required=True)
 a=p.parse_args();print(json.dumps(export(a.base,a.checkpoint,a.output)))
if __name__=='__main__':main()
