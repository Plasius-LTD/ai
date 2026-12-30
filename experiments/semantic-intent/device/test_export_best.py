import unittest
import tempfile
import json
import struct
from pathlib import Path
import export_best as e

class ExportTests(unittest.TestCase):
    def test_expected_checkpoint_and_architecture_are_required(self):
        with self.assertRaises(ValueError): e.validate_config({})
        config=dict(e.CONFIG, quantization={"group_size":64,"bits":4})
        e.validate_config(config)
        config['hidden_size']=897
        with self.assertRaises(ValueError): e.validate_config(config)

    def test_quantized_affine_and_lora_orientation(self):
        import numpy as np
        packed=np.array([[0x76543210]],dtype=np.uint32)
        out=e.dequantize(packed,np.array([[2]],np.float32),np.array([[-1]],np.float32),8)
        np.testing.assert_array_equal(out,np.arange(8,dtype=np.float32)[None,:]*2-1)
        with self.assertRaises(ValueError):e.dequantize(packed,np.ones((2,1)),np.zeros((2,1)),8)
        merged=e.merge_lora(np.zeros((3,2)),np.ones((2,1)),np.ones((1,3)),20)
        np.testing.assert_array_equal(merged,np.full((3,2),20))
        with self.assertRaises(ValueError):e.merge_lora(np.zeros((3,2)),np.ones((3,1)),np.ones((1,3)),20)

    def test_safe_tensor_reader_rejects_invalid_bounds_and_types(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad'
            p.write_bytes(b'x')
            with self.assertRaises(ValueError):e.SafeFile(p)
            p.write_bytes(struct.pack('<Q',2)+b'{}')
            r=e.SafeFile(p)
            with self.assertRaises(ValueError):r.array('missing')
            header=json.dumps({'tensor':{'dtype':'F32','shape':[2],'data_offsets':[0,8]}}).encode()
            p.write_bytes(struct.pack('<Q',len(header))+header+struct.pack('<ff',1,2))
            self.assertEqual(list(e.SafeFile(p).array('tensor')),[1,2])
            header=json.dumps({'tensor':{'dtype':'F32','shape':[0],'data_offsets':[0,0]}}).encode()
            p.write_bytes(struct.pack('<Q',len(header))+header)
            with self.assertRaises(ValueError):e.SafeFile(p).array('tensor')
            header=json.dumps({'tensor':{'dtype':'F32','shape':[2],'data_offsets':[0,80]}}).encode()
            p.write_bytes(struct.pack('<Q',len(header))+header+b'0'*8)
            with self.assertRaises(ValueError):e.SafeFile(p).array('tensor')
            p.write_bytes(struct.pack('<Q',1000)+b'{}')
            with self.assertRaises(ValueError):e.SafeFile(p)

    def test_builder_serializes_real_graph_with_external_weights_without_execution(self):
        import numpy as np
        import onnx
        with tempfile.TemporaryDirectory() as t:
            g=e.Graph(Path(t))
            with self.assertRaises(ValueError):g.weight('bad',np.array([np.nan]))
            x=g.input('tokens',onnx.TensorProto.INT64,[1,'sequence'])
            positions=g.input('query_positions',onnx.TensorProto.INT64,['queries'])
            emb=g.weight('embedding',np.ones((8,4),np.float32))
            hidden=g.op('Gather',[emb,x],axis=0)
            queries=g.op('Gather',[hidden,positions],axis=1)
            z=g.norm(queries,g.weight('norm',np.ones(4,np.float32)),1e-6)
            z=g.linear(z,np.ones((2,4),np.float32),np.zeros(2,np.float32))
            z=g.op('LeakyRelu',[z],alpha=.1)
            z=g.linear(z,np.ones((1,2),np.float32),np.zeros(1,np.float32))
            g.op('Squeeze',[z,g.const([0,2])],output='scores')
            g.finish('scores')
            model=onnx.load(str(Path(t)/'scorer.onnx'),load_external_data=False)
            onnx.checker.check_model(str(Path(t)/'scorer.onnx'))
            self.assertEqual(model.graph.output[0].name,'scores')
            self.assertTrue((Path(t)/'weights.bin').stat().st_size)
            self.assertTrue(all(not tensor.raw_data for tensor in model.graph.initializer if tensor.external_data))


    def test_full_transformer_graph_without_model_execution(self):
        import numpy as np
        class Base:
            def array(self,key):
                if key.endswith('layernorm.weight') or key=='model.norm.weight':return np.ones(64,np.float32)
                width=32 if '.k_proj' in key or '.v_proj' in key else 64
                if key.endswith('.bias'):return np.zeros(width,np.float32)
                if key.endswith('.weight'):return np.zeros((width,8),np.uint32)
                return np.ones((width,1),np.float32) if key.endswith('.scales') else np.zeros((width,1),np.float32)
        class Adapter:
            def __init__(self):self.header={key:{} for key in ['head.layers.0.weight','head.layers.0.bias','head.layers.2.weight','head.layers.2.bias','backbone.model.layers.0.self_attn.q_proj.lora_a','backbone.model.layers.0.self_attn.q_proj.lora_b']}
            def array(self,key):
                shapes={'head.layers.0.weight':(128,64),'head.layers.0.bias':(128,),'head.layers.2.weight':(1,128),'head.layers.2.bias':(1,),'backbone.model.layers.0.self_attn.q_proj.lora_a':(64,8),'backbone.model.layers.0.self_attn.q_proj.lora_b':(8,64)}
                return np.zeros(shapes[key],np.float32)
        with tempfile.TemporaryDirectory() as t:
            e.build_graph(Base(),Adapter(),Path(t),dict(e.CONFIG,hidden_size=64,num_hidden_layers=1,num_attention_heads=2,num_key_value_heads=1))
            self.assertGreater((Path(t)/'scorer.onnx').stat().st_size,1000)
            bad=Path(t)/'bad';bad.mkdir();adapter=Adapter();adapter.header['unconsumed']={}
            with self.assertRaises(ValueError):e.build_graph(Base(),adapter,bad,dict(e.CONFIG,hidden_size=64,num_hidden_layers=1,num_attention_heads=2,num_key_value_heads=1))

    def test_export_receipt_requires_pinned_checkpoint_and_records_unqualified_files(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);base=root/'base';base.mkdir();checkpoint=root/'checkpoint'
            checkpoint.write_bytes(struct.pack('<Q',2)+b'{}')
            config=dict(e.CONFIG,quantization={'group_size':64,'bits':4})
            (base/'config.json').write_text(json.dumps(config));(base/'model.safetensors').write_bytes(checkpoint.read_bytes())
            for name in ['tokenizer.json','tokenizer_config.json']:(base/name).write_text('{}')
            with self.assertRaises(ValueError):e.export(base,checkpoint,root/'rejected')
            def build(*args):
                (args[2]/'scorer.onnx').write_bytes(b'fake graph');(args[2]/'weights.bin').write_bytes(b'fake weights')
            original=e.digest
            with patch.object(e,'digest',side_effect=lambda p:e.CHECKPOINT_SHA if Path(p)==checkpoint else e.BASE_SHA if Path(p)==base/'model.safetensors' else original(p)),patch.object(e,'build_graph',side_effect=build):
                files=e.export(base,checkpoint,root/'out')
                self.assertEqual(len(files),5)
                self.assertEqual(json.loads((root/'out/profile.json').read_text())['confidence'],None)
                self.assertEqual(json.loads((root/'out/export-receipt.json').read_text())['actualForwards'],0)

    def test_tensor_schema_and_numeric_orientation_guards(self):
        import numpy as np
        for item in ['not-an-object', {'dtype':'I64'}, {'dtype':'F32','shape':None,'data_offsets':[0,8]}, {'dtype':'F32','shape':[True],'data_offsets':[0,4]}, {'dtype':'F32','shape':[1],'data_offsets':None}, {'dtype':'F32','shape':[1],'data_offsets':[0]}, {'dtype':'F32','shape':[1],'data_offsets':[0,4.0]}, {'dtype':'F32','shape':[1],'data_offsets':[-4,0]}, {'dtype':'F32','shape':[2],'data_offsets':[16,24]}]:
            with self.subTest(item=item),tempfile.TemporaryDirectory() as t:
                p=Path(t)/'tensor';header=json.dumps({'x':item}).encode();p.write_bytes(struct.pack('<Q',len(header))+header+b'0'*8)
                with self.assertRaises(ValueError):e.SafeFile(p).array('x')
        for packed,scales,biases,group in [(np.zeros(8,np.uint32),np.ones((1,1)),np.zeros((1,1)),8),(np.zeros((1,1),np.int32),np.ones((1,1)),np.zeros((1,1)),8),(np.zeros((1,1),np.uint32),np.ones((1,1)),np.zeros((2,1)),8),(np.zeros((1,1),np.uint32),np.ones((1,1)),np.zeros((1,1)),64)]:
            with self.subTest(group=group),self.assertRaises(ValueError):e.dequantize(packed,scales,biases,group)
        for a,b in [(np.ones(2),np.ones((1,3))),(np.ones((2,1)),np.ones(3)),(np.ones((2,1)),np.ones((1,4))),(np.ones((2,2)),np.ones((1,3)))]:
            with self.subTest(a=a.shape,b=b.shape),self.assertRaises(ValueError):e.merge_lora(np.zeros((3,2)),a,b)

    def test_checkpoint_rejection_and_prior_epoch_preservation_before_graph_build(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);base=root/'base';base.mkdir();checkpoint=root/'checkpoint';checkpoint.write_bytes(b'bad')
            (base/'config.json').write_text(json.dumps(dict(e.CONFIG,quantization={'group_size':64,'bits':4})))
            (base/'model.safetensors').write_bytes(b'bad')
            with patch.object(e,'digest',side_effect=lambda p:e.BASE_SHA if Path(p)==base/'model.safetensors' else '0'*64),self.assertRaises(ValueError):e.export(base,checkpoint,root/'rejected')
            self.assertFalse((root/'rejected').exists())
            output=root/'prior';output.mkdir();(output/'evidence').write_text('preserved')
            with patch.object(e,'digest',side_effect=lambda p:e.BASE_SHA if Path(p)==base/'model.safetensors' else e.CHECKPOINT_SHA),patch.object(e,'build_graph') as build,self.assertRaises(FileExistsError):e.export(base,checkpoint,output)
            build.assert_not_called();self.assertEqual((output/'evidence').read_text(),'preserved')

    def test_operator_cli_help_and_invalid_paths_never_execute_or_create_output(self):
        from unittest.mock import patch
        import runpy
        import contextlib
        import io
        with patch('sys.argv',[e.__file__,'--help']),contextlib.redirect_stdout(io.StringIO()) as out,self.assertRaises(SystemExit) as stopped:runpy.run_path(e.__file__,run_name='__main__')
        self.assertEqual(stopped.exception.code,0);self.assertIn('--checkpoint',out.getvalue())
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);output=root/'unblessed'
            with patch('sys.argv',[e.__file__,'--base',str(root/'missing'),'--checkpoint',str(root/'missing'),'--output',str(output)]),self.assertRaises(FileNotFoundError):runpy.run_path(e.__file__,run_name='__main__')
            self.assertFalse(output.exists())

if __name__=='__main__':unittest.main()
