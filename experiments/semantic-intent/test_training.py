"""CPU-only public tests: all array/model objects below are explicit test doubles."""
import copy
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import io
import types
import unittest
from unittest.mock import patch
import dataset
import domain
import protocol
import training
import probe_pretrained


class Tokenizer:
    def __init__(self): self.segments = []
    def encode(self, text, add_special_tokens=False):
        assert add_special_tokens is False
        self.segments.append(text)
        raw = text.encode()
        return [int.from_bytes(raw[i:i+4], 'big') for i in range(0, len(raw), 4)]


class Number(float):
    def item(self): return float(self)
    def astype(self, _): return self
    def __add__(self, x): return Number(float(self) + x)
    __radd__ = __add__
    def __sub__(self, x): return Number(float(self) - x)
    def __rsub__(self, x): return Number(x - float(self))
    def __mul__(self, x): return Number(float(self) * x)
    __rmul__ = __mul__
    def __truediv__(self, x): return Number(float(self) / x)
    def __pow__(self, x): return Number(float(self) ** x)


class DatasetTests(unittest.TestCase):
    def test_reproducible_full_inventory_and_disjoint_authored_constructions(self):
        a, b = dataset.rows('training', 128), dataset.rows('development', 96)
        self.assertEqual(a, dataset.rows('training', 128))
        self.assertNotEqual(a, dataset.rows('training', 128, 18))
        training.verify_split(a, b)
        inventory = dataset.inventory()
        self.assertEqual(set(inventory['templates']['training']), set(r['constructionFamily'] for r in a))
        self.assertEqual(set(inventory['templates']['development']), set(r['constructionFamily'] for r in b))
        self.assertEqual(inventory['dynamicResourceDefinitions'], dataset.resource_definitions(dataset.CUSTOM_RESOURCES))
        for row in a + b:
            packet = row['packet']; body = json.loads(packet['context'].split('\n', 1)[1])
            self.assertEqual(set(body), {'vocabulary', 'characterContext', 'originalRequest'})
            self.assertNotIn(row['id'], packet['context'])
            self.assertNotIn(row['constructionFamily'], packet['context'])
            self.assertEqual(body['characterContext'], dataset.CHARACTER)
            self.assertEqual(len(body['vocabulary']['concepts']), 2)
            self.assertIn(row['goldFields']['resource'], body['vocabulary']['resources'])
            if row['goldFields']['mode'] == 'act':
                self.assertNotEqual(row['goldFields']['resource'], row['goldFields']['forbidden'])
            else:
                self.assertEqual({k: v for k, v in row['goldFields'].items() if k not in ('mode','unresolved')}, {k: v for k, v in dataset.DEFAULTS.items() if k not in ('mode','unresolved')})
        for args in [('typo', 10), ('training', 0), ('training', True)]:
            with self.assertRaises(ValueError): dataset.rows(*args)

    def test_conflicting_observations_and_incomplete_gold_rejected(self):
        first = dataset.rows('training', 8)[0]
        other = copy.deepcopy(first); other['goldFields']['strength'] = '9' if first['goldFields']['strength'] != '9' else '8'
        other['goldIntent'] = domain.assemble(other['goldFields'])
        other['packet']['groups'].reverse()
        for g in other['packet']['groups']: g['choices'].reverse()
        with self.assertRaisesRegex(ValueError, 'Conflicting'): dataset.validate_rows([first, other])
        for corrupt in ['absent', 'IR', 'leak', 'field']:
            row = copy.deepcopy(first)
            if corrupt == 'absent': row['goldFields']['resource'] = 'unknown'
            if corrupt == 'field': del row['goldFields']['target']
            if corrupt == 'IR': row['goldIntent']['mode'] = 'wait'
            if corrupt == 'leak': row['packet']['context'] += row['id']
            with self.assertRaises(ValueError): dataset.validate_rows([row])
        with self.assertRaises(ValueError): training.verify_split([first], [first])
        with self.assertRaises(ValueError): training.verify_split([], [first])

    def test_immutable_dataset_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / 'data'
            manifest = dataset.write_dataset(dest, 32, 24)
            self.assertEqual(manifest['partitions']['training']['rows'], 32)
            self.assertFalse(manifest['trainingReady'])
            self.assertFalse(manifest['tokenizerAudited'])
            for name, digest in manifest['files'].items(): self.assertEqual(training.sha(dest / name), digest)
            self.assertEqual(protocol.digest(dataset.inventory()), manifest['inventoryDigest'])
            with self.assertRaises(FileExistsError): dataset.write_dataset(dest, 32, 24)


