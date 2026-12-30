"""Synthetic INT4 algebra and graph tests; no real model execution."""
import unittest,tempfile
from pathlib import Path
import numpy as np
import export_quantized as q
from export_best import dequantize
class QuantizedTests(unittest.TestCase):
 def test_packing_affine_correction_and_adapter_preserve_values(self):
  rng=np.random.default_rng(17);p=rng.integers(0,2**32,(8,16),dtype=np.uint32);s=rng.uniform(.01,.1,(8,2)).astype(np.float16);b=rng.uniform(-.8,.2,(8,2)).astype(np.float16)
  a=rng.normal(size=(128,2)).astype(np.float32)*.01;c=rng.normal(size=(2,8)).astype(np.float32)*.01
  m=q.PackedMatrix(p,s,b,a,c);self.assertEqual(m.bytes().shape,(8,2,32));self.assertEqual(m.bytes().tobytes(),p.astype('<u4').tobytes())
  x=rng.normal(size=(3,128)).astype(np.float32);dense=dequantize(p,s,b);expected=x@(dense+20*(a@c).T).T
  codes=((p[:,:,None]>>(np.arange(8,dtype=np.uint32)*4))&15).reshape(8,128).astype(np.float32)
  actual=x@((codes-8)*np.repeat(s.astype(np.float32),64,axis=1)).T+x.reshape(3,2,64).sum(axis=2)@m.correction().T+20*((x@a)@c)
  np.testing.assert_allclose(actual,expected,rtol=1e-6,atol=1e-4)
  for bad in [np.zeros((8,16),np.int32),np.zeros(16,np.uint32)]:
   with self.assertRaises(ValueError):q.PackedMatrix(bad,s,b)
 def test_graph_uses_quantized_operators_and_keeps_adapters(self):
  class Base:
   def __init__(self):self.header={}
   def array(self,k):
    self.header[k]={};n=64 if '.k_proj' in k or '.v_proj' in k or k.startswith('model.embed_tokens') else 128
    if k.endswith('layernorm.weight') or k=='model.norm.weight':return np.ones(128,np.float32)
    if k.endswith('.bias'):return np.zeros(n,np.float32)
    if k.endswith('.weight'):return np.zeros((n,16),np.uint32)
    return np.ones((n,2),np.float16) if k.endswith('.scales') else np.zeros((n,2),np.float16)
  class Adapter:
   def __init__(self):self.header={k:{} for k in ['head.layers.0.weight','head.layers.0.bias','head.layers.2.weight','head.layers.2.bias','backbone.model.layers.0.self_attn.q_proj.lora_a','backbone.model.layers.0.self_attn.q_proj.lora_b']}
   def array(self,k):return np.zeros({'head.layers.0.weight':(128,128),'head.layers.0.bias':(128,),'head.layers.2.weight':(1,128),'head.layers.2.bias':(1,),'backbone.model.layers.0.self_attn.q_proj.lora_a':(128,8),'backbone.model.layers.0.self_attn.q_proj.lora_b':(8,128)}[k],np.float32)
  import onnx
  with tempfile.TemporaryDirectory() as t:
   q.build_quantized_graph(Base(),Adapter(),Path(t),dict(q.CONFIG,hidden_size=128,num_attention_heads=2,num_key_value_heads=1,num_hidden_layers=1))
   m=onnx.load(str(Path(t)/'scorer.onnx'),load_external_data=False);ops=[n.op_type for n in m.graph.node]
   self.assertEqual(ops.count('GatherBlockQuantized'),1);self.assertEqual(ops.count('MatMulNBits'),7);self.assertFalse(set(ops)&q.FORBIDDEN_OPS)
   self.assertTrue(any(x.data_type==onnx.TensorProto.UINT4 for x in m.graph.initializer));self.assertEqual([v.name for v in m.graph.input],q.INPUTS)
  from export_grouped_rotary import GroupedRotaryGraph
  with tempfile.TemporaryDirectory() as t:
   q.portable.build_portable_graph(Base(),Adapter(),Path(t),dict(q.CONFIG,hidden_size=128,num_attention_heads=2,num_key_value_heads=1,num_hidden_layers=1),graph_type=GroupedRotaryGraph,matrix_adapter=q.PackedMatrix)
   m=onnx.load(str(Path(t)/'scorer.onnx'),load_external_data=False)
   self.assertFalse(any(n.op_type=='Neg' for n in m.graph.node));self.assertFalse({n.op_type for n in m.graph.node}&q.FORBIDDEN_OPS)
 def test_matrix_guards_and_unconsumed_embedding(self):
  p=np.zeros((8,16),np.uint32);s=np.ones((8,2),np.float32);b=np.zeros_like(s)
  for args in [(p,s[:1],b,None,None),(p,s,b[:1],None,None),(p,s*np.nan,b,None,None),(p,s,b+np.inf,None,None),(p,s,b,np.ones((128,2)),None),(p,s,b,np.ones((127,2)),np.ones((2,8))),(p,s,b,np.ones((128,2)),np.ones((3,8))),(p,s,b,np.ones((128,2))*np.nan,np.ones((2,8)))]:
   with self.assertRaises(ValueError):q.PackedMatrix(*args)
  with tempfile.TemporaryDirectory() as t:
   g=q.QuantizedGraph(Path(t));g.weight('unused',q.PackedMatrix(p,s,b))
   with self.assertRaises(ValueError):g.finish('scores')
   g.stream.close()
 def test_export_pins_identity_and_preserves_prior_output(self):
  import json,struct
  from unittest.mock import patch
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);base=root/'base';base.mkdir();c=root/'checkpoint';raw=struct.pack('<Q',2)+b'{}';c.write_bytes(raw);(base/'model.safetensors').write_bytes(raw)
   (base/'config.json').write_text(json.dumps(dict(q.CONFIG,quantization={'bits':4,'group_size':64})))
   for f in ['tokenizer.json','tokenizer_config.json']:(base/f).write_text('{}')
   with self.assertRaises(ValueError):q.export(base,c,root/'bad')
   original=q.digest
   def pin(p):return q.BASE_SHA if Path(p)==base/'model.safetensors' else q.CHECKPOINT_SHA if Path(p)==c else original(p)
   def build(_b,_c,out,_config):(out/'scorer.onnx').write_bytes(b'fake');(out/'weights.bin').write_bytes(b'fake')
   with patch.object(q,'digest',side_effect=pin),patch.object(q,'build_quantized_graph',side_effect=build):
    q.export(base,c,root/'new');profile=json.loads((root/'new/profile.json').read_text());self.assertEqual(profile['version'],3);self.assertEqual(profile['precision'],'affine-int4-unmerged');self.assertIsNone(profile['confidence']);self.assertEqual(json.loads((root/'new/export-receipt.json').read_text())['actualForwards'],0)
    with self.assertRaises(FileExistsError):q.export(base,c,root/'new')
    with patch.object(q.portable,'build_portable_graph',side_effect=lambda bb,cc,out,cfg,**kw:build(bb,cc,out,cfg))as custom:
     q.export(base,c,root/'custom',graph_type=q.QuantizedGraph);self.assertIs(custom.call_args.kwargs['graph_type'],q.QuantizedGraph)
 def test_cli_has_no_implicit_model_execution(self):
  import sys
  from unittest.mock import patch
  with patch.object(sys,'argv',['export','--base','base','--checkpoint','checkpoint','--output','out']),patch.object(q,'export',return_value=[]) as export:
   q.main();export.assert_called_once_with('base','checkpoint','out')
