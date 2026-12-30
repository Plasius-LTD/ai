"""Forward-free rank-two ONNX scorer candidate. No runtime/session/model calls.

Every learned projection is preserved. Host structural inputs carry positions
and RoPE geometry only. CPU fallback is not enabled or needed by this exporter;
actual GPU partitioning, numeric parity and device feasibility remain unverified.
"""
import argparse
import json
from pathlib import Path
import shutil
from export_best import (Graph, SafeFile, dequantize, merge_lora, validate_config,
                         digest, CONFIG, CHECKPOINT_SHA, BASE_SHA)

RUNTIME = dict(id='onnxruntime-web', version='1.31.1', protocol='semantic-query-scorer.v2')
INPUTS = ['tokens', 'query_positions', 'token_positions', 'rope_cos', 'rope_sin']
FORBIDDEN_OPS = {'Shape', 'Range', 'Reshape', 'Squeeze', 'Unsqueeze', 'Tile', 'Cast'}


def inverse_frequencies():
    import numpy as np
    return (1000000.0 ** (-np.arange(0, 64, 2, dtype=np.float32) / 64)).tolist()


def validate_graph(model):
    """Structural inspection only; never executes kernels or infers outcomes."""
    import onnx
    if [x.name for x in model.graph.input] != INPUTS or [x.name for x in model.graph.output] != ['scores']:
        raise ValueError('Portable graph input/output identities differ')
    for value, dtype, expected in zip(model.graph.input,
                                     [onnx.TensorProto.INT32] * 2 + [onnx.TensorProto.FLOAT] * 3,
                                     [['sequence'], ['queries'], ['sequence', 1], ['sequence', 64], ['sequence', 64]]):
        tensor = value.type.tensor_type
        actual = [d.dim_param if d.dim_param else d.dim_value for d in tensor.shape.dim]
        if tensor.elem_type != dtype or actual != expected:
            raise ValueError('Portable structural tensor contract differs')
    output = model.graph.output[0].type.tensor_type
    if output.elem_type != onnx.TensorProto.FLOAT or [d.dim_param if d.dim_param else d.dim_value for d in output.shape.dim] != ['queries', 1]:
        raise ValueError('Portable score layout differs')
    if any(node.op_type in FORBIDDEN_OPS for node in model.graph.node):
        raise ValueError('Structural CPU operator remains in portable graph')


class PortableGraph(Graph):
    def finish(self, scores):
        self.stream.flush()
        self.stream.close()
        info = self.onnx.helper.make_tensor_value_info(scores, self.onnx.TensorProto.FLOAT, ['queries', 1])
        graph = self.onnx.helper.make_graph(self.nodes, 'qwen-query-scorer-portable', self.inputs, [info], self.initializers)
        model = self.onnx.helper.make_model(graph, opset_imports=[self.onnx.helper.make_opsetid('', 21)], producer_name='plasius-forward-free-portable-export')
        model.ir_version = 10
        validate_graph(model)
        self.onnx.save(model, str(self.output / 'scorer.onnx'))
        self.onnx.checker.check_model(str(self.output / 'scorer.onnx'))


