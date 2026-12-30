"""Forward-free CPU ONNX export of the pinned MLX Qwen query scorer.

No MLX/Torch/model imports. F32 dequantized weights are deliberately unqualified:
export is not numerical parity, inference, calibration or phone qualification.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct

CHECKPOINT_SHA = 'c5e732ccb7171fb597dc7db1a1e89039af4407d1d0270ebb7e3b1dde69821950'
BASE_SHA = 'ddffab9cbc7bf6dde941c6724841eeca8981fcfa81ca20ff8efff1396326d153'
CONFIG = dict(model_type='qwen2', hidden_size=896, intermediate_size=4864,
              num_hidden_layers=24, num_attention_heads=14, num_key_value_heads=2,
              vocab_size=151936, rms_norm_eps=1e-6, rope_theta=1000000.0,
              hidden_act='silu', use_sliding_window=False)
RUNTIME = dict(id='onnxruntime-web', version='1.31.1', protocol='semantic-query-scorer.v1')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''): h.update(block)
    return h.hexdigest()


def validate_config(config):
    if any(config.get(k) != v for k, v in CONFIG.items()) or config.get('quantization') != {'group_size': 64, 'bits': 4}:
        raise ValueError('Only the pinned Qwen2 quantized architecture is supported')


class SafeFile:
    def __init__(self, path):
        self.path = Path(path)
        with self.path.open('rb') as f:
            prefix = f.read(8)
            if len(prefix) != 8: raise ValueError('Invalid tensor header')
            n = struct.unpack('<Q', prefix)[0]
            if not 2 <= n <= min(16 * 1024 * 1024, self.path.stat().st_size - 8): raise ValueError('Invalid tensor header length')
            self.header = json.loads(f.read(n))
        self.offset = 8 + n

    def array(self, key):
        import numpy as np
        item = self.header.get(key)
        types = {'F32': '<f4', 'F16': '<f2', 'U32': '<u4'}
        if not isinstance(item, dict) or item.get('dtype') not in types: raise ValueError('Missing or unsupported tensor')
        shape, bounds = item.get('shape'), item.get('data_offsets')
        if not isinstance(shape, list) or any(type(n) is not int or n <= 0 for n in shape) or not isinstance(bounds, list) or len(bounds) != 2 or any(type(n) is not int for n in bounds): raise ValueError('Invalid tensor shape/offset')
        a, b = bounds
        dtype = np.dtype(types[item['dtype']])
        if a < 0 or b - a != int(np.prod(shape)) * dtype.itemsize or self.offset + b > self.path.stat().st_size: raise ValueError('Tensor byte bounds mismatch')
        return np.memmap(self.path, dtype=dtype, mode='r', offset=self.offset + a, shape=tuple(shape))


def dequantize(packed, scales, biases, group_size=64):
    import numpy as np
    if packed.ndim != 2 or packed.dtype != np.dtype('uint32') or scales.shape != biases.shape or scales.shape != (packed.shape[0], packed.shape[1] * 8 // group_size) or packed.shape[1] * 8 % group_size: raise ValueError('Invalid MLX affine quantization')
    values = ((packed[:, :, None] >> (np.arange(8, dtype=np.uint32) * 4)) & 15).reshape(packed.shape[0], -1).astype(np.float32)
    return values * np.repeat(scales.astype(np.float32), group_size, axis=1) + np.repeat(biases.astype(np.float32), group_size, axis=1)


def merge_lora(weight, a, b, scale=20):
    import numpy as np
    if a.ndim != 2 or b.ndim != 2 or a.shape[0] != weight.shape[1] or b.shape[1] != weight.shape[0] or a.shape[1] != b.shape[0]: raise ValueError('LoRA orientation mismatch')
    return weight.astype(np.float32) + scale * (a.astype(np.float32) @ b.astype(np.float32)).T


class Graph:
    def __init__(self, output):
        import onnx
        self.onnx, self.output = onnx, Path(output)
        self.nodes, self.initializers, self.inputs = [], [], []
        self.serial = 0
        self.stream = (self.output / 'weights.bin').open('xb')

    def name(self):
        self.serial += 1
        return f'n{self.serial}'

    def input(self, name, dtype, shape):
        self.inputs.append(self.onnx.helper.make_tensor_value_info(name, dtype, shape))
        return name

    def op(self, kind, inputs, output=None, **attrs):
        output = output or self.name()
        self.nodes.append(self.onnx.helper.make_node(kind, inputs, [output], **attrs))
        return output

    def const(self, value, dtype=None):
        import numpy as np
        value = np.asarray(value, dtype=np.int64 if dtype is None else dtype)
        name = self.name()
        self.initializers.append(self.onnx.numpy_helper.from_array(value, name))
        return name

    def weight(self, name, array):
        import numpy as np
        array = np.asarray(array, dtype='<f4', order='C')
        if not np.isfinite(array).all(): raise ValueError('Nonfinite exported weight')
        offset = self.stream.tell()
        self.stream.write(array.tobytes())
        t = self.onnx.TensorProto(name=name, data_type=self.onnx.TensorProto.FLOAT, dims=array.shape, data_location=self.onnx.TensorProto.EXTERNAL)
        for k, v in [('location', 'weights.bin'), ('offset', str(offset)), ('length', str(array.nbytes))]:
            entry = t.external_data.add(); entry.key, entry.value = k, v
        self.initializers.append(t)
        return name

    def linear(self, x, weight, bias=None):
        w = self.weight(self.name(), weight.T)
        y = self.op('MatMul', [x, w])
        return y if bias is None else self.op('Add', [y, self.weight(self.name(), bias)])

    def norm(self, x, weight, eps):
        import numpy as np
        sq = self.op('Mul', [x, x])
        avg = self.op('ReduceMean', [sq, self.const([-1])], keepdims=1)
        denom = self.op('Sqrt', [self.op('Add', [avg, self.const(eps, np.float32)])])
        normalized = self.op('Div', [x, denom])
        return self.op('Mul', [normalized, weight])

    def finish(self, scores):
        self.stream.flush(); self.stream.close()
        info = self.onnx.helper.make_tensor_value_info(scores, self.onnx.TensorProto.FLOAT, ['queries'])
        graph = self.onnx.helper.make_graph(self.nodes, 'qwen-query-scorer', self.inputs, [info], self.initializers)
        model = self.onnx.helper.make_model(graph, opset_imports=[self.onnx.helper.make_opsetid('', 21)], producer_name='plasius-forward-free-export')
        model.ir_version = 10
        self.onnx.save(model, str(self.output / 'scorer.onnx'))
        # Path checker resolves external data without executing a model forward.
        self.onnx.checker.check_model(str(self.output / 'scorer.onnx'))


def build_graph(base, checkpoint, output, config):
    import numpy as np
    import onnx
    g = Graph(output)
    try:
        tokens = g.input('tokens', onnx.TensorProto.INT64, [1, 'sequence'])
        positions = g.input('query_positions', onnx.TensorProto.INT64, ['queries'])
        def array(key): return base.array(key).astype(np.float32)
        used = set()
        def matrix(key):
            value = dequantize(base.array(key + '.weight'), base.array(key + '.scales'), base.array(key + '.biases'))
            prefix = 'backbone.' + key
            if prefix + '.lora_a' in checkpoint.header:
                used.update([prefix + '.lora_a', prefix + '.lora_b'])
                value = merge_lora(value, checkpoint.array(prefix + '.lora_a'), checkpoint.array(prefix + '.lora_b'))
            return value
        h, heads, kv = config['hidden_size'], config['num_attention_heads'], config['num_key_value_heads']
        dim = h // heads
        x = g.op('Gather', [g.weight('embedding', matrix('model.embed_tokens')), tokens], axis=0)
        seq = g.op('Gather', [g.op('Shape', [tokens]), g.const(1)], axis=0)
        indices = g.op('Range', [g.const(0), seq, g.const(1)])
        phases = g.op('Mul', [g.op('Unsqueeze', [g.op('Cast', [indices], to=onnx.TensorProto.FLOAT), g.const([1])]), g.const(config['rope_theta'] ** (-np.arange(0, dim, 2, dtype=np.float32) / dim), np.float32)])
        angles = g.op('Concat', [phases, phases], axis=1)
        cos, sin = g.op('Cos', [angles]), g.op('Sin', [angles])
        causal = g.op('LessOrEqual', [g.op('Unsqueeze', [indices, g.const([0])]), g.op('Unsqueeze', [indices, g.const([1])])])
        def reshape(value, shape): return g.op('Reshape', [value, g.const(shape)])
        def rope(value):
            first = g.op('Slice', [value, g.const([0]), g.const([dim // 2]), g.const([-1])])
            second = g.op('Slice', [value, g.const([dim // 2]), g.const([dim]), g.const([-1])])
            rotated = g.op('Concat', [g.op('Neg', [second]), first], axis=3)
            return g.op('Add', [g.op('Mul', [value, cos]), g.op('Mul', [rotated, sin])])
        for layer in range(config['num_hidden_layers']):
            prefix = f'model.layers.{layer}'
            residual = x
            normalized = g.norm(x, g.weight(f'norm_in_{layer}', array(prefix + '.input_layernorm.weight')), config['rms_norm_eps'])
            projected = []
            for kind, count in [('q', heads), ('k', kv), ('v', kv)]:
                key = prefix + f'.self_attn.{kind}_proj'
                p = g.linear(normalized, matrix(key), array(key + '.bias'))
                p = g.op('Transpose', [reshape(p, [1, -1, count, dim])], perm=[0, 2, 1, 3])
                if kind != 'v': p = rope(p)
                if count != heads:
                    p = g.op('Unsqueeze', [p, g.const([2])])
                    p = g.op('Tile', [p, g.const([1, 1, heads // kv, 1, 1])])
                    # zero copies the dynamic sequence dimension from the tiled tensor.
                    shape = g.op('Concat', [g.const([1, heads]), g.op('Unsqueeze', [seq, g.const([0])]), g.const([dim])], axis=0)
                    p = g.op('Reshape', [p, shape])
                projected.append(p)
            q, k, v = projected
            attn = g.op('Div', [g.op('MatMul', [q, g.op('Transpose', [k], perm=[0, 1, 3, 2])]), g.const(np.sqrt(dim), np.float32)])
            masked = g.op('Where', [causal, attn, g.const(-1e9, np.float32)])
            attention = g.op('MatMul', [g.op('Softmax', [masked], axis=-1), v])
            joined = reshape(g.op('Transpose', [attention], perm=[0, 2, 1, 3]), [1, -1, h])
            x = g.op('Add', [residual, g.linear(joined, matrix(prefix + '.self_attn.o_proj'))])
            residual = x
            x = g.norm(x, g.weight(f'norm_post_{layer}', array(prefix + '.post_attention_layernorm.weight')), config['rms_norm_eps'])
            gate = g.linear(x, matrix(prefix + '.mlp.gate_proj'))
            up = g.linear(x, matrix(prefix + '.mlp.up_proj'))
            activated = g.op('Mul', [gate, g.op('Sigmoid', [gate])])
            x = g.op('Add', [residual, g.linear(g.op('Mul', [activated, up]), matrix(prefix + '.mlp.down_proj'))])
        x = g.norm(x, g.weight('final_norm', array('model.norm.weight')), config['rms_norm_eps'])
        x = g.op('Gather', [x, positions], axis=1)
        x = g.norm(x, g.const(1., np.float32), 1e-6)
        for index in [0, 2]:
            key = f'head.layers.{index}'
            used.update([key + '.weight', key + '.bias'])
            x = g.linear(x, checkpoint.array(key + '.weight'), checkpoint.array(key + '.bias'))
            if index == 0: x = g.op('LeakyRelu', [x], alpha=.1)
        if used != set(checkpoint.header) - {'__metadata__'}: raise ValueError('Unconsumed checkpoint tensors')
        g.op('Squeeze', [x, g.const([0, 2])], output='scores')
        g.finish('scores')

    finally:
        g.stream.close()


def export(base, checkpoint, output):
    base, checkpoint, output = Path(base), Path(checkpoint), Path(output)
    config = json.loads((base / 'config.json').read_text())
    validate_config(config)
    if digest(base / 'model.safetensors') != BASE_SHA: raise ValueError('Base weight identity mismatch')
    if digest(checkpoint) != CHECKPOINT_SHA: raise ValueError('Checkpoint identity mismatch')
    # Never overwrite or partially bless an existing export.
    output.mkdir(parents=True, exist_ok=False)
    build_graph(SafeFile(base / 'model.safetensors'), SafeFile(checkpoint), output, config)
    for filename in ['tokenizer.json', 'tokenizer_config.json']: shutil.copyfile(base / filename, output / filename)
    profile = dict(version=1, runtime=RUNTIME, checkpointSha256=CHECKPOINT_SHA, baseSha256=digest(base / 'model.safetensors'),
                   graph='scorer.onnx', weights='weights.bin', tokenizer='tokenizer.json', tokenizerConfig='tokenizer_config.json',
                   maxTokens=4096, maxQueries=256, vocabSize=151936, profile='literal-mentions',
                   precision='float32-dequantized-merged', parity='unverified', confidence=None,
                   inputs=['tokens', 'query_positions'], outputs=['scores'],
                   qualifications=dict(exportOnly=True, inference=False, physicalDevice=False, calibrated=False))
    (output / 'profile.json').write_text(json.dumps(profile, indent=2) + '\n')
    files = [dict(name=p.name, bytes=p.stat().st_size, sha256=digest(p)) for p in sorted(output.iterdir())]
    (output / 'export-receipt.json').write_text(json.dumps(dict(version=1, checkpointSha256=CHECKPOINT_SHA, actualForwards=0, files=files), indent=2) + '\n')
    return files


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True); parser.add_argument('--checkpoint', required=True); parser.add_argument('--output', required=True)
    args = parser.parse_args()
    print(json.dumps(export(args.base, args.checkpoint, args.output)))
