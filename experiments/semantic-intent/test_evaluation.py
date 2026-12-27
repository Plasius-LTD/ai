"""Public development evaluator tests; lightweight doubles, never GPU evidence."""
import copy
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import sys
import dataset
import domain
import protocol
import training
import evaluate_checkpoint as evaluation
from test_training import Tokenizer, Number, hermetic_architecture


class EvaluationTests(unittest.TestCase):
    def checkpoint(self,root):
        hermetic_architecture(self,root)
        data=root/'data';dataset.write_dataset(data,16,12)
        base=root/'base';base.mkdir();(base/'public-stub').write_text('CPU double only')
        cfg=training.proposed_config(data,base);cfg['updates']=2;cfg['batchSize']=2
        pilot={'sourceDigest':protocol.digest(cfg['sourceFiles']),'dataDigest':protocol.digest(cfg['dataFiles']),'configDigest':protocol.digest(cfg),'baseFiles':{'public-stub':training.sha(base/'public-stub')},'resourceAdmissionId':'synthetic-training-not-authority','purpose':'public-semantic-factor-pilot'}
        checkpoint=root/'checkpoint';checkpoint.mkdir()
        for name,value in [('config',cfg),('admission',pilot),('completion',{'completedUpdates':2,'plannedUpdates':2,'checkpointWritten':True,'developmentEvaluated':False,'qualified':False}),('token-audit',{'trainingRows':16,'developmentRows':12,'maxTrainingTokens':1400,'maxDevelopmentTokens':1400,'truncated':0,'backbonePasses':0}),('batch-plan',training.plan_batches(16,2,2,17))]:
            (checkpoint/(name+'.json')).write_text(json.dumps(value))
        (checkpoint/'model.safetensors').write_text(json.dumps({'w':1.}))
        meta={'version':training.VERSION,'variant':'lora4-r8-mlp','completedUpdates':2,'seed':17,'initialTrainableKeys':['w'],'sourceDigest':pilot['sourceDigest'],'dataDigest':pilot['dataDigest'],'configDigest':pilot['configDigest'],'baseFiles':pilot['baseFiles'],'modelSha256':training.sha(checkpoint/'model.safetensors'),'tokenAuditDigest':training.sha(checkpoint/'token-audit.json'),'batchPlanDigest':training.sha(checkpoint/'batch-plan.json'),'optimizer':cfg['optimizer'],'groupedFields':[g['id'] for g in domain.groups()],'developmentEvaluated':False,'qualified':False}
        (checkpoint/'checkpoint-metadata.json').write_text(json.dumps(meta))
        source=evaluation.sources()
        admission={'purpose':'public-semantic-factor-development','resourceAdmissionId':'synthetic-dev-not-authority','sourceFiles':source,'sourceDigest':protocol.digest(source),'configDigest':protocol.digest(cfg),'dataDigest':protocol.digest(cfg['dataFiles']),'baseFiles':pilot['baseFiles'],'checkpointMetadataSha256':training.sha(checkpoint/'checkpoint-metadata.json'),'checkpointWeightsSha256':training.sha(checkpoint/'model.safetensors')}
        return cfg,admission,checkpoint

    def test_hermetic_evaluator_never_reads_unavailable_adjacent_factory(self):
        real_factory=training.FACTORY;original=Path.read_bytes
        def guarded(path):
            if path==real_factory:raise FileNotFoundError('Adjacent fixture deliberately unavailable')
            return original(path)
        with tempfile.TemporaryDirectory() as td,patch.object(Path,'read_bytes',guarded):
            cfg,a,cp=self.checkpoint(Path(td))
            self.assertNotIn(str(real_factory),a['sourceFiles'])
            evaluation.verify(cfg,a,cp)

    def test_admission_metadata_and_completed_checkpoint_links(self):
        with tempfile.TemporaryDirectory() as td:
            cfg,a,cp=self.checkpoint(Path(td));m=evaluation.verify(cfg,a,cp)
            self.assertEqual(m['completedUpdates'],2)
            for key in a:
                other=copy.deepcopy(a);other[key]='' if key=='resourceAdmissionId' else 'wrong'
                with self.assertRaises((RuntimeError,ValueError)):evaluation.verify(cfg,other,cp)
            for artifact,update in [('completion.json',{'completedUpdates':1}),('checkpoint-metadata.json',{'configDigest':'0'*64}),('token-audit.json',{'truncated':1}),('batch-plan.json',[])]:
                p=cp/artifact;old=p.read_bytes();value=json.loads(old)
                if isinstance(update,dict):value.update(update)
                else:value=update
                p.write_text(json.dumps(value))
                with self.assertRaises(RuntimeError):evaluation.verify(cfg,a,cp)
                p.write_bytes(old)
            (cp/'model.safetensors').write_text('drift')
            with self.assertRaises(RuntimeError):evaluation.verify(cfg,a,cp)

    def test_weight_keys_shapes_and_finiteness_are_strict(self):
        class P:
            shape=(2,)
            dtype='float32'
        expected={'w':P()}
        finite=lambda p:True
        evaluation.validate_weights(expected,{'w':P()},['w'],finite)
        for loaded,names,predicate in [({'x':P()},['w'],finite),({'w':P()},['x'],finite),({'w':types.SimpleNamespace(shape=(3,),dtype='float32')},['w'],finite),({'w':P()},['w'],lambda p:False),({'w':types.SimpleNamespace(shape=(2,),dtype='float16')},['w'],finite)]:
            with self.assertRaises(RuntimeError):evaluation.validate_weights(expected,loaded,names,predicate)

    def test_scores_errors_ties_timeouts_and_ir_remain_literal(self):
        rows=dataset.rows('development',6);raw=[];forward_calls=[]
        def forward(packed):
            index=len(forward_calls);forward_calls.append(packed)
            values=[]
            for g in rows[index]['packet']['groups']:
                values.extend(10. if c==rows[index]['goldFields'][g['id']] else 0. for c in g['choices'])
            if index==1:values=[0.]*len(values)
            if index==2:raise RuntimeError('explicit CPU test error')
            return {'scores':values,'actualBackbonePythonForwards':1}
        class Clock:
            n=0
            def __call__(self):self.n+=1;return self.n*.000001
        result=evaluation.evaluate_rows(rows,Tokenizer(),forward,raw.append,Clock())
        self.assertEqual(len(raw),6);self.assertEqual(len(forward_calls),6)
        self.assertEqual(result['exactFields'],4);self.assertEqual(result['exactIR'],4)
        self.assertEqual(result['errorRows'],2);self.assertEqual(raw[1]['scores'],[0.]*len(raw[1]['scores']))
        self.assertIn('explicit CPU test error',raw[2]['error'])
        self.assertTrue(all(r['packet']==row['packet'] and r['goldFields']==row['goldFields'] for r,row in zip(raw,rows)))
        self.assertTrue(all(r['confidence'] is None and r['qualified'] is False for r in raw))
        self.assertTrue(all(r['inputTokens']>0 and r['contextTokens']>0 for r in raw))
        # A score result arriving late stays raw and cannot satisfy on-time gates.
        tick=[0.]
        def clock():tick[0]+=.1;return tick[0]
        late=[]
        result=evaluation.evaluate_rows(rows[:1],Tokenizer(),lambda p:{'scores':list(range(len(p['positions']))),'actualBackbonePythonForwards':1},late.append,clock)
        self.assertEqual(result['lateRows'],1);self.assertFalse(late[0]['onTime'])
        self.assertFalse(result['qualified'])
        failed=[]
        def failed_forward(p):raise evaluation.ForwardFailure('measured failure after forward',1)
        result=evaluation.evaluate_rows(rows[:1],Tokenizer(),failed_forward,failed.append)
        self.assertEqual(failed[0]['actualBackbonePythonForwards'],1)
        self.assertEqual(result['actualBackbonePythonForwards'],1)
        self.assertEqual(result['errorRows'],1)

    def test_no_warmup_each_row_retokenizes_and_incorrect_backbone_count_fails(self):
        rows=dataset.rows('development',6);tokenizer=Tokenizer();raw=[];calls=[]
        def forward(p):calls.append(p);return {'scores':list(range(len(p['positions']))),'actualBackbonePythonForwards':2}
        result=evaluation.evaluate_rows(rows,tokenizer,forward,raw.append)
        self.assertEqual(len(calls),6);self.assertEqual(result['errorRows'],6)
        self.assertEqual(sum(s==r['packet']['context'] for s in tokenizer.segments for r in rows),6)
        self.assertTrue(all(r['actualBackbonePythonForwards']==2 for r in raw))

    def test_cpu_run_loads_only_compatible_new_checkpoint_and_keeps_epochs(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);cfg,a,cp=self.checkpoint(root)
            class Parameter(Number):
                shape=()
                dtype='float32'
            class Backbone:
                def __call__(self,tokens):return None
            class Array(list):
                def tolist(self):return list(self)
                def __getitem__(self,item):
                    if isinstance(item,tuple):return self[item[0]][item[1]]
                    value=super().__getitem__(item)
                    return Array(value) if isinstance(item,slice) else value
            class Model:
                def __init__(self):self.backbone=types.SimpleNamespace(model=Backbone());self.p={'w':Parameter(0)};self.calls=0;self.loaded=False;self.fail=False
                def trainable_parameters(self):return self.p
                def parameters(self):return self.p
                def load_weights(self,values,strict):self.p=dict(values);self.loaded=True;assert strict is False
                def eval(self):pass
                def __call__(self,tokens,positions,valid):
                    assert self.loaded
                    self.calls+=1;self.backbone.model(tokens)
                    if self.fail:raise RuntimeError('CPU error after actual profiled call')
                    return Array([Array(float(i) for i in range(len(positions[0])))])
            model=Model();core=types.ModuleType('mlx.core');core.array=lambda x:x;core.eval=lambda *x:None;core.all=lambda x:Number(bool(x));core.isfinite=lambda x:x==x;core.clear_cache=lambda:None
            core.load=lambda path:{k:Parameter(v) for k,v in json.loads(Path(path).read_text()).items()}
            utils=types.ModuleType('mlx.utils');utils.tree_flatten=lambda p:list(p.items())
            class Loader:
                def exec_module(self,module):module.build_scorer=lambda *args:(model,Tokenizer())
            spec=types.SimpleNamespace(loader=Loader())
            with patch.dict(sys.modules,{'mlx':types.ModuleType('mlx'),'mlx.core':core,'mlx.utils':utils}),patch.object(evaluation.importlib.util,'spec_from_file_location',return_value=spec),patch.object(evaluation.importlib.util,'module_from_spec',return_value=types.SimpleNamespace()):
                summary=evaluation.run(cfg,a,cp,root/'eval')
                self.assertEqual(summary['rows'],12);self.assertEqual(model.calls,12);self.assertTrue(summary['completeDevelopment'])
                self.assertFalse(summary['qualified']);self.assertTrue(summary['sourceIntegrityAfter'])
                self.assertEqual(len(training.read_rows(root/'eval/raw.jsonl')),12)
                with self.assertRaises(FileExistsError):evaluation.run(cfg,a,cp,root/'eval')
                model.fail=True
                failed=evaluation.run(cfg,a,cp,root/'eval-failure')
                self.assertEqual(failed['errorRows'],12)
                self.assertEqual(failed['actualBackbonePythonForwards'],12)
                self.assertEqual(failed['unknownBackboneCountRows'],0)
                self.assertTrue(all(r['actualBackbonePythonForwards']==1 and r['error'] for r in training.read_rows(root/'eval-failure/raw.jsonl')))
            self.assertIsNone(sys.getprofile())

if __name__=='__main__':unittest.main()
