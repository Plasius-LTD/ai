"""Requirements-first structural portability tests; no session or forward API."""
import unittest
import tempfile
from pathlib import Path
import export_portable as p

class PortableExportTests(unittest.TestCase):
    def test_inverse_frequencies_are_exact_original_float32_expression(self):
        import numpy as np
        expected=1000000.0**(-np.arange(0,64,2,dtype=np.float32)/64)
        np.testing.assert_array_equal(np.array(p.inverse_frequencies(),np.float32),expected)
        self.assertEqual(len(p.inverse_frequencies()),32)

    def test_rank_two_graph_has_complete_parameters_and_no_structural_cpu_ops(self):
        import numpy as np
        import onnx
        class Base:
            def __init__(self):self.header={}
            def array(self,key):
                self.header[key]={}
                if key.endswith('layernorm.weight') or key=='model.norm.weight':return np.ones(128,np.float32)
                width=64 if '.k_proj' in key or '.v_proj' in key or key.startswith('model.embed_tokens') else 128
                if key.endswith('.bias'):return np.zeros(width,np.float32)
                if key.endswith('.weight'):return np.zeros((width,16),np.uint32)
                return np.ones((width,2),np.float32) if key.endswith('.scales') else np.zeros((width,2),np.float32)
        class Checkpoint:
            def __init__(self):self.header={k:{}for k in ['head.layers.0.weight','head.layers.0.bias','head.layers.2.weight','head.layers.2.bias','backbone.model.layers.0.self_attn.q_proj.lora_a','backbone.model.layers.0.self_attn.q_proj.lora_b']}
            def array(self,key):
                shape={'head.layers.0.weight':(128,128),'head.layers.0.bias':(128,),'head.layers.2.weight':(1,128),'head.layers.2.bias':(1,),'backbone.model.layers.0.self_attn.q_proj.lora_a':(128,8),'backbone.model.layers.0.self_attn.q_proj.lora_b':(8,128)}[key]
                return np.zeros(shape,np.float32)
        config=dict(p.CONFIG,hidden_size=128,num_hidden_layers=1,num_attention_heads=2,num_key_value_heads=1)
        with tempfile.TemporaryDirectory() as t:
            p.build_portable_graph(Base(),Checkpoint(),Path(t),config)
            model=onnx.load(str(Path(t)/'scorer.onnx'),load_external_data=False)
            p.validate_graph(model)
            onnx.shape_inference.infer_shapes(model,strict_mode=True,data_prop=False)
            operators={n.output[0]:n for n in model.graph.node}
            mask=next(n for n in model.graph.node if n.op_type=='LessOrEqual')
            self.assertEqual(mask.input[1],'token_positions');self.assertEqual(operators[mask.input[0]].input[0],'token_positions')
            self.assertEqual(list(operators[mask.input[0]].attribute[0].ints),[1,0])
            self.assertEqual([v.name for v in model.graph.input],p.INPUTS)
            self.assertEqual(model.graph.output[0].type.tensor_type.shape.dim[1].dim_value,1)
            self.assertFalse({n.op_type for n in model.graph.node}&p.FORBIDDEN_OPS)
            self.assertEqual(sum(n.op_type=='LessOrEqual'for n in model.graph.node),1)
            self.assertEqual(sum(n.op_type=='Softmax'for n in model.graph.node),2)
            softmaxes={n.output[0]for n in model.graph.node if n.op_type=='Softmax'}
            v_inputs=[n.input[1]for n in model.graph.node if n.op_type=='MatMul'and n.input[0]in softmaxes]
            self.assertEqual(len(v_inputs),2);self.assertEqual(len(set(v_inputs)),1)
            for mutate in [lambda m:m.graph.node.add(op_type='Range',input=['tokens'],output=['bad']),lambda m:setattr(m.graph.input[0].type.tensor_type,'elem_type',onnx.TensorProto.INT64),lambda m:setattr(m.graph.output[0].type.tensor_type.shape.dim[1],'dim_value',2),lambda m:setattr(m.graph.input[0],'name','other'),lambda m:setattr(m.graph.output[0],'name','other')]:
                bad=onnx.ModelProto();bad.CopyFrom(model);mutate(bad)
                with self.assertRaises(ValueError):p.validate_graph(bad)
            for kind in ['base','checkpoint']:
                target=Path(t)/kind;target.mkdir();base,checkpoint=Base(),Checkpoint()
                (base if kind=='base'else checkpoint).header['unused']={}
                with self.assertRaises(ValueError):p.build_portable_graph(base,checkpoint,target,config)

    def test_invalid_geometry_is_rejected_before_writing_any_weight(self):
        for change in [{'hidden_size':0},{'hidden_size':897},{'num_attention_heads':0},{'num_key_value_heads':3}]:
            with tempfile.TemporaryDirectory()as t:
                with self.assertRaises(ValueError):p.build_portable_graph(None,None,Path(t),dict(p.CONFIG,**change))
                self.assertFalse((Path(t)/'weights.bin').exists())

    def test_export_identity_guards_immutable_receipt_and_complete_profile(self):
        import json
        import struct
        from unittest.mock import patch
        with tempfile.TemporaryDirectory()as t:
            root=Path(t);base=root/'base';base.mkdir();checkpoint=root/'adapter'
            raw=struct.pack('<Q',2)+b'{}';checkpoint.write_bytes(raw);(base/'model.safetensors').write_bytes(raw)
            (base/'config.json').write_text(json.dumps(dict(p.CONFIG,quantization={'group_size':64,'bits':4})))
            for f in ['tokenizer.json','tokenizer_config.json']:(base/f).write_text('{}')
            original=p.digest
            def digest(path):return p.BASE_SHA if Path(path)==base/'model.safetensors'else p.CHECKPOINT_SHA if Path(path)==checkpoint else original(path)
            with self.assertRaises(ValueError):p.export(base,checkpoint,root/'bad-base')
            with patch.object(p,'digest',side_effect=lambda path:p.BASE_SHA if Path(path)==base/'model.safetensors'else original(path)):
                with self.assertRaises(ValueError):p.export(base,checkpoint,root/'bad-checkpoint')
            def builder(*args):
                (args[2]/'scorer.onnx').write_bytes(b'synthetic only');(args[2]/'weights.bin').write_bytes(b'synthetic weights')
            with patch.object(p,'digest',side_effect=digest),patch.object(p,'build_portable_graph',side_effect=builder):
                files=p.export(base,checkpoint,root/'out')
                self.assertEqual(len(files),5)
                profile=json.loads((root/'out/profile.json').read_text());receipt=json.loads((root/'out/export-receipt.json').read_text())
                self.assertEqual(set(receipt),{'version','checkpointSha256','actualForwards','files'});self.assertEqual(receipt['actualForwards'],0)
                self.assertEqual(profile['inputs'],p.INPUTS);self.assertEqual(profile['version'],2)
                self.assertEqual(profile['runtime']['protocol'],'semantic-query-scorer.v2');self.assertEqual(profile['scoreLayout'],'queries-column')
                self.assertEqual(profile['ropeInverseFrequencies'],p.inverse_frequencies());self.assertEqual(profile['maxTokens'],4096);self.assertEqual(profile['maxQueries'],256)
                self.assertIsNone(profile['confidence']);self.assertEqual(profile['qualifications'],dict(exportOnly=True,inference=False,physicalDevice=False,calibrated=False))
                with self.assertRaises(FileExistsError):p.export(base,checkpoint,root/'out')

    def test_cli_dispatches_only_explicit_cpu_export_arguments(self):
        import io
        from contextlib import redirect_stdout,redirect_stderr
        from unittest.mock import patch
        with patch.object(p,'export',return_value=[])as export,redirect_stdout(io.StringIO())as output:
            p.main(['--base','base','--checkpoint','checkpoint','--output','fresh'])
            export.assert_called_once_with('base','checkpoint','fresh');self.assertEqual(output.getvalue().strip(),'[]')
        with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):p.main([])

if __name__=='__main__':unittest.main()
