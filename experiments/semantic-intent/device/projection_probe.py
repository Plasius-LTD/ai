"""Bounded synthetic projection fixtures; no model import, forward or GPU work."""
import json
from pathlib import Path
import numpy as np
import onnx
from export_best import dequantize
from export_quantized import PackedMatrix,QuantizedGraph
from export_materialized import MaterializedGraph

def prepare(destination,k=128,n=16,rows=3):
 if any(type(v)is not int or v<=0 for v in [k,n,rows])or k%64 or k*n>1048576 or rows>128:
  raise ValueError('Bounded projection geometry required')
 destination=Path(destination);destination.mkdir(parents=True,exist_ok=False)
 rng=np.random.default_rng(293);p=rng.integers(0,2**32,(n,k//8),dtype=np.uint32)
 s=rng.uniform(.01,.03,(n,k//64)).astype(np.float16);b=rng.uniform(-.2,.1,(n,k//64)).astype(np.float16)
 x=rng.uniform(-.1,.1,(rows,k)).astype(np.float32);m=PackedMatrix(p,s,b)
 expected=x@dequantize(p,s,b).T
 for name,kind in [('quantized',QuantizedGraph),('materialized',MaterializedGraph)]:
  out=destination/name;out.mkdir();g=kind(out)
  inp=g.input('x',onnx.TensorProto.FLOAT,[rows,k]);y=g.linear(inp,m);g.stream.close()
  graph=onnx.helper.make_graph(g.nodes,name,g.inputs,[onnx.helper.make_tensor_value_info(y,onnx.TensorProto.FLOAT,[rows,n])],g.initializers)
  model=onnx.helper.make_model(graph,opset_imports=[onnx.helper.make_opsetid('',21),onnx.helper.make_opsetid('com.microsoft',1)]);model.ir_version=10
  path=out/'projection.onnx';onnx.save(model,str(path));model=onnx.load(str(path))
  onnx.external_data_helper.convert_model_from_external_data(model);onnx.save(model,str(path));onnx.checker.check_model(str(path))
  (out/'weights.bin').unlink()
 (destination/'reference.json').write_text(json.dumps({'x':x.tolist(),'expected':expected.tolist(),'shape':[rows,k],'outputShape':[rows,n],'tolerance':1e-4,'scope':'synthetic projection, not actor/model qualification'})+'\n')
 return {'k':k,'n':n,'rows':rows,'modelForwards':0}
