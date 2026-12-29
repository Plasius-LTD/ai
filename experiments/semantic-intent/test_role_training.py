"""Requirements-first matched role encoding; CPU doubles are not model evidence."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys
from unittest.mock import patch
import role_training as role
import role_profile as profile
import dataset
import protocol
from test_training import Tokenizer


class RoleProfileTests(unittest.TestCase):
    def test_fixture_cleanup_restores_source_inventory_and_owned_child_guards(self):
        import factor_study
        sentinels={'verify_sources':lambda *a:None,'stop_owned':lambda *a:None,'inventory':lambda:{}}
        helper=RoleProfileTests()
        with patch.multiple(factor_study,**sentinels):
            try:
                with tempfile.TemporaryDirectory() as temp:
                    _,factor,_=helper.fixture(Path(temp))
                    self.assertIs(factor,factor_study)
            finally:helper.doCleanups()
            for name,value in sentinels.items():
                with self.subTest(guard=name):self.assertIs(getattr(factor_study,name),value)

    def test_fresh_process_admits_frozen_dependencies_before_profile_definitions(self):
        declarations=[profile.declaration(name) for name in profile.SUPPORTED]
        program='''
import json,sys
from pathlib import Path
import role_training as role
for spec in json.loads(sys.argv[1]):
    study={'version':role.VERSION,'qualified':False,'resourceMode':'shared',
           'horizons':[3000,4500,6000],'referencePolicy':role.REFERENCE_POLICY,
           'sources':{str(Path(role.__file__).resolve()):role.state.sha(role.__file__)},
           'parent':'CPU-only-parent','parentSha256':'0'*64,'inputProfile':spec}
    def admit(parent,seal,profile_id):
        assert not any(name in sys.modules for name in
                       ['domain','protocol','dataset','training','evaluate_checkpoint','factor_study']), \
                       'Profile definitions cached local modules before frozen admission'
        assert parent==study['parent'] and seal==study['parentSha256'] and profile_id==spec['id']
        return study,'CPU-parent','CPU-factor'
    role.construct=admit
    assert role.verify(study)==('CPU-parent','CPU-factor')
assert not any(name=='mlx' or name.startswith('mlx.') for name in sys.modules)
print('all profiles admitted before definitions; zero model imports')
'''
        result=subprocess.run([sys.executable,'-c',program,json.dumps(declarations)],
                              cwd=Path(role.__file__).resolve().parent,
                              capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('all profiles admitted before definitions',result.stdout)

    def test_profile_identifier_rejected_before_construction_without_definition_imports(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);study,_,_=self.fixture(root)
            for spec in [None,{},[],{'id':None},{'id':True},{'id':[]},{'id':'unknown'}]:
                with patch.object(role,'construct') as construct,patch.object(profile,'roles') as definitions:
                    with self.assertRaises(ValueError):role.verify({**study,'inputProfile':spec})
                    construct.assert_not_called();definitions.assert_not_called()
            for spec in [{**study['inputProfile'],'text':'modified'},
                         {**study['inputProfile'],'unexpected':True}]:
                with self.assertRaises(RuntimeError):role.verify({**study,'inputProfile':spec})

    def test_only_context_gets_fixed_profile_queries_and_source_packet_stay_unchanged(self):
        spec=profile.declaration();view=profile.TokenizerView(Tokenizer(),spec)
        packet=dataset.rows('training',128)[0]['packet'];original=copy.deepcopy(packet)
        packed=protocol.pack(packet,view);transformed=profile.roles().apply(packet,spec['id']);expected=protocol.pack(transformed,Tokenizer())
        self.assertEqual(packed['tokens'],expected['tokens']);self.assertEqual(packed['positions'],expected['positions']);self.assertEqual(packet,original)
        for text in ['\nField resource: named fire. Correct?','\nField condition: strange {value}\nmore. Correct?']:
            self.assertEqual(view.encode(text,add_special_tokens=False),Tokenizer().encode(text,add_special_tokens=False))
        for bad in [{**spec,'textSha256':'0'*64},{**spec,'id':'dynamic'}]:
            with self.assertRaises(ValueError):profile.TokenizerView(Tokenizer(),bad)
        with self.assertRaises(ValueError):view.encode('plain non-protocol input',add_special_tokens=False)
        with self.assertRaises(ValueError):view.encode('\nField unknown: x. Correct?',add_special_tokens=False)
    def test_reference_role_label_is_explicit_and_legacy_default_unchanged(self):
        for role_name,steps,resume in [('reference',25,None),('original',50,None),('reference',50,['x'])]:
            with self.assertRaises(ValueError):role.role_check(role_name,steps,resume)
        role.role_check('reference',50,None);role.role_check('part',25,None)
        self.assertEqual(role.REFERENCE_POLICY,'profiled-loop-uninterrupted')

    def fixture(self,root,input_profile=profile.PROFILE):
        import test_durable_training as td
        import types
        helper=td.DurableTrainingTests();self.addCleanup(helper.doCleanups);f,cfg,parent=helper.fixture(root)
        parent={**parent,'trainingUpdates':6000,'config':{**parent['config'],'updates':6000,'optimizer':{**parent['config']['optimizer'],'learningRate':.0001}}}
        pp=root/'inputs/profile-parent.json';role.probe.write(pp,parent)
        patches=[patch.object(role.probe,'dependencies',return_value=(f,None)),patch.object(f,'development_admission',return_value={'checkpointWeightsSha256':'CPU-only'}),patch.object(f.evaluation,'verify',return_value={'outerSourceDigest':None,'modelSha256':'CPU-only'})]
        for q in patches:q.start();self.addCleanup(q.stop)
        study=role.prepare(pp,role.state.sha(pp),root/'profile-study',input_profile=input_profile)
        for name,value in [('verify_sources',lambda *a:None),('stop_owned',lambda *a:None),('inventory',lambda:{})]:
            q=patch.object(f,name,value);q.start();self.addCleanup(q.stop)
        return study,f,pp

    def test_control_config_source_and_profile_sealing_before_imports(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);study,f,parent=self.fixture(root);role.verify(study)
            self.assertEqual(study['referencePolicy'],role.REFERENCE_POLICY)
            self.assertIn(str(Path(profile.__file__).resolve()),study['sources'])
            self.assertEqual(role.probe.read(parent)['config']['optimizer']['learningRate'],.0001)
            with self.assertRaises(FileExistsError):role.prepare(parent,role.state.sha(parent),root/'profile-study')
            for key,value in [('inputProfile',{}),('sources',{}),('referencePolicy','unmodified-original'),('horizons',[6000]),('qualified',True)]:
                with self.assertRaises((ValueError,RuntimeError)):role.verify({**study,key:value})
            original=role.state.sha
            with patch.object(role.state,'sha',side_effect=lambda p:'0'*64 if Path(p).resolve()==Path(profile.__file__).resolve() else original(p)),patch.object(role.probe,'dependencies') as loader:
                with self.assertRaises(RuntimeError):role.verify(study)
                loader.assert_not_called()

    def test_profiled_loop_reference_continuation_is_exact_and_labelled_not_original(self):
        import test_durable_training as td
        import types
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);study,f,parent=self.fixture(root);results=[]
            class Engine(td.Engine):
                def __init__(self,*args):
                    super().__init__(*args)
                    def perturb(**kwargs):self.key+=1000;return 'CPU-perturbation'
                    self.mx=types.SimpleNamespace(eval=lambda *a:None,random=types.SimpleNamespace(uniform=perturb))
            with patch.object(role.guard,'validate_budget'),patch.object(profile,'ProfileEngine',Engine):
                for name,steps in [('reference',50),('part',25),('resume',50)]:
                    resume=None if name!='resume' else (results[1]['snapshotPath'],results[1]['snapshotSha256'],root/'part/states')
                    result=role.worker(study,root/name,name,steps,{'id':'CPU-'+name},resume);results.append(result)
                    role.core.write(root/name/'train-execution.json',{'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True,'outerStudySha256':role.state.digest(study),'role':name,'updates':steps})
                proof=role.base.compare_compatibility(study,root/'reference',root/'part',root/'resume',root/'proof.json',verifier=role.verify,reference_role='reference')
                self.assertEqual(proof['referencePolicy'],role.REFERENCE_POLICY);self.assertFalse(proof['qualified'])
                binding=(root/'proof.json',role.state.sha(root/'proof.json'));role.require_parity(study,binding)
                changed={**proof,'referencePolicy':'unmodified-original'};role.probe.write(root/'bad-proof.json',changed)
                with self.assertRaises(ValueError):role.require_parity(study,(root/'bad-proof.json',role.state.sha(root/'bad-proof.json')))
                with patch.object(role.core,'train_stage',return_value={'qualified':False}) as train:
                    role.worker(study,root/'candidate','candidate',3000,{'id':'CPU-candidate'},parity=binding)
                    self.assertEqual(train.call_args.kwargs['interval'],1000)
                    self.assertEqual(train.call_args.args[1]['inputProfile'],study['inputProfile'])
                for bad in ['other','original']:
                    with self.assertRaises(ValueError):role.worker(study,root/'bad',bad,50,{'id':'CPU'})

    def test_original_factory_wrapping_and_runtime_failure_cleanup_without_models(self):
        import types
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);factory=root/'factory.py';factory.write_text('from test_training import Tokenizer\ndef build_scorer(*args):return {"CPU-only":args},Tokenizer()\n')
            seen=[];f=types.SimpleNamespace(training=types.SimpleNamespace(FACTORY=factory,verify_admission=lambda *a:seen.append('admitted')))
            cfg={'inputProfile':profile.declaration()}
            def original_init(instance,*args,**kwargs):
                facade=kwargs['factory_loader']();model,tokens=facade.build_scorer('CPU-only');self.assertEqual(model,{'CPU-only':('CPU-only',)});self.assertIsInstance(tokens,profile.TokenizerView);seen.append('wrapped')
            with patch.object(profile.core.MLXEngine,'__init__',original_init):profile.ProfileEngine(f,cfg,{})
            self.assertEqual(seen,['admitted','wrapped'])
            closed=[];runtime=types.SimpleNamespace(tokenizer=Tokenizer(),close=lambda:closed.append(True));f.load_runtime=lambda *a:runtime
            self.assertIs(profile.runtime(f,cfg,{},None,{}),runtime);self.assertIsInstance(runtime.tokenizer,profile.TokenizerView)
            class Failing:
                def __init__(self):self._t=Tokenizer()
                @property
                def tokenizer(self):return self._t
                @tokenizer.setter
                def tokenizer(self,value):raise RuntimeError('CPU assignment failure')
                def close(self):closed.append(True)
            f.load_runtime=lambda *a:Failing()
            with self.assertRaises(RuntimeError):profile.runtime(f,cfg,{},None,{})
            self.assertEqual(closed,[True])
            delegate=types.SimpleNamespace(encode=lambda s,**k:[1],marker='CPU-only');view=profile.TokenizerView(delegate,cfg['inputProfile']);self.assertEqual(view.marker,'CPU-only')

    def test_typed_factory_geometry_update_and_cleanup_are_strict(self):
        import types
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);factory=root/'factory.py';factory.write_text('from test_training import Tokenizer\ndef build_scorer(*args):return {"CPU-only":args},Tokenizer()\n')
            f=types.SimpleNamespace(training=types.SimpleNamespace(FACTORY=factory,verify_admission=lambda *a:None))
            spec=profile.declaration(profile.field_heads.PROFILE);cfg={'inputProfile':spec}
            params={str(i):i for i in range(100)};cleared=[]
            model=types.SimpleNamespace(trainable_parameters=lambda:dict(params))
            def init(instance,factor,*args,**kwargs):
                instance.model,instance.tokenizer=kwargs['factory_loader']().build_scorer('CPU-only')
                instance.flatten=lambda values:list(values.items());instance.moments={str(i):(0.,0.) for i in range(100)}
                instance.mx=types.SimpleNamespace(clear_cache=lambda:cleared.append(True))
                self.assertIsNot(factor.training,f.training)
            with patch.object(profile.core.MLXEngine,'__init__',init),patch.object(profile.field_heads,'build_model',return_value=model) as build:
                engine=profile.ProfileEngine(f,cfg,{})
                self.assertEqual(build.call_args.args[1],spec['architecture']['fields'])
                returned={'CPU-only':True,'actualBackbonePythonForwards':1}
                with patch.object(profile.core.MLXEngine,'update',return_value=returned):
                    self.assertEqual(engine.update([0],1),returned)
                    engine.moments.pop('99')
                    with self.assertRaises(ValueError) as failure:engine.update([0],2)
                    self.assertEqual(failure.exception.actualBackbonePythonForwards,1)
                    self.assertTrue(failure.exception.uncommittedUpdate)
                params.pop('99')
                with self.assertRaises(ValueError):profile.ProfileEngine(f,cfg,{})
                self.assertEqual(cleared,[True])

    def test_typed_runtime_uses_declared_factory_and_preserves_admission(self):
        import types
        with tempfile.TemporaryDirectory() as temp:
            factory=Path(temp)/'factory.py';factory.write_text('from test_training import Tokenizer\ndef build_scorer(*args):return {"CPU-only":args},Tokenizer()\n')
            f=types.SimpleNamespace(training=types.SimpleNamespace(FACTORY=factory))
            cfg={'inputProfile':profile.declaration(profile.field_heads.PROFILE),'variant':'CPU','base':'local-only','seed':17}
            ad={'sourceDigest':'a','dataDigest':'b','resourceAdmissionId':'CPU','other':'not-factory-authority'}
            def runtime(factor,config,admission,checkpoint,meta,builder):
                self.assertIs(admission,ad)
                model,tokens=builder();self.assertEqual(model,{'CPU-only':('CPU',{'sourceDigest':'a','dataDigest':'b','resourceAdmissionId':'CPU'},'local-only',17)})
                self.assertIsInstance(tokens,profile.TokenizerView);return 'CPU-runtime'
            with patch.object(profile.field_heads,'runtime',side_effect=runtime),patch.object(profile.field_heads,'build_model',side_effect=lambda model,fields:model):
                self.assertEqual(profile.runtime(f,cfg,ad,None,{}),'CPU-runtime')

    def test_full_original_population_profiled_encoding_timing_accounting_and_cleanup(self):
        for input_profile in profile.SUPPORTED:
            with self.subTest(input_profile=input_profile):
                try:self.check_full_profiled_population(input_profile)
                finally:self.doCleanups()

    def check_full_profiled_population(self,input_profile):
        import types
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);study,f,parent=self.fixture(root,input_profile);stage=root/'stage';stage.mkdir();cfg={**role.probe.read(parent)['config'],'updates':3000,'inputProfile':study['inputProfile']}
            role.core.write(stage/'stage.json',{'config':cfg});role.core.write(stage/'train-execution.json',{'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True})
            f.evaluation.verify.return_value={'outerSourceDigest':role.state.digest(study),'modelSha256':'CPU-only'}
            rows=dataset.rows('development',3000);closed=[];tokenizer=profile.TokenizerView(Tokenizer(),study['inputProfile'])
            runtime=types.SimpleNamespace(tokenizer=tokenizer,backend='CPU-only',close=lambda:closed.append(True))
            def score(packed,positions):
                self.assertEqual(len(packed['tokens'])%32,0)
                if input_profile==profile.field_heads.PROFILE:
                    expected=profile.field_heads.route_ids(packed['fieldGroups'],packed['ranges'],len(positions),study['inputProfile']['architecture']['fields'])
                    self.assertEqual(packed['fieldIds'],expected)
                elif input_profile==profile.literal_features.PROFILE:
                    expected=profile.literal_features.vectors(packed['featurePacket'],f.protocol)
                    self.assertEqual(packed['literalFeatures'],expected)
                    self.assertEqual(packed['literalFeatureSha256'],profile.literal_features.fingerprint(expected))
                return {'scores':list(range(len(positions))),'actualBackbonePythonForwards':1}
            runtime.score=score
            with patch.object(f.training,'read_rows',return_value=rows),patch.object(role.guard,'validate_budget'):
                result=role.evaluate(study,stage,{'id':'CPU'},loader=lambda *a:runtime)
            self.assertEqual(result['rows'],3000);self.assertEqual(result['actualBackbonePythonForwards'],3000);self.assertFalse(result['qualified']);self.assertEqual(closed,[True])
            raw=[json.loads(x) for x in (stage/'evaluate-padded/raw.jsonl').read_text().splitlines()]
            self.assertEqual([x['packet'] for x in raw],[x['packet'] for x in rows])
            packed=protocol.pack(rows[0]['packet'],profile.TokenizerView(Tokenizer(),study['inputProfile']))
            self.assertEqual(raw[0]['computeAccounting']['profiledInputTokenSha256'],protocol.digest(packed['tokens']))
            if input_profile==profile.field_heads.PROFILE:
                self.assertEqual(raw[0]['computeAccounting']['fieldRoutingPolicy'],'group-id-metadata.v1')
                self.assertEqual(len(raw[0]['computeAccounting']['fieldRoutingIds']),len(packed['positions']))
            elif input_profile==profile.literal_features.PROFILE:
                expected=profile.literal_features.vectors(rows[0]['packet'],f.protocol)
                self.assertEqual(raw[0]['computeAccounting']['literalFeatureFloat32Sha256'],profile.literal_features.fingerprint(expected))
                self.assertEqual(raw[0]['computeAccounting']['literalFeatureFloatCount'],len(packed['positions'])*7)

    def test_immutable_cli_execution_limits_and_guard_failure_receipts(self):
        import types,sys,io,contextlib,time
        with tempfile.TemporaryDirectory() as temp,contextlib.redirect_stdout(io.StringIO()):
            root=Path(temp);study,f,parent=self.fixture(root);sp=root/'profile-study/study.json';seal=role.state.sha(sp)
            now=time.time()*1000;budget={'id':'CPU-only','mode':'shared','authorizationRef':'CPU-only no model','startUtcMs':now-1,'endUtcMs':now+600000-1}
            bp=root/'budget.json';role.probe.write(bp,budget)
            with patch.object(role.guard,'run_guarded',return_value={'status':'finished','exitCode':0,'sourceIntegrityAfter':True,'cleanupSucceeded':True}) as guard:
                result=role.execute(sp,seal,root/'part','train',budget,'part',25)
                self.assertEqual(result['status'],'finished');self.assertEqual(guard.call_args.kwargs['budget_limit_ms'],600000);self.assertEqual(guard.call_args.args[2],study['sources'])
                with self.assertRaises(FileExistsError):role.execute(sp,seal,root/'part','train',budget,'part',25)
                (root/'part/train').mkdir();role.core.write(root/'part/train/checkpoint-metadata.json',{'outerSourceDigest':role.state.digest(study)})
                role.execute(sp,seal,root/'part','evaluate-padded',budget)
                self.assertEqual(guard.call_args.kwargs['budget_limit_ms'],1200000)
            for name,error in [('interrupt',KeyboardInterrupt),('failure',RuntimeError)]:
                with patch.object(role.guard,'run_guarded',side_effect=error):self.assertIn(role.execute(sp,seal,root/name,'train',budget,'reference',50)['status'],['stopped','failed'])
            def cli(*args):
                with patch.object(sys,'argv',['role',*args]):role.main()
            for args in [('prepare',),('run',),('compare','--study',str(sp),'--expected-sha',seal,'--destination',str(root/'missing'))]:
                with self.assertRaises(SystemExit):cli(*args)
            cli('prepare','--parent',str(parent),'--parent-sha',role.state.sha(parent),'--destination',str(root/'cli'))
            common=['--study',str(sp),'--expected-sha',seal,'--destination',str(root/'cli-worker'),'--budget',str(bp)]
            with patch.object(role,'worker',return_value={'qualified':False}):cli('worker',*common,'--role','reference','--updates','50')
            with patch.object(role,'evaluate',return_value={'qualified':False}):cli('evaluate-worker',*common)
            with patch.object(role.base,'compare_compatibility',return_value={'qualified':False}) as compare:
                cli('compare',*common,'--reference','a','--part','b','--resumed','c');self.assertEqual(compare.call_args.kwargs['reference_role'],'reference')
            with patch.object(role,'execute',return_value={'status':'failed'}):
                with self.assertRaises(SystemExit):cli('run',*common,'--role','part','--updates','25')

if __name__=='__main__':unittest.main()
