"""Forward-free original-affine INT4 export. No model/session execution."""
import argparse,json,shutil
from pathlib import Path
import export_portable as portable
from export_best import SafeFile,validate_config,digest,CHECKPOINT_SHA,BASE_SHA,CONFIG
INPUTS=portable.INPUTS
FORBIDDEN_OPS=portable.FORBIDDEN_OPS
RUNTIME=dict(id='onnxruntime-web',version='1.31.1',protocol='semantic-query-scorer.v3')
class PackedMatrix:
 def __init__(self,packed,scales,biases,a=None,b=None):
  import numpy as np
  if packed.ndim!=2 or packed.dtype!=np.dtype('uint32') or packed.shape[1]%8 or scales.shape!=(packed.shape[0],packed.shape[1]//8) or biases.shape!=scales.shape or not np.isfinite(scales).all() or not np.isfinite(biases).all():raise ValueError('Invalid affine INT4 matrix')
  self.packed,self.scales,self.biases=packed,scales.astype(np.float32),biases.astype(np.float32)
  self.n,self.k=packed.shape[0],packed.shape[1]*8
  if (a is None)!=(b is None):raise ValueError('Incomplete LoRA pair')
  if a is not None and (a.ndim!=2 or b.ndim!=2 or a.shape[0]!=self.k or b.shape[1]!=self.n or a.shape[1]!=b.shape[0] or not np.isfinite(a).all() or not np.isfinite(b).all()):raise ValueError('Invalid LoRA geometry')
  self.a,self.b=a,b
 def bytes(self):
  return self.packed.astype('<u4').view('uint8').reshape(self.n,self.k//64,32)
 def correction(self):return self.biases+8*self.scales
class QuantizedGraph(portable.PortableGraph):
 def __init__(self,output):super().__init__(output);self.embeddings={};self.selectors={}
 def external(self,name,array,dtype,shape):
  import numpy as np
  a=np.ascontiguousarray(array);offset=self.stream.tell();self.stream.write(a.tobytes());t=self.onnx.TensorProto(name=name,data_type=dtype,dims=shape,data_location=self.onnx.TensorProto.EXTERNAL)
  for k,v in [('location','weights.bin'),('offset',str(offset)),('length',str(a.nbytes))]:e=t.external_data.add();e.key,e.value=k,v
  self.initializers.append(t);return name
 def weight(self,name,array):
  if isinstance(array,PackedMatrix):self.embeddings[name]=array;return name
  return super().weight(name,array)
 def op(self,kind,inputs,output=None,**attrs):
  import numpy as np
  if kind=='Gather' and inputs[0] in self.embeddings:
   m=self.embeddings.pop(inputs[0]);data=self.external(self.name(),m.bytes(),self.onnx.TensorProto.UINT4,[m.n,m.k]);scales=super().weight(self.name(),m.scales)
   y=super().op('GatherBlockQuantized',[data,inputs[1],scales],domain='com.microsoft',gather_axis=0,quantize_axis=1,block_size=64)
   bias=super().op('Gather',[super().weight(self.name(),m.biases),inputs[1]],axis=0)
   bias=super().op('Gather',[bias,self.const(np.arange(m.k)//64)],axis=1)
   return super().op('Add',[y,bias],output=output)
  return super().op(kind,inputs,output=output,**attrs)
 def linear(self,x,weight,bias=None):
  import numpy as np
  if not isinstance(weight,PackedMatrix):return super().linear(x,weight,bias)
  m=weight;data=self.external(self.name(),m.bytes(),self.onnx.TensorProto.UINT8,[m.n,m.k//64,32]);scales=super().weight(self.name(),m.scales)
  y=self.op('MatMulNBits',[x,data,scales],domain='com.microsoft',K=m.k,N=m.n,bits=4,block_size=64,accuracy_level=4)
  if m.k not in self.selectors:
   selector=np.zeros((m.k,m.k//64),np.float32);selector[np.arange(m.k),np.arange(m.k)//64]=1;self.selectors[m.k]=super().weight(self.name(),selector)
  sums=self.op('MatMul',[x,self.selectors[m.k]]);correction=self.op('MatMul',[sums,super().weight(self.name(),m.correction().T)])
  y=self.op('Add',[y,correction])
  if m.a is not None:
   update=self.op('MatMul',[self.op('MatMul',[x,super().weight(self.name(),m.a)]),super().weight(self.name(),m.b)])
   y=self.op('Add',[y,self.op('Mul',[update,self.const(20.,np.float32)])])
  return y if bias is None else self.op('Add',[y,super().weight(self.name(),bias)])
 def finish(self,scores):
  if self.embeddings:raise ValueError('Unconsumed quantized embedding')
  self.stream.flush();self.stream.close();o=self.onnx
  info=o.helper.make_tensor_value_info(scores,o.TensorProto.FLOAT,['queries',1]);graph=o.helper.make_graph(self.nodes,'qwen-affine-int4',self.inputs,[info],self.initializers)
  model=o.helper.make_model(graph,opset_imports=[o.helper.make_opsetid('',21),o.helper.make_opsetid('com.microsoft',1)],producer_name='plasius-affine-int4-export');model.ir_version=10
  portable.validate_graph(model);o.save(model,str(self.output/'scorer.onnx'));o.checker.check_model(str(self.output/'scorer.onnx'))
def build_quantized_graph(base,checkpoint,output,config):
 portable.build_portable_graph(base,checkpoint,output,config,graph_type=QuantizedGraph,matrix_adapter=PackedMatrix)
def export(base,checkpoint,output,*,graph_type=None):
 base,checkpoint,output=Path(base),Path(checkpoint),Path(output);config=json.loads((base/'config.json').read_text());validate_config(config)
 if digest(base/'model.safetensors')!=BASE_SHA or digest(checkpoint)!=CHECKPOINT_SHA:raise ValueError('Frozen model identity mismatch')
 output.mkdir(parents=True,exist_ok=False)
 if graph_type is None:build_quantized_graph(SafeFile(base/'model.safetensors'),SafeFile(checkpoint),output,config)
 else:portable.build_portable_graph(SafeFile(base/'model.safetensors'),SafeFile(checkpoint),output,config,graph_type=graph_type,matrix_adapter=PackedMatrix)
 for f in ['tokenizer.json','tokenizer_config.json']:shutil.copyfile(base/f,output/f)
 profile=dict(version=3,runtime=RUNTIME,checkpointSha256=CHECKPOINT_SHA,baseSha256=BASE_SHA,graph='scorer.onnx',weights='weights.bin',tokenizer='tokenizer.json',tokenizerConfig='tokenizer_config.json',maxTokens=4096,maxQueries=256,vocabSize=151936,profile='literal-mentions',headDimension=64,ropeTheta=1000000.,ropeInverseFrequencies=portable.inverse_frequencies(),scoreLayout='queries-column',precision='affine-int4-unmerged',parity='unverified',confidence=None,inputs=INPUTS,outputs=['scores'],qualifications=dict(exportOnly=True,inference=False,physicalDevice=False,calibrated=False))
 (output/'profile.json').write_text(json.dumps(profile,indent=2)+'\n');files=[dict(name=p.name,bytes=p.stat().st_size,sha256=digest(p)) for p in sorted(output.iterdir())]
 (output/'export-receipt.json').write_text(json.dumps(dict(version=1,checkpointSha256=CHECKPOINT_SHA,actualForwards=0,files=files),indent=2)+'\n');return files
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for flag in ['base','checkpoint','output']:p.add_argument('--'+flag,required=True)
 a=p.parse_args();print(json.dumps(export(a.base,a.checkpoint,a.output)))
if __name__=='__main__':main()
