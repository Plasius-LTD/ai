import unittest,tempfile,json
from pathlib import Path
import numpy as np
import onnx
from onnx.reference import ReferenceEvaluator
import projection_probe as probe
class ProbeTests(unittest.TestCase):
 def test_fixture_is_bounded_immutable_and_has_real_dense_oracle(self):
  with tempfile.TemporaryDirectory()as t:
   out=Path(t)/'new';self.assertEqual(probe.prepare(out)['modelForwards'],0)
   data=json.loads((out/'reference.json').read_text());model=onnx.load(str(out/'materialized/projection.onnx'))
   got=ReferenceEvaluator(model).run(None,{'x':np.array(data['x'],np.float32)})[0]
   np.testing.assert_allclose(got,data['expected'],rtol=0,atol=1e-4)
   self.assertFalse((out/'materialized/weights.bin').exists())
   self.assertIn('MatMulNBits',[n.op_type for n in onnx.load(str(out/'quantized/projection.onnx')).graph.node])
   with self.assertRaises(FileExistsError):probe.prepare(out)
 def test_invalid_geometry_rejected_before_io(self):
  for args in [(0,8,1),(65,8,1),(True,8,1),(128,1000000,1),(64,8,129),(-64,8,1)]:
   with self.assertRaises(ValueError):probe.prepare('unused',*args)