class PreparationTests(unittest.TestCase):
    def test_all_groups_labels_positions_and_full_source_are_preserved(self):
        rows = dataset.rows('training', 16)
        tokenizer = Tokenizer(); encoded = training.prepare(rows, tokenizer)
        self.assertEqual(tokenizer.segments[0], rows[0]['packet']['context'])
        for row, prepared in zip(rows, encoded):
            self.assertEqual(prepared['pack'], protocol.pack(row['packet'], Tokenizer()))
            self.assertEqual(len(prepared['labels']), 11)
            for g, (a,b), label in zip(row['packet']['groups'], prepared['pack']['ranges'], prepared['labels']):
                self.assertTrue(a <= label < b)
                self.assertEqual(g['choices'][label-a], row['goldFields'][g['id']])
        batch = training.collate(encoded[:4])
        self.assertEqual(len(batch['tokens']), 4)
        self.assertTrue(all(len(r) == len(batch['tokens'][0]) for r in batch['tokens']))
        self.assertTrue(all(sum(v) == len(e['pack']['positions']) for v,e in zip(batch['valid'], encoded)))
        self.assertEqual(batch['labels'], [e['labels'] for e in encoded[:4]])

    def test_family_observation_and_token_split_guards(self):
        a, b = dataset.rows('training', 8), dataset.rows('development', 6)
        x, y = training.prepare(a, Tokenizer()), training.prepare(b, Tokenizer())
        training.verify_split(a,b,x,y)
        with self.assertRaises(ValueError): training.verify_split(a,b,x,None)
        y[0]['pack']['tokens'] = x[0]['pack']['tokens']
        with self.assertRaisesRegex(ValueError,'token sequence'): training.verify_split(a,b,x,y)
        # A tokenizer collision cannot silently produce contradictory labels.
        class Lossy:
            def encode(self, text, add_special_tokens=False): return [1]
        one = copy.deepcopy(a[0]); two = copy.deepcopy(a[0])
        two['packet']['context'] += ' Another explicitly different original request.'
        two['goldFields']['strength'] = '2' if one['goldFields']['strength'] != '2' else '3'
        two['goldIntent'] = domain.assemble(two['goldFields'])
        with self.assertRaisesRegex(ValueError,'encoded observation'): training.prepare([one,two],Lossy())
        two=copy.deepcopy(one);two['packet']['groups'][0]['choices'].reverse()
        with self.assertRaisesRegex(ValueError,'encoded observation'): training.prepare([one,two],Lossy())

    def test_batch_corruption_and_cap_never_truncates(self):
        row = training.prepare(dataset.rows('training',8),Tokenizer())[0]
        for corruption in ['label','last','ranges','tokens','count','negative','position']:
            c = copy.deepcopy(row)
            if corruption == 'label': c['labels'][0] = c['pack']['ranges'][0][1]
            if corruption == 'last': c['pack']['positions'][-1] -= 1
            if corruption == 'ranges': c['pack']['ranges'][0][0] += 1
            if corruption == 'tokens': c['maxTokens'] = 1
            if corruption == 'count': c['labels'].pop()
            if corruption == 'negative': c['pack']['tokens'][0] = -1
            if corruption == 'position': c['pack']['positions'][0] = 0
            with self.assertRaises(ValueError): training.collate([c])
        with self.assertRaises(ValueError): training.collate([])
        c=copy.deepcopy(row);c['maxTokens']=4000
        with self.assertRaises(ValueError): training.collate([row,c])
        original=dataset.rows('training',8)[0];original['packet']['maxTokens']=2
        with self.assertRaisesRegex(ValueError,'truncate'): training.prepare([original],Tokenizer())


