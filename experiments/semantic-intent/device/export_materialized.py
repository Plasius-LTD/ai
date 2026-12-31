"""Separate packed-download affine graph; no model/session execution."""
import argparse,json
import export_quantized as q
import export_portable as portable
class MaterializedGraph(q.QuantizedGraph):
 def linear(self,x,weight,bias=None):
  import numpy as np
  if not isinstance(weight,q.PackedMatrix):return super().linear(x,weight,bias)
  m=weight
  data=self.external(self.name(),m.bytes(),self.onnx.TensorProto.UINT4,[m.n,m.k])
  scales=super().weight(self.name(),m.scales)
  dense=self.op('DequantizeLinear',[data,scales],axis=1,block_size=64)
  affine=self.op('Gather',[super().weight(self.name(),m.biases),self.const(np.arange(m.k)//64)],axis=1)
  matrix=self.op('Transpose',[self.op('Add',[dense,affine])],perm=[1,0])
  y=self.op('MatMul',[x,matrix])
  if m.a is not None:
   update=self.op('MatMul',[self.op('MatMul',[x,super().weight(self.name(),m.a)]),super().weight(self.name(),m.b)])
   y=self.op('Add',[y,self.op('Mul',[update,self.const(20.,np.float32)])])
  return y if bias is None else self.op('Add',[y,super().weight(self.name(),bias)])
def export(base,checkpoint,output):
 return q.export(base,checkpoint,output,graph_type=MaterializedGraph)
def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['base','checkpoint','output']:p.add_argument('--'+name,required=True)
 a=p.parse_args(argv);print(json.dumps(export(a.base,a.checkpoint,a.output)))
if __name__=='__main__':main()