def build_portable_graph(base, checkpoint, output, config, graph_type=PortableGraph, matrix_adapter=None):
    import numpy as np
    import onnx
    h, heads, kv = (config[k] for k in ['hidden_size', 'num_attention_heads', 'num_key_value_heads'])
    if any(type(n) is not int or n <= 0 for n in [h, heads, kv]) or h != heads * 64 or heads % kv:
        raise ValueError('Portable head geometry must retain64 dimensions and complete GQA groups')
    g = graph_type(output)
    base_used, checkpoint_used = set(), set()
    def array(key):
        base_used.add(key)
        return base.array(key)
    def matrix(key):
        packed, scales, biases = array(key + '.weight'), array(key + '.scales'), array(key + '.biases')
        value = None if matrix_adapter else dequantize(packed, scales, biases)
        a = b = None
        prefix = 'backbone.' + key
        if prefix + '.lora_a' in checkpoint.header:
            checkpoint_used.update([prefix + '.lora_a', prefix + '.lora_b'])
            a, b = checkpoint.array(prefix + '.lora_a'), checkpoint.array(prefix + '.lora_b')
            if not matrix_adapter: value = merge_lora(value, a, b)
        return matrix_adapter(packed, scales, biases, a, b) if matrix_adapter else value
    try:
        tokens = g.input('tokens', onnx.TensorProto.INT32, ['sequence'])
        queries = g.input('query_positions', onnx.TensorProto.INT32, ['queries'])
        positions = g.input('token_positions', onnx.TensorProto.FLOAT, ['sequence', 1])
        cosine = g.input('rope_cos', onnx.TensorProto.FLOAT, ['sequence', 64])
        sine = g.input('rope_sin', onnx.TensorProto.FLOAT, ['sequence', 64])
        causal = g.op('LessOrEqual', [g.op('Transpose', [positions], perm=[1, 0]), positions])
        x = g.op('Gather', [g.weight('embedding', matrix('model.embed_tokens')), tokens], axis=0)
        def sliced(value, begin, end):
            return g.op('Slice', [value, g.const([begin]), g.const([end]), g.const([1])])
        def rope(value):
            rotated = g.op('Concat', [g.op('Neg', [sliced(value, 32, 64)]), sliced(value, 0, 32)], axis=1)
            return g.op('Add', [g.op('Mul', [value, cosine]), g.op('Mul', [rotated, sine])])
        for layer in range(config['num_hidden_layers']):
            prefix = f'model.layers.{layer}'
            residual = x
            normalized = g.norm(x, g.weight(f'norm_in_{layer}', array(prefix + '.input_layernorm.weight')), config['rms_norm_eps'])
            projected = []
            for kind, count in [('q', heads), ('k', kv), ('v', kv)]:
                key = prefix + f'.self_attn.{kind}_proj'
                full = g.linear(normalized, matrix(key), array(key + '.bias'))
                projection_rope = getattr(g, 'project_rope', None)
                if kind != 'v' and projection_rope is not None:
                    full = projection_rope(full, count, cosine, sine)
                projected.append([rope(sliced(full, head * 64, (head + 1) * 64)) if kind != 'v' and projection_rope is None else sliced(full, head * 64, (head + 1) * 64) for head in range(count)])
            q, k, v = projected
            attention_heads = []
            for head in range(heads):
                key_head = head // (heads // kv)
                logits = g.op('Div', [g.op('MatMul', [q[head], g.op('Transpose', [k[key_head]], perm=[1, 0])]), g.const(8., np.float32)])
                masked = g.op('Where', [causal, logits, g.const(-1e9, np.float32)])
                attention_heads.append(g.op('MatMul', [g.op('Softmax', [masked], axis=-1), v[key_head]]))
            joined = g.op('Concat', attention_heads, axis=1)
            x = g.op('Add', [residual, g.linear(joined, matrix(prefix + '.self_attn.o_proj'))])
            residual = x
            x = g.norm(x, g.weight(f'norm_post_{layer}', array(prefix + '.post_attention_layernorm.weight')), config['rms_norm_eps'])
            gate = g.linear(x, matrix(prefix + '.mlp.gate_proj'))
            up = g.linear(x, matrix(prefix + '.mlp.up_proj'))
            activated = g.op('Mul', [gate, g.op('Sigmoid', [gate])])
            x = g.op('Add', [residual, g.linear(g.op('Mul', [activated, up]), matrix(prefix + '.mlp.down_proj'))])
        x = g.norm(x, g.weight('final_norm', array('model.norm.weight')), config['rms_norm_eps'])
        x = g.op('Gather', [x, queries], axis=0)
        x = g.norm(x, g.const(1., np.float32), 1e-6)
        for index in [0, 2]:
            key = f'head.layers.{index}'
            checkpoint_used.update([key + '.weight', key + '.bias'])
            x = g.linear(x, checkpoint.array(key + '.weight'), checkpoint.array(key + '.bias'))
            if index == 0:
                x = g.op('LeakyRelu', [x], alpha=.1)
        if base_used != set(base.header) - {'__metadata__'} or checkpoint_used != set(checkpoint.header) - {'__metadata__'}:
            raise ValueError('Unconsumed base or checkpoint tensors')
        # Rename the final learned Add rather than inserting a metadata operator.
        g.nodes[-1].output[0] = 'scores'
        g.finish('scores')
    finally:
        g.stream.close()


def export(base, checkpoint, output):
    base, checkpoint, output = Path(base), Path(checkpoint), Path(output)
    config = json.loads((base / 'config.json').read_text())
    validate_config(config)
    if digest(base / 'model.safetensors') != BASE_SHA:
        raise ValueError('Base weight identity mismatch')
    if digest(checkpoint) != CHECKPOINT_SHA:
        raise ValueError('Checkpoint identity mismatch')
    output.mkdir(parents=True, exist_ok=False)
    build_portable_graph(SafeFile(base / 'model.safetensors'), SafeFile(checkpoint), output, config)
    for filename in ['tokenizer.json', 'tokenizer_config.json']:
        shutil.copyfile(base / filename, output / filename)
    profile = dict(version=2, runtime=RUNTIME, checkpointSha256=CHECKPOINT_SHA, baseSha256=BASE_SHA,
                   graph='scorer.onnx', weights='weights.bin', tokenizer='tokenizer.json', tokenizerConfig='tokenizer_config.json',
                   maxTokens=4096, maxQueries=256, vocabSize=151936, profile='literal-mentions',
                   headDimension=64, ropeTheta=1000000.0, ropeInverseFrequencies=inverse_frequencies(), scoreLayout='queries-column',
                   precision='float32-dequantized-merged', parity='unverified', confidence=None, inputs=INPUTS, outputs=['scores'],
                   qualifications=dict(exportOnly=True, inference=False, physicalDevice=False, calibrated=False))
    (output / 'profile.json').write_text(json.dumps(profile, indent=2) + '\n')
    files = [dict(name=p.name, bytes=p.stat().st_size, sha256=digest(p)) for p in sorted(output.iterdir())]
    (output / 'export-receipt.json').write_text(json.dumps(dict(version=1, checkpointSha256=CHECKPOINT_SHA, actualForwards=0, files=files), indent=2) + '\n')
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True)
    parser.add_argument('--checkpoint', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    print(json.dumps(export(args.base, args.checkpoint, args.output)))


if __name__ == '__main__':
    main()
