"""Requirements-first schedule contracts; CPU arithmetic is not model qualification."""
import copy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock,patch
import dataset
import durable_training as core
import protocol
import role_profile as profile
import role_training as trial
import training
from test_training import Tokenizer

SCHEDULED='literal-cosine-training.v1'

class OptimizerScheduleTests(unittest.TestCase):
    def schedule(self):
        import optimizer_schedule
        return optimizer_schedule

    def test_endpoints_interior_monotonicity_and_invalid_global_step(self):
        module=self.schedule();spec=module.declaration()
        self.assertAlmostEqual(module.rate(1,spec),.0001,places=18)
        self.assertAlmostEqual(module.rate(6000,spec),.00001,places=18)
        self.assertAlmostEqual(module.rate(3000,spec),.00001+.00009*(1+math.cos(math.pi*2999/5999))/2,places=18)
        values=[module.rate(i,spec) for i in range(1,6001)]
        self.assertTrue(all(a>b for a,b in zip(values,values[1:])))
        for step in [True,False,0,-1,6001,1.,None,float('nan')]:
            with self.assertRaises(ValueError):module.rate(step,spec)
        for bad in [None,{}, {**spec,'totalSteps':3000},{**spec,'totalSteps':6000.},
                    {**spec,'firstStep':True},{**spec,'minimumRate':0},
                    {**spec,'peakRate':float('nan')},{**spec,'unknown':True}]:
            with self.assertRaises(ValueError):module.rate(1,bad)

    def test_original_adamw_composition_and_unchanged_optimizer_globals(self):
        module=self.schedule();original=Mock(wraps=training.adamw_step)
        source=types.SimpleNamespace(training=types.SimpleNamespace(adamw_step=original,OPTIMIZER=copy.deepcopy(training.OPTIMIZER),marker='unchanged'))
        view=module.training_view(source,module.declaration());self.assertIsNot(view.training,source.training);self.assertEqual(view.training.marker,'unchanged')
        nominal=copy.deepcopy(training.OPTIMIZER);before=copy.deepcopy(nominal)
        params={'w':2.};grads={'w':10.};moments={};p0=copy.deepcopy(params);g0=copy.deepcopy(grads)
        actual=view.training.adamw_step(params,grads,moments,3000,nominal)
        expected=training.adamw_step(params,grads,moments,3000,{**nominal,'learningRate':.00001+.00009*(1+math.cos(math.pi*2999/5999))/2})
        self.assertEqual(actual[:2],expected[:2]);self.assertEqual(actual[2]['clipScale'],.1)
        self.assertEqual(actual[2]['effectiveLearningRate'],module.rate(3000,module.declaration()))
        self.assertEqual(nominal,before);self.assertEqual(source.training.OPTIMIZER,before);self.assertEqual(params,p0);self.assertEqual(grads,g0);self.assertEqual(moments,{})
        self.assertEqual(original.call_args.args[4],{**nominal,'learningRate':actual[2]['effectiveLearningRate']})
        self.assertIsNot(original.call_args.args[4],nominal)
        calls=original.call_count
        for bad in [None,{}, {**nominal,'learningRate':.0002},{**nominal,'beta1':1.},{**nominal,'clipNorm':True},{**nominal,'epsilon':float('nan')}]:
            with self.assertRaises(ValueError):view.training.adamw_step(params,grads,moments,1,bad)
        with self.assertRaises(ValueError):view.training.adamw_step(params,grads,moments,6001,nominal)
        self.assertEqual(original.call_count,calls)
        wrong=types.SimpleNamespace(training=types.SimpleNamespace(adamw_step=original,OPTIMIZER={**nominal,'learningRate':.0002}))
        with self.assertRaises(ValueError):module.training_view(wrong,module.declaration()).training.adamw_step(params,grads,moments,1,wrong.training.OPTIMIZER)
        self.assertEqual(original.call_count,calls)

    def test_numeric_global_step_continuation_matches_without_scheduler_cursor(self):
        module=self.schedule();source=types.SimpleNamespace(training=training)
        stepper=module.training_view(source,module.declaration()).training.adamw_step
        def run(parameters,moments,steps):
            rates=[]
            for step in steps:
                gradient={'w':parameters['w']*.01+(step%7-3)*.1}
                parameters,moments,clip=stepper(parameters,gradient,moments,step,training.OPTIMIZER);rates.append(clip['effectiveLearningRate'])
            return parameters,moments,rates
        complete=run({'w':2.},{},range(1,51));part=run({'w':2.},{},range(1,26));saved=copy.deepcopy(part)
        part[0]['w']=9999.;part[1]['w']=(9999.,9999.)
        resumed=run(saved[0],saved[1],range(26,51))
        self.assertEqual(complete[:2],resumed[:2]);self.assertEqual(complete[2],saved[2]+resumed[2])
        restarted=run(saved[0],saved[1],range(1,26));self.assertNotEqual(complete[:2],restarted[:2])

    def test_profile_tokens_equal_mentions_and_full_state_contract_binds_schedule(self):
        module=self.schedule();spec=profile.declaration(SCHEDULED);self.assertIn(SCHEDULED,profile.SUPPORTED)
        self.assertEqual(spec['trainingSchedule'],module.declaration());before=copy.deepcopy(spec)
        for row in dataset.rows('development',6):
            packet=row['packet'];left=protocol.pack(packet,profile.TokenizerView(Tokenizer(),spec));right=protocol.pack(packet,profile.TokenizerView(Tokenizer(),profile.declaration('literal-mentions.v1')))
            self.assertEqual(left,right)
        self.assertEqual(spec,before)
        cfg={'updates':25,'inputProfile':spec,'optimizer':dict(training.OPTIMIZER)};ad={'baseFiles':{'base':'unchanged'}}
        contract=core.contract_for(cfg,ad,'source','CPU-only')
        self.assertEqual(contract,core.contract_for({**cfg,'updates':50},ad,'source','CPU-only'))
        self.assertEqual(contract['config']['inputProfile']['trainingSchedule'],module.declaration())
        changed=copy.deepcopy(contract);changed['config']['inputProfile']['trainingSchedule']['totalSteps']=3000
        self.assertNotEqual(trial.state.digest(contract),trial.state.digest(changed))
        for bad in [{**spec,'trainingSchedule':{}},{**spec,'trainingSchedule':{**module.declaration(),'totalSteps':3000}},{k:v for k,v in spec.items() if k!='trainingSchedule'}]:
            with self.assertRaises(ValueError):profile.TokenizerView(Tokenizer(),bad)
        self.assertEqual(hashlib.sha256(json.dumps(profile.declaration(profile.HYBRID),sort_keys=True,separators=(',',':')).encode()).hexdigest(),'7c66975d0d0e08eeb4555c6b42e2ce56549927866a04a0acd529b16a16ac4ed9')

    def test_engine_uses_local_schedule_facade_and_original_factory(self):
        module=self.schedule();seen=[]
        with tempfile.TemporaryDirectory() as temp:
            factory=Path(temp)/'factory.py';factory.write_text('from test_training import Tokenizer\ndef build_scorer(*args):return {"original":args},Tokenizer()\n')
            f=types.SimpleNamespace(training=types.SimpleNamespace(verify_admission=lambda *a:seen.append('admitted'),adamw_step=training.adamw_step,OPTIMIZER=training.OPTIMIZER,FACTORY=factory))
            cfg={'inputProfile':profile.declaration(SCHEDULED)}
            def init(instance,factor,*args,**kwargs):
                self.assertIsNot(factor.training,f.training)
                out=factor.training.adamw_step({'w':1.},{'w':.5},{},50,training.OPTIMIZER)
                self.assertEqual(out[2]['effectiveLearningRate'],module.rate(50,module.declaration()))
                model,tokens=kwargs['factory_loader']().build_scorer('original')
                self.assertEqual(model,{'original':('original',)});self.assertIsInstance(tokens,profile.TokenizerView)
                seen.append('scheduled')
            with patch.object(core.MLXEngine,'__init__',init):profile.ProfileEngine(f,cfg,{})
            self.assertEqual(seen,['admitted','scheduled'])

    def test_cli_preparation_binds_schedule_without_mutating_parent(self):
        self.schedule()
        import contextlib,io,sys
        from test_role_training import RoleProfileTests
        helper=RoleProfileTests();self.addCleanup(helper.doCleanups)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);baseline,f,parent=helper.fixture(root);before=trial.probe.read(parent)
            args=['trial','prepare','--parent',str(parent),'--parent-sha',trial.state.sha(parent),'--destination',str(root/'scheduled'),'--input-profile',SCHEDULED]
            with patch.object(sys,'argv',args),contextlib.redirect_stdout(io.StringIO()):trial.main()
            study=json.loads((root/'scheduled/study.json').read_text());trial.verify(study)
            self.assertEqual(study['inputProfile'],profile.declaration(SCHEDULED));self.assertEqual(trial.probe.read(parent),before)
            self.assertIn(str(Path(self.schedule().__file__).resolve()),study['sources'])

if __name__=='__main__':unittest.main()
