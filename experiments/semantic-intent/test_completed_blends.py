"""Requirements-first complete-population contracts; no model-quality evidence."""
import copy
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import completed_blends as full
import context_probe as probe
from test_training import Tokenizer


class CompletedBlendTests(unittest.TestCase):
    def population(self,root):
        data=root/'data';data.mkdir();stage=root/'parent';stage.mkdir();evaluation=stage/'evaluate-padded';evaluation.mkdir()
        source=[{'id':str(i),'packet':{},'goldFields':{'mode':'wait'},'goldIntent':{'mode':'wait'}} for i in range(3000)]
        raw=[{**r,'rawIntent':r['goldIntent'],'exactIR':True,'actualBackbonePythonForwards':1,'error':None,'timedOut':False,'elapsedMs':1.,'onTime':True,'confidence':None,'binding':None,'qualified':False} for r in source]
        (data/'development.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in source));(evaluation/'raw.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in raw))
        summary={'rows':3000,'expectedDevelopmentRows':3000,'completeDevelopment':True,'sourceIntegrityAfter':True,'qualified':False,'rawSha256':probe.sha(evaluation/'raw.jsonl'),'checkpointWeightsSha256':'CPU-only','exactIR':3000,'errorRows':0,'lateRows':0,'noWarmup':True,'noRetries':True,'noScoreCache':True,'paddingBucket':32}
        probe.write(evaluation/'summary.json',summary)
        for phase in ['train','evaluate-padded']:probe.write(stage/(phase+'-execution.json'),{'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True})
        f=types.SimpleNamespace(training=types.SimpleNamespace(read_rows=lambda p:[json.loads(x) for x in Path(p).read_text().splitlines()]))
        return stage,{'dataRoot':str(data)},f,raw,summary
    def test_full_parent_result_requires_exact_population_counters_hash_and_owned_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);stage,cfg,f,raw,s=self.population(root)
            result,good=full.full_result(stage,cfg,{'modelSha256':'CPU-only'},f)
            self.assertEqual(result['rows'],3000);self.assertEqual(len(good),3000)
            for key,value in [('rows',60),('rawSha256','drift'),('exactIR',2999),('noWarmup',False)]:
                probe.write(stage/'evaluate-padded/summary.json',{**s,key:value})
                with self.assertRaises(ValueError):full.full_result(stage,cfg,{'modelSha256':'CPU-only'},f)
            probe.write(stage/'evaluate-padded/summary.json',s)
            receipt=stage/'train-execution.json';old=probe.read(receipt);probe.write(receipt,{**old,'cleanupSucceeded':False})
            with self.assertRaises(ValueError):full.full_result(stage,cfg,{'modelSha256':'CPU-only'},f)
            probe.write(receipt,old)
            raw[0]['rawIntent']={'mode':'act'};(stage/'evaluate-padded/raw.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in raw));probe.write(stage/'evaluate-padded/summary.json',{**s,'rawSha256':probe.sha(stage/'evaluate-padded/raw.jsonl')})
            with self.assertRaises(ValueError):full.full_result(stage,cfg,{'modelSha256':'CPU-only'},f)
    def test_diagnostic_uses_all3000_fixed_profiles_padded_single_forwards_and_retains_failures(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);stage,cfg,f,raw,s=self.population(root)
            import evaluate_checkpoint,protocol
            f.evaluation=evaluate_checkpoint;f.protocol=protocol
            closed=[];runtime=types.SimpleNamespace(tokenizer=Tokenizer(),backend='CPU-only',close=lambda:closed.append(True))
            study={'profiles':full.PROFILES,'components':[{'config':cfg},{'config':cfg}],'qualified':False}
            def score(packed):
                self.assertEqual(len(packed['tokens'])%32,0)
                return {'scores':[0.]*len(packed['positions']),'actualBackbonePythonForwards':1}
            runtime.score=score
            # Real protocol packets from the public generator; this is still a CPU double.
            import dataset
            rows=dataset.rows('development',3000)
            f.training.read_rows=lambda p:rows
            with patch.object(full,'verify',return_value=(f,[{},{}])):
                result=full.diagnostic(study,'retained50-rate50',{'id':'CPU-only'},root/'diagnostic',loader=lambda *_:runtime)
                self.assertEqual(result['rows'],3000);self.assertEqual(result['actualBackbonePythonForwards'],3000);self.assertFalse(result['qualified']);self.assertEqual(closed,[True]);self.assertLess(result['exactIR'],3000)
                self.assertEqual(len((root/'diagnostic/raw.jsonl').read_text().splitlines()),3000)
                with self.assertRaises(ValueError):full.diagnostic(study,'dynamic',{'id':'CPU'},root/'bad',loader=lambda *_:runtime)

    def fixture(self,root):
        from types import SimpleNamespace
        import protocol
        inputs=root/'inputs';inputs.mkdir();source=inputs/'source';source.mkdir()
        source_files={}
        for i in range(8):
            q=source/(str(i)+'.py');q.write_text('# CPU-only source double');source_files[str(q)]=probe.sha(q)
        legacy=inputs/'legacy.json';probe.write(legacy,{'version':'public-semantic-factor-study.v1','qualified':False,'sources':source_files})
        outer={'version':'durable-semantic-trial.v1','qualified':False,'resourceMode':'shared','sources':source_files}
        op=inputs/'outer.json';probe.write(op,outer)
        stage,cfg,reader,raw,summary=self.population(inputs)
        data=cfg['dataRoot'];base=inputs/'base';base.mkdir();paths=[];metas=[]
        # Two complementary CPU results exercise admission; they are never model evidence.
        for label,rate,index in [('left',.0001,0),('right',.0002,1)]:
            import shutil
            parent=inputs/label;shutil.copytree(stage,parent);train=parent/'train';train.mkdir()
            (train/'model.safetensors').write_text('CPU-only '+label)
            config={'updates':6000,'optimizer':{'learningRate':rate,'beta1':.9},'dataRoot':data,'dataManifestDigest':label,'dataFiles':{'development.jsonl':'same CPU files'},'base':str(base),'seed':17,'batchSize':4,'sourceFiles':source_files}
            meta={'initialTrainableKeys':['w'],'modelSha256':probe.sha(train/'model.safetensors')}
            if label=='right':meta.update(outerSourceDigest=protocol.digest(outer),runner='durable-experiment.v1')
            probe.write(train/'checkpoint-metadata.json',meta);probe.write(train/'batch-plan.json',[[0,1,2,3]]*6000)
            values=copy.deepcopy(raw);values[index].update(exactIR=False,rawIntent={'mode':'clarify'})
            (parent/'evaluate-padded/raw.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in values))
            ss={**summary,'exactIR':2999,'checkpointWeightsSha256':meta['modelSha256'],'rawSha256':probe.sha(parent/'evaluate-padded/raw.jsonl')};probe.write(parent/'evaluate-padded/summary.json',ss)
            if label=='right':probe.write(parent/'train-execution.json',{**probe.read(parent/'train-execution.json'),'outerStudySha256':protocol.digest(outer)})
            parent_study={'version':'public-language-trial.v1','qualified':False,'resourceMode':'shared','trainingUpdates':6000,'sources':source_files,'legacyStudy':str(legacy),'legacySha256':probe.sha(legacy),'config':config,'baseFiles':{'CPU':'only'}}
            q=parent/'study.json';probe.write(q,parent_study);paths.append(str(q));metas.append(meta)
        f=SimpleNamespace(protocol=protocol,training=reader.training)
        f.development_admission=lambda cfg,base,train,budget:{'checkpointMetadataSha256':probe.sha(Path(train)/'checkpoint-metadata.json'),'checkpointWeightsSha256':probe.sha(Path(train)/'model.safetensors')}
        f.evaluation=SimpleNamespace(verify=lambda cfg,ad,train:probe.read(Path(train)/'checkpoint-metadata.json'))
        f.verify_sources=lambda *a:None;f.stop_owned=lambda *a:None;f.inventory=lambda:{}
        paths.append(str(op));return f,paths,[probe.sha(p) for p in paths]

    def test_complete_sealed_construction_sources_profiles_and_config_guards(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);f,paths,seals=self.fixture(root)
            with patch.object(full.probe,'dependencies',return_value=(f,None)):
                study=full.prepare(paths,seals,root/'blend');full.verify(study)
                self.assertEqual([full.blends.PROFILES[full.ARMS[k]] for k in full.PROFILES],[.25,.5,.75]);self.assertEqual(study['rows'],3000);self.assertEqual(study['complementarity'],{'retainedOnlyCorrect':1,'rateOnlyCorrect':1});self.assertFalse(study['trainedComposition'])
                self.assertIn(str(Path(full.__file__).resolve()),study['sources'])
                with self.assertRaises(FileExistsError):full.prepare(paths,seals,root/'blend')
                for key,value in [('rows',60),('profiles',{'dynamic':.1}),('qualified',True),('sources',{})]:
                    with self.assertRaises((ValueError,RuntimeError)):full.verify({**study,key:value})
                original=full.sha
                with patch.object(full,'sha',side_effect=lambda p:'0'*64 if Path(p).resolve()==Path(full.__file__).resolve() else original(p)),patch.object(full.probe,'dependencies') as dependency:
                    with self.assertRaises(RuntimeError):full.verify(study)
                    dependency.assert_not_called()
                changed=copy.deepcopy(probe.read(paths[1]));changed['config']['seed']=18;probe.write(paths[1],changed);new_seals=[probe.sha(p) for p in paths]
                with self.assertRaises(ValueError):full.construct(paths,new_seals)
                with self.assertRaises(ValueError):full.inputs(paths,['0'*64]*3)

    def test_execution_cli_cleanup_failure_and_immutable_worker_budget(self):
        import sys,time,io,contextlib
        with tempfile.TemporaryDirectory() as temp,contextlib.redirect_stdout(io.StringIO()):
            root=Path(temp);f,paths,seals=self.fixture(root)
            with patch.object(full.probe,'dependencies',return_value=(f,None)):
                s=full.prepare(paths,seals,root/'blend');sp=root/'blend/study.json';seal=probe.sha(sp);now=time.time()*1000
                budget={'id':'CPU-only','mode':'shared','authorizationRef':'CPU-only no model','startUtcMs':now-1,'endUtcMs':now+60000};bp=root/'budget.json';probe.write(bp,budget)
                with patch.object(full.guard,'run_guarded',return_value={'status':'finished','qualified':False}) as guard:
                    r=full.execute(sp,seal,'retained75-rate25',budget);self.assertEqual(r['status'],'finished');self.assertEqual(guard.call_args.kwargs['budget_limit_ms'],1200000)
                    self.assertEqual(guard.call_args.args[2],s['sources'])
                    with self.assertRaises(FileExistsError):full.execute(sp,seal,'retained75-rate25',budget)
                for arm,error in [('retained50-rate50',KeyboardInterrupt),('retained25-rate75',RuntimeError)]:
                    with patch.object(full.guard,'run_guarded',side_effect=error):self.assertIn(full.execute(sp,seal,arm,budget)['status'],['failed','stopped'])
                with self.assertRaises(ValueError):full.execute(sp,'bad','retained50-rate50',budget)
                def cli(*args):
                    with patch.object(sys,'argv',['full',*args]):full.main()
                with self.assertRaises(SystemExit):cli('prepare')
                with self.assertRaises(SystemExit):cli('run')
                cli('prepare','--left-study',paths[0],'--left-sha',seals[0],'--right-study',paths[1],'--right-sha',seals[1],'--right-outer',paths[2],'--outer-sha',seals[2],'--destination',str(root/'cli'))
                common=['--study',str(sp),'--expected-sha',seal,'--arm','retained50-rate50','--budget',str(bp)]
                with patch.object(full,'diagnostic',return_value={'qualified':False}) as worker:cli('worker',*common);self.assertEqual(worker.call_count,1)
                with patch.object(full,'execute',return_value={'status':'failed'}):
                    with self.assertRaises(SystemExit):cli('run',*common)

if __name__=='__main__':unittest.main()
