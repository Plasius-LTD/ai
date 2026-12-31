"""Authoritative small projection arithmetic; no model weights or model forwards."""
import unittest,tempfile
from pathlib import Path
import numpy as np
import onnx
from onnx.reference import ReferenceEvaluator
import export_materialized as candidate
from export_best import dequantize
from export_quantized import PackedMatrix
class MaterializedTests(unittest.TestCase):
 def test_real_onnx_affine_projection_matches_independent_reference(self):
  rng=np.random.default_rng(293)
  for k,n,adapter in [(64,8,False),(128,16,False),(128,8,True)]:
   packed=rng.integers(0,2**32,(n,k//8),dtype=np.uint32)
   scales=rng.uniform(.01,.1,(n,k//64)).astype(np.float16)
   biases=rng.uniform(-.7,.3,(n,k//64)).astype(np.float16)
   a=rng.normal(0,.01,(k,2)).astype(np.float32) if adapter else None
   b=rng.normal(0,.01,(2,n)).astype(np.float32) if adapter else None
   x=rng.normal(size=(3,k)).astype(np.float32);bias=rng.normal(size=n).astype(np.float32)
   with tempfile.TemporaryDirectory()as t:
    g=candidate.MaterializedGraph(Path(t));inp=g.input('x',onnx.TensorProto.FLOAT,[3,k]);y=g.linear(inp,PackedMatrix(packed,scales,biases,a,b),bias);g.stream.close()
    graph=onnx.helper.make_graph(g.nodes,'projection',g.inputs,[onnx.helper.make_tensor_value_info(y,onnx.TensorProto.FLOAT,[3,n])],g.initializers)
    model=onnx.helper.make_model(graph,opset_imports=[onnx.helper.make_opsetid('',21)]);model.ir_version=10
    onnx.save(model,str(Path(t)/'probe.onnx'));model=onnx.load(str(Path(t)/'probe.onnx'))
    got=ReferenceEvaluator(model).run(None,{'x':x})[0]
    expected=x@dequantize(packed,scales,biases).T
    if adapter:expected=expected+20*((x@a)@b)
    expected=expected+bias
    np.testing.assert_allclose(got,expected,rtol=0,atol=1e-4)
    self.assertNotIn('MatMulNBits',[node.op_type for node in model.graph.node])
 def test_dense_head_delegates_unchanged(self):
  with tempfile.TemporaryDirectory()as t:
   g=candidate.MaterializedGraph(Path(t));g.linear('x',np.eye(2,dtype=np.float32));g.stream.close()
   self.assertEqual([n.op_type for n in g.nodes],['MatMul'])
 def test_export_and_cli_delegate_frozen_guards(self):
  from unittest.mock import patch
  with patch.object(candidate.q,'export',return_value=[])as call:
   self.assertEqual(candidate.export('base','checkpoint','out'),[])
   call.assert_called_once_with('base','checkpoint','out',graph_type=candidate.MaterializedGraph)
   candidate.main(['--base','base','--checkpoint','checkpoint','--output','new'])
   self.assertEqual(call.call_args.args,('base','checkpoint','new'))