class OptimizationTests(unittest.TestCase):
    def test_grouped_loss_is_not_global_softmax_and_uses_one_forward(self):
        values=[[0.,math.log(3),100.,100.,100.]]
        ranges=[[[0,2],[2,5]]]; labels=[[1,2]]
        expected=(-math.log(.75)+math.log(3))/2
        self.assertAlmostEqual(training.python_grouped_loss(values,ranges,labels),expected)
        shifted=[[x+900 if i<2 else x-800 for i,x in enumerate(values[0])]]
        self.assertAlmostEqual(training.python_grouped_loss(shifted,ranges,labels),expected)
        calls=[]
        def model(*batch): calls.append(batch);return values
        batch={'tokens':[[1,2]],'positions':[[1]],'valid':[[True]],'ranges':ranges[0:1],'labels':labels}
        loss=training.forward_grouped(model,batch,lambda x:x,lambda x: max(x)+math.log(sum(math.exp(y-max(x)) for y in x)),lambda x:sum(x)/len(x))
        self.assertEqual(len(calls),1);self.assertAlmostEqual(loss,expected)
        for scores,groups,gold in [([],ranges,labels),(values,[],labels),(values,ranges,[[]]),(values,ranges,[[2,2]]),(values,[],[])]:
            with self.assertRaises(ValueError):training.python_grouped_loss(scores,groups,gold)
        with self.assertRaises(ValueError): training.python_grouped_loss([[float('nan'),0]],[[[0,2]]],[[0]])

    def test_bias_corrected_adamw_and_clipping(self):
        cfg={**training.OPTIMIZER,'learningRate':.01,'weightDecay':.1,'clipNorm':100}
        p,state,audit=training.adamw_step({'w':2.},{'w':.5},{},1,cfg)
        self.assertAlmostEqual(p['w'],2*(1-.01*.1)-.01*.5/(.5+1e-8))
        self.assertEqual(audit['gradientNormBeforeClip'],.5)
        clipped,_,audit=training.adamw_step({'w':2.},{'w':5.},{},1,{**cfg,'clipNorm':1})
        self.assertEqual(audit['clipScale'],.2)
        self.assertAlmostEqual(clipped['w'],2*(1-.01*.1)-.01/(1+1e-8))
        p2,s2,_=training.adamw_step(p,{'w':.25},state,2,cfg)
        m=.9*state['w'][0]+.1*.25;v=.999*state['w'][1]+.001*.25**2
        expected=p['w']*(1-.01*.1)-.01*(m/(1-.9**2))/(math.sqrt(v/(1-.999**2))+1e-8)
        self.assertAlmostEqual(p2['w'],expected)
        for params in [(0,cfg), (1,{**cfg,'beta1':1}), (1,{**cfg,'learningRate':0})]:
            with self.assertRaises(ValueError):training.adamw_step({'w':1},{'w':1},{},params[0],params[1])
        with self.assertRaises(ValueError):training.adamw_step({'w':1},{'other':1},{},1,cfg)
        with self.assertRaises(ValueError):training.adamw_step({'w':1},{'w':float('nan')},{},1,cfg)

    def test_reproducible_batch_plan_all_epochs_and_invalid_config(self):
        a=training.plan_batches(8,20,4,17)
        self.assertEqual(a,training.plan_batches(8,20,4,17))
        self.assertNotEqual(a,training.plan_batches(8,20,4,18))
        self.assertEqual(set(a[0]+a[1]),set(range(8)))
        self.assertTrue(all(len(row)==4 for row in a))
        for args in [(0,2,1,17),(2,2,3,17),(2,True,1,17)]:
            with self.assertRaises(ValueError): training.plan_batches(*args)

    def test_raw_metrics_never_remap_inactive_fields_or_hide_ties(self):
        records=dataset.rows('training',8)
        scores=[]
        for row in records:
            flat=[]
            for g in row['packet']['groups']: flat.extend(2 if c==row['goldFields'][g['id']] else 0 for c in g['choices'])
            scores.append(flat)
        result=training.metrics(records,scores)
        self.assertEqual(result['exactFields'],8);self.assertEqual(result['exactIR'],8)
        self.assertFalse(result['qualified']);self.assertFalse(result['confidenceFit'])
        inactive=next(i for i,r in enumerate(records) if r['goldFields']['mode']=='wait')
        offset=0
        for g in records[inactive]['packet']['groups']:
            if g['id']=='strength':
                scores[inactive][offset:offset+len(g['choices'])]=[5 if c=='8' else 0 for c in g['choices']]
            offset+=len(g['choices'])
        result=training.metrics(records,scores)
        self.assertEqual(result['exactFields'],7);self.assertEqual(result['exactIR'],8)
        scores[0]=[0]*len(scores[0]);result=training.metrics(records,scores)
        self.assertEqual(result['unresolved'],1);self.assertEqual(result['exactFields'],6)
        with self.assertRaises(ValueError):training.metrics(records,[])


