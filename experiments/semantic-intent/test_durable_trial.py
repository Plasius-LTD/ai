"""Requirements-first sealed controller contracts; no model use."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import durable_trial as runner
import test_durable_training as td
import training_state as state


class DurableTrialTests(unittest.TestCase):
    def test_additive_retained_rate_is_explicit_and_rejects_declaration_drift(self):
        cfg={'updates':3000,'optimizer':{'learningRate':.0001}}
        manifest={'version':'public-additive-binding.v1','variant':'additive-binding','partitions':{'training':{'rows':15000}}}
        original=copy.deepcopy((cfg,manifest))
        runner.validate_declared_rate(cfg,manifest)
        runner.validate_declared_rate({**cfg,'optimizer':{'learningRate':.0002}}, {})
        for key,value in [('version',None),('version','public-retained-binding.v1'),('variant',None),('variant','binding'),('partitions',{}),('partitions',{'training':{}}),('partitions',{'training':{'rows':12000}}),('partitions',{'training':{'rows':15000.0}})]:
            with self.subTest(key=key,value=value):
                with self.assertRaises(ValueError):runner.validate_declared_rate(cfg,{**manifest,key:value})
        for steps in [50,4500,6000,3000.0,True]:
            with self.assertRaises(ValueError):runner.validate_declared_rate({**cfg,'updates':steps},manifest)
        for rate in [.00005,.0003,0,True,'.0001',None]:
            with self.assertRaises(ValueError):runner.validate_declared_rate({**cfg,'optimizer':{'learningRate':rate}},manifest)
        for invalid in [None,[],{}, {'updates':3000}, {'updates':3000,'optimizer':[]}]:
            with self.assertRaises(ValueError):runner.validate_declared_rate(invalid,manifest)
        for invalid in [None,[],{}, {'partitions':None},{'partitions':{'training':[]}}]:
            with self.assertRaises(ValueError):runner.validate_declared_rate(cfg,invalid)
        self.assertEqual((cfg,manifest),original)

    def fixture(self,root):
        helper=td.DurableTrainingTests();self.addCleanup(helper.doCleanups)
        f,cfg,study=helper.fixture(root)
        study['config']={**cfg,'updates':3000,'optimizer':{**cfg['optimizer'],'learningRate':.0002}};parent=root/'parent.json';state_data=json.dumps(study);parent.write_text(state_data)
        return f,study,parent
    def test_sealing_checks_parent_sources_before_dependencies_and_preserves_defaults(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);f,parent,path=self.fixture(root)
            with patch.object(runner.probe,'dependencies',return_value=(f,None)):
                outer=runner.prepare(path,state.sha(path),root/'outer')
                self.assertFalse(outer['qualified']);self.assertEqual(outer['horizons'],[3000,4500,6000]);self.assertEqual(outer['resourceMode'],'shared')
                runner.verify(outer)
                with self.assertRaises(FileExistsError):runner.prepare(path,state.sha(path),root/'outer')
                for key,value in [('qualified',True),('horizons',[3000,6000]),('parentSha256','a'*64),('sources',{})]:
                    changed={**outer,key:value}
                    with self.assertRaises((ValueError,RuntimeError)):runner.verify(changed)
                source=next(iter(parent['sources']));old=Path(source).read_bytes();Path(source).write_bytes(old+b'\n')
                try:
                    with patch.object(runner.probe,'dependencies',side_effect=AssertionError('too early')):
                        with self.assertRaises(RuntimeError):runner.verify(outer)
                finally:Path(source).write_bytes(old)
    def test_fixed_roles_cursor_and_guarded_cpu_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);f,parent,path=self.fixture(root)
            with patch.object(runner.probe,'dependencies',return_value=(f,None)):
                outer=runner.prepare(path,state.sha(path),root/'outer');sp=root/'outer/study.json';seal=state.sha(sp)
                budget={'id':'CPU-only','mode':'shared','authorizationRef':'CPU contract only','startUtcMs':0,'endUtcMs':600000}
                with patch.object(runner.time,'time',return_value=1):
                    for role,steps in [('candidate',50),('original',25),('part',50),('resume',25),('invented',3000)]:
                        with self.assertRaises(ValueError):runner.execute(sp,seal,root/'bad',role,steps,budget)
                    with patch.object(runner.guard,'run_guarded',return_value={'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True}) as guarded:
                        result=runner.execute(sp,seal,root/'part','part',25,budget)
                        self.assertEqual(result['status'],'finished');self.assertEqual(guarded.call_args.kwargs['budget_limit_ms'],600000)
                        self.assertEqual(guarded.call_args.args[2],outer['sources'])
                        with self.assertRaises(FileExistsError):runner.execute(sp,seal,root/'part','part',25,budget)
                    with self.assertRaises(ValueError):runner.execute(sp,'b'*64,root/'drift','part',25,budget)
                with patch.object(runner.guard,'validate_budget'),patch.object(runner.core,'original_with_state',return_value={'qualified':False}) as original:
                    runner.worker(outer,root/'original','original',50,{'id':'CPU-only'})
                    self.assertEqual(original.call_args.args[1]['updates'],50)
                with patch.object(runner.guard,'validate_budget'),patch.object(runner.core,'train_stage',return_value={'qualified':False}) as train:
                    runner.worker(outer,root/'new','part',25,{'id':'CPU-only'})
                    self.assertEqual(train.call_args.kwargs['interval'],25)
                with self.assertRaises(ValueError):runner.worker(outer,root/'wrong','resume',50,{'id':'CPU-only'})

    def test_complete_compatibility_proof_and_continuation_rejects_corruption(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);f,parent,path=self.fixture(root)
            with patch.object(runner.probe,'dependencies',return_value=(f,None)):
                outer=runner.prepare(path,state.sha(path),root/'outer');digest=state.digest(outer);results=[]
                for name,steps in [('original',50),('part',25),('resumed',50)]:
                    cfg={**parent['config'],'updates':steps};ad=runner.admission({**parent,'config':cfg},f,name)
                    resume=None if name!='resumed' else (results[1]['snapshotPath'],results[1]['snapshotSha256'],root/'part/states')
                    result=runner.core.train_stage(f,cfg,ad,root/name/'train',root/name/'states',digest,loader=td.Engine,interval=25,resume=resume);results.append(result)
                    runner.core.write(root/name/'result.json',result)
                    runner.core.write(root/name/'train-execution.json',{'status':'finished','exitCode':0,'cleanupSucceeded':True,'sourceIntegrityAfter':True,'outerStudySha256':digest,'role':{'resumed':'resume'}.get(name,name),'updates':steps})
                proof=runner.compare_compatibility(outer,root/'original',root/'part',root/'resumed',root/'proof.json')
                binding=(root/'proof.json',state.sha(root/'proof.json'));runner.require_parity(outer,binding)
                for bad in [None,(root/'proof.json','b'*64)]:
                    with self.assertRaises(ValueError):runner.require_parity(outer,bad)
                for key,value in [('passed',False),('workers',[]),('comparedUpdates',25)]:
                    altered={**proof,key:value};p=root/'bad-proof.json';p.write_text(json.dumps(altered))
                    with self.assertRaises(ValueError):runner.require_parity(outer,(p,state.sha(p)))
                resume=(results[1]['snapshotPath'],results[1]['snapshotSha256'],root/'part/states');runner.check_resume(outer,'resume',50,resume)
                with self.assertRaises(ValueError):runner.check_resume(outer,'resume',50,(results[0]['snapshotPath'],results[0]['snapshotSha256'],root/'original/states'))
                for changed in ['state','receipt','loss','plan','compute']:
                    target={'state':Path(results[2]['snapshotPath'])/'state.safetensors','receipt':root/'resumed/train-execution.json','loss':root/'resumed/train/updates.jsonl','plan':root/'resumed/train/batch-plan.json','compute':root/'resumed/result.json'}[changed]
                    before=target.read_bytes()
                    if changed=='state':target.write_bytes(before+b' ')
                    elif changed=='receipt':target.write_text(json.dumps({**json.loads(before),'cleanupSucceeded':False}))
                    elif changed=='compute':target.write_text(json.dumps({**json.loads(before),'newUpdates':50}))
                    elif changed=='plan':target.write_text('[]')
                    else:
                        rows=list(map(json.loads,before.splitlines()));rows[0]['loss']+=1;target.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                    try:
                        with self.assertRaises(ValueError):runner.compare_compatibility(outer,root/'original',root/'part',root/'resumed',root/'never.json')
                    finally:target.write_bytes(before)
                with patch.object(runner.guard,'validate_budget'),patch.object(runner.core,'train_stage',return_value={'qualified':False}) as train:
                    runner.worker(outer,root/'candidate','candidate',3000,{'id':'CPU-only'},parity=binding)
                    self.assertEqual(train.call_args.kwargs['interval'],1000)
                    runner.worker(outer,root/'resume-worker','resume',50,{'id':'CPU-only'},resume=resume)
                    loader=train.call_args.kwargs['loader'];seen=[]
                    import types
                    engine=types.SimpleNamespace(mx=types.SimpleNamespace(eval=lambda x:seen.append(x),random=types.SimpleNamespace(uniform=lambda **k:'perturbed')))
                    with patch.object(runner.core,'MLXEngine',return_value=engine):self.assertIs(loader(f,{},{}),engine)
                    self.assertEqual(seen,['perturbed'])
                # Completed horizon control requires prior complete evaluation and owned cleanup.
                m=Path(results[1]['snapshotPath'])/'metadata.json';before=m.read_text();meta=json.loads(before);meta.update(step=3000,target=3000);m.write_text(json.dumps(meta));manifest=m.parent/'manifest.json';seal=state.sha(manifest)
                receipt=root/'part/train-execution.json';rb=receipt.read_text();receipt.write_text(json.dumps({**json.loads(rb),'role':'candidate','updates':3000}))
                evalroot=root/'part/evaluate-padded';evalroot.mkdir();summary={'rows':3000,'completeDevelopment':True,'sourceIntegrityAfter':True,'qualified':False,'exactIR':2856,'lateRows':0,'errorRows':0};(evalroot/'summary.json').write_text(json.dumps(summary))
                runner.core.write(root/'part/evaluate-padded-execution.json',{'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True})
                (evalroot/'raw.jsonl').write_text('CPU fixture; not model evidence')
                summary.update(rawSha256=state.sha(evalroot/'raw.jsonl'),checkpointWeightsSha256=results[1]['modelSha256']);(evalroot/'summary.json').write_text(json.dumps(summary))
                rows=[{'id':str(i),'packet':{},'goldFields':{},'goldIntent':{},'exactIR':i<2856,'timedOut':False,'error':None} for i in range(3000)]
                try:
                    with patch.object(f.training,'read_rows',return_value=rows):runner.check_resume(outer,'candidate',4500,(str(m.parent),seal,root/'part/states'))
                    (evalroot/'summary.json').write_text(json.dumps({**summary,'exactIR':3000}))
                    with patch.object(f.training,'read_rows',return_value=[{**r,'exactIR':True} for r in rows]):
                        with self.assertRaises(ValueError):runner.check_resume(outer,'candidate',4500,(str(m.parent),seal,root/'part/states'))
                finally:m.write_text(before);receipt.write_text(rb)
                meta=json.loads(before);meta.update(step=1000,target=3000);m.write_text(json.dumps(meta))
                receipt.write_text(json.dumps({'status':'stopped','cleanupSucceeded':True,'outerStudySha256':digest,'updates':3000,'role':'candidate'}))
                try:
                    runner.check_resume(outer,'candidate',3000,(str(m.parent),seal,root/'part/states'))
                    with self.assertRaises(ValueError):runner.check_resume(outer,'candidate',4500,(str(m.parent),seal,root/'part/states'))
                finally:m.write_text(before);receipt.write_text(rb)

    def test_cli_bindings_and_guard_failures_preserve_receipts(self):
        import contextlib,io,sys
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);f,parent,path=self.fixture(root)
            with patch.object(runner.probe,'dependencies',return_value=(f,None)),contextlib.redirect_stdout(io.StringIO()):
                def cli(*args):
                    with patch.object(sys,'argv',['durable',*args]):runner.main()
                with self.assertRaises(SystemExit):cli('prepare')
                cli('prepare','--parent',str(path),'--parent-sha',state.sha(path),'--destination',str(root/'outer'))
                sp=root/'outer/study.json';seal=state.sha(sp);outer=json.loads(sp.read_text());bp=root/'budget.json';budget={'id':'CPU-only','mode':'shared','authorizationRef':'CPU-only contract','startUtcMs':0,'endUtcMs':600000};bp.write_text(json.dumps(budget))
                with self.assertRaises(SystemExit):cli('run')
                with self.assertRaises(SystemExit):cli('compare')
                common=['--study',str(sp),'--expected-sha',seal,'--destination',str(root/'cli'),'--budget',str(bp),'--role','part','--updates','25']
                with patch.object(runner.time,'time',return_value=1),patch.object(runner.guard,'run_guarded',side_effect=KeyboardInterrupt):
                    with self.assertRaises(SystemExit):cli('run',*common)
                receipt=json.loads((root/'cli/train-execution.json').read_text());self.assertEqual(receipt['reason'],'operator-interrupted')
                with patch.object(runner.time,'time',return_value=1),patch.object(runner.guard,'run_guarded',side_effect=RuntimeError('CPU-test')):
                    failed=runner.execute(sp,seal,root/'failed','part',25,budget);self.assertEqual(failed['status'],'failed')
                with patch.object(runner,'worker',return_value={'qualified':False}) as worker:
                    cli('worker',*common);self.assertEqual(worker.call_count,1)
                with patch.object(runner,'compare_compatibility',return_value={'qualified':False}) as compare:
                    cli('compare','--study',str(sp),'--expected-sha',seal,'--destination',str(root/'proof'),'--original','a','--part','b','--resumed','c');self.assertEqual(compare.call_count,1)

if __name__=='__main__':unittest.main()
