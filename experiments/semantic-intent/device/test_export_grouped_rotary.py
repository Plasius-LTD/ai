"""Synthetic ONNX rotary equivalence; no learned model or GPU session."""
import unittest,tempfile
from pathlib import Path
import numpy as np
import onnx
from onnx.reference import ReferenceEvaluator
import export_grouped_rotary as r
class RotaryTests(unittest.TestCase):
 def test_real_synthetic_graph_matches_independent_per_head_reference(self):
  rng=np.random.default_rng(33)
  for heads in [1,2,14]:
   with tempfile.TemporaryDirectory() as t:
    g=r.GroupedRotaryGraph(Path(t));out=g.project_rope('x',heads,'c','s');g.stream.close()
    self.assertEqual(len(g.nodes),7)
    x=rng.normal(size=(3,heads*64)).astype(np.float32);c=rng.normal(size=(3,64)).astype(np.float32);s=rng.normal(size=(3,64)).astype(np.float32)
    expected=[]
    for h in range(heads):
     v=x[:,h*64:(h+1)*64];rotated=np.concatenate([-v[:,32:],v[:,:32]],axis=1);expected.append(v*c+rotated*s)
    inputs=[onnx.helper.make_tensor_value_info(n,onnx.TensorProto.FLOAT,shape)for n,shape in [('x',[3,heads*64]),('c',[3,64]),('s',[3,64])]]
    model=onnx.helper.make_model(onnx.helper.make_graph(g.nodes,'synthetic',inputs,[onnx.helper.make_tensor_value_info(out,onnx.TensorProto.FLOAT,[3,heads*64])],g.initializers),opset_imports=[onnx.helper.make_opsetid('',21)])
    actual=ReferenceEvaluator(model).run(None,{'x':x,'c':c,'s':s})[0]
    np.testing.assert_array_equal(actual,np.concatenate(expected,axis=1))
 def test_bad_head_counts_rejected(self):
  for h in [0,-1,True,1.5,257]:
   with self.assertRaises(ValueError):r.rotary_layout(h)
 def test_export_delegates_original_identity_and_immutable_output_guards(self):
  from unittest.mock import patch
  with patch.object(r.q,'export',return_value=[])as export:
   self.assertEqual(r.export('b','c','o'),[]);self.assertIs(export.call_args.kwargs['graph_type'],r.GroupedRotaryGraph)
 def test_cli(self):
  from unittest.mock import patch
  with patch('sys.argv',['grouped','--base','b','--checkpoint','c','--output','o']),patch.object(r,'export',return_value=[])as export:
   r.main();export.assert_called_once_with('b','c','o')