def hermetic_architecture(test, root):
    """CPU-test source identity only; never a replacement for admitted factory."""
    stub = root / 'cpu-architecture-stub.py'
    stub.write_text('raise RuntimeError("CPU source stub must never construct a model")\n')
    files = [training.HERE / name for name in ['domain.py','protocol.py','dataset.py','training.py']] + [stub]
    test.enterContext(patch.object(training, 'FACTORY', stub))
    test.enterContext(patch.object(training, 'SOURCE_FILES', files))
    return stub


class AdmissionTests(unittest.TestCase):
    def make(self, root):
        hermetic_architecture(self,root)
        data=root/'data';dataset.write_dataset(data,16,12)
        base=root/'base';base.mkdir();(base/'public-model-stub').write_text('No actual model, CPU test only.')
        config=training.proposed_config(data,base);config['updates']=2;config['batchSize']=2
        admission={'sourceDigest':protocol.digest(config['sourceFiles']),'dataDigest':protocol.digest(config['dataFiles']), 'configDigest':protocol.digest(config),'baseFiles':{'public-model-stub':training.sha(base/'public-model-stub')},'resourceAdmissionId':'synthetic-test-no-resource-authority','purpose':'public-semantic-factor-pilot'}
        return config,admission

    def test_hermetic_fixture_never_reads_unavailable_adjacent_factory(self):
        real_factory = training.FACTORY
        original = Path.read_bytes
        def guarded(path):
            if path == real_factory:
                raise FileNotFoundError('Adjacent fixture deliberately unavailable')
            return original(path)
        with tempfile.TemporaryDirectory() as td, patch.object(Path,'read_bytes',guarded):
            config, admission = self.make(Path(td))
            self.assertNotIn(str(real_factory),config['sourceFiles'])
            self.assertIn('cpu-architecture-stub.py',str(training.FACTORY))
            training.verify_admission(config,admission)

    def test_imports_and_denied_execution_never_import_mlx(self):
        result=subprocess.run([sys.executable,'-c',"import sys,training,dataset; assert not any(x=='mlx' or x.startswith('mlx.') or x=='mlx_lm' or x.startswith('mlx_lm.') for x in sys.modules)"],cwd=training.HERE,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        with patch.object(training.importlib.util,'spec_from_file_location',side_effect=AssertionError('no model import')):
            with self.assertRaises(RuntimeError): training.run_training({},None,'must-not-exist')

    def test_source_data_config_base_admission_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            config,admission=self.make(Path(td))
            training.verify_admission(config,admission)
            for key in admission:
                c=copy.deepcopy(admission);c[key]='' if key=='resourceAdmissionId' else 'wrong'
                with self.assertRaises(RuntimeError):training.verify_admission(config,c)
            c=copy.deepcopy(config);c['sourceFiles'][str(training.HERE/'training.py')]='0'*64
            a={**admission,'sourceDigest':protocol.digest(c['sourceFiles']),'configDigest':protocol.digest(c)}
            with self.assertRaisesRegex(RuntimeError,'source or contract'):training.verify_admission(c,a)
            (Path(config['base'])/'extra').write_text('not admitted')
            with self.assertRaisesRegex(RuntimeError,'Incomplete local base'):training.verify_admission(config,admission)
            (Path(config['base'])/'extra').unlink()
            (Path(config['dataRoot'])/'training.jsonl').write_text('drift')
            with self.assertRaisesRegex(RuntimeError,'Data drift'):training.verify_admission(config,admission)

    def test_cpu_double_executes_actual_training_orchestration_and_failed_forward_count(self):
        for passes in [1,2]:
            with self.subTest(passes=passes),tempfile.TemporaryDirectory() as td:
                root=Path(td);config,admission=self.make(root)
                class Backbone:
                    def __call__(self):return Number(0)
                class Model:
                    def __init__(self):self.backbone=types.SimpleNamespace(model=Backbone());self.p={'w':Number(1)}
                    def train(self):pass
                    def trainable_parameters(self):return self.p
                    def parameters(self):return self.p
                    def update(self,p):self.p=p
                model=Model()
                core=types.ModuleType('mlx.core');core.float32='float32';core.array=lambda x:x;core.sqrt=lambda x:Number(math.sqrt(x));core.sum=lambda x:Number(x);core.all=lambda x:Number(bool(x));core.isfinite=math.isfinite;core.eval=lambda *x:None;core.clear_cache=lambda:None
                core.save_safetensors=lambda path,p:Path(path).write_text(json.dumps(p))
                neural=types.ModuleType('mlx.nn')
                def value_grad(network,loss):
                    def run(n,b):
                        for _ in range(passes):n.backbone.model()
                        return Number(.1),{'w':Number(.5)}
                    return run
                neural.value_and_grad=value_grad
                utils=types.ModuleType('mlx.utils');utils.tree_flatten=lambda p:list(p.items());utils.tree_unflatten=dict
                class Loader:
                    def exec_module(self,module):module.build_scorer=lambda *args:(model,Tokenizer())
                spec=types.SimpleNamespace(loader=Loader())
                with patch.dict(sys.modules,{'mlx':types.ModuleType('mlx'),'mlx.core':core,'mlx.nn':neural,'mlx.utils':utils}),patch.object(training.importlib.util,'spec_from_file_location',return_value=spec),patch.object(training.importlib.util,'module_from_spec',return_value=types.SimpleNamespace()):
                    if passes==1:
                        result=training.run_training(config,admission,root/'run')
                        self.assertEqual(result['completedUpdates'],2);self.assertFalse(result['developmentEvaluated'])
                        lines=training.read_rows(root/'run/updates.jsonl');self.assertEqual(len(lines),2)
                        self.assertTrue(all(r['actualBackbonePythonForwards']==1 and r['supervisedFieldDecisions']==22 for r in lines))
                        self.assertEqual(result['modelSha256'],training.sha(root/'run/model.safetensors'))
                    else:
                        with self.assertRaisesRegex(RuntimeError,'exactly one backbone'):training.run_training(config,admission,root/'run')
                        self.assertEqual(json.loads((root/'run/completion.json').read_text())['completedUpdates'],0)
                self.assertIsNone(sys.getprofile())

class ProbeCpuTests(unittest.TestCase):
    """Control-flow coverage only: never substitutes for actual probe evidence."""
    def test_resource_checks_empty_loaded_ollama_and_foreign_workers(self):
        for models, processes, error in [([], 'PID COMM\n500 python\n600 node', False), ([{'name':'loaded'}], 'PID COMM', True), ([], 'PID COMM\n500 python\n601 python3', True), ([], 'PID COMM\n602 ollama_llama_server', True)]:
            with self.subTest(models=models,processes=processes), patch.object(probe_pretrained.urllib.request,'urlopen',return_value=io.StringIO(json.dumps({'models':models}))), patch.object(probe_pretrained.subprocess,'check_output',return_value=processes), patch.object(probe_pretrained.os,'getpid',return_value=500):
                if error:
                    with self.assertRaises(RuntimeError):probe_pretrained.resources()
                else:
                    self.assertEqual(probe_pretrained.resources()['ollamaModels'],[])

    def doubles(self,tied=True,multi_token=False):
        class Vector:
            def __init__(self,values):self.values=values
            def __sub__(self,other):return Vector([a-b for a,b in zip(self.values,other.values)])
            def tolist(self):return self.values
        class Matrix:
            def __init__(self,rows):self.rows=rows
            def __getitem__(self,index):return Vector([row[index[1]] for row in self.rows])
        class Directions:
            @property
            def T(self):return self
            def astype(self,_):return self
        class Queries:
            def __init__(self,n):self.n=n
            def astype(self,_):return self
            def __matmul__(self,_):return Matrix([[float(i),0.] for i in range(self.n)])
        class Hidden:
            def __getitem__(self,index):return Queries(len(index[1]))
        class Backbone:
            def __init__(self):self.calls=0
            def __call__(self,tokens):self.calls+=1;return Hidden()
            def embed_tokens(self,_):return Directions()
        class Token(Tokenizer):
            def encode(self,text,add_special_tokens=False):
                if text in ['Yes','No']:return [1,2] if multi_token else [1 if text=='Yes' else 2]
                return super().encode(text,add_special_tokens)
        network=types.SimpleNamespace(args=types.SimpleNamespace(tie_word_embeddings=tied),model=Backbone(),eval=lambda:None,parameters=lambda:{})
        core=types.ModuleType('mlx.core');core.array=lambda x:x;core.float32='float32';core.eval=lambda *x:None;core.clear_cache=lambda:None
        library=types.ModuleType('mlx_lm');library.load=lambda path:(network,Token())
        return network,{'mlx':types.ModuleType('mlx'),'mlx.core':core,'mlx_lm':library}

    def test_existing_probe_output_refused_before_model_import(self):
        with tempfile.TemporaryDirectory() as td, patch.object(sys,'argv',['probe','--model',td,'--output',td]):
            with self.assertRaisesRegex(RuntimeError,'Never overwrite'):probe_pretrained.main()

    def test_probe_main_retains_all_four_cpu_double_outcomes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);base=root/'base';base.mkdir();(base/'public-stub').write_text('CPU double only')
            network,modules=self.doubles();dest=root/'run'
            with patch.dict(sys.modules,modules),patch.object(sys,'argv',['probe','--model',str(base),'--output',str(dest)]),patch.object(probe_pretrained,'resources',return_value={'syntheticCPUCheck':True}) as resource,patch('builtins.print'):
                probe_pretrained.main()
            rows=training.read_rows(dest/'raw.jsonl');summary=json.loads((dest/'summary.json').read_text())
            self.assertEqual(len(rows),4);self.assertEqual(network.model.calls,4);self.assertEqual(resource.call_count,5)
            self.assertTrue(all(r['packet']['budgetMs']==250 and r['backbonePasses']==1 and r['qualified'] is False and r['binding'] is None and r['confidence'] is None for r in rows))
            self.assertEqual(summary['cases'],4);self.assertFalse(summary['fitCreated']);self.assertFalse(summary['qualified'])
            self.assertEqual(summary['exact'],0)  # Deliberately wrong public CPU double, not actual pretrained evidence.
            for r in rows:self.assertEqual(r['text'],json.loads(r['packet']['context'].split('\n',2)[2])['originalRequest'])

    def test_tied_base_and_single_answer_direction_guards(self):
        for tied,multi in [(False,False),(True,True)]:
            with self.subTest(tied=tied,multi=multi),tempfile.TemporaryDirectory() as td:
                root=Path(td);base=root/'base';base.mkdir();(base/'public-stub').write_text('CPU double only')
                network,modules=self.doubles(tied,multi)
                with patch.dict(sys.modules,modules),patch.object(sys,'argv',['probe','--model',str(base),'--output',str(root/'run')]),patch.object(probe_pretrained,'resources',return_value={'syntheticCPUCheck':True}):
                    with self.assertRaises(RuntimeError):probe_pretrained.main()
                self.assertEqual(network.model.calls,0)

if __name__=='__main__':unittest.main()
