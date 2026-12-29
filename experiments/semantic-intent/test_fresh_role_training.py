"""Fresh-data provenance contracts; CPU doubles never claim model completion."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import fresh_role_training as fresh
import language_trial
import ontology_contrast as contrast
import role_training as role
import role_profile as profile


class FreshRoleTrainingTests(unittest.TestCase):
    def fixture(self,root):
        import test_language_trial
        helper=test_language_trial.LanguageTrialTests();self.addCleanup(helper.doCleanups)
        inputs=root/'inputs';inputs.mkdir()
        plan,_=helper.fixture(inputs);factor,_=language_trial.verify(plan)
        corpus=root/'new-corpus';corpus.mkdir()
        files={'training.jsonl':'a'*64,'development.jsonl':contrast.DEVELOPMENT_SHA256}
        manifest={'version':contrast.VERSION,'variant':contrast.GRID,'partitions':{'training':{'rows':16472},'development':{'rows':3000}},
                  'modeCounts':contrast.MODE_COUNTS.copy(),'sourceFiles':files,
                  'retention':{'sourceTrainingRows':12000,'retainedRows':15000,'additionRows':1472,
                               'retainedTrainingSha256':contrast.RETAINED_SHA256,
                               'originalTrainingSha256':files['training.jsonl'],'developmentSha256':files['development.jsonl']}}
        role.probe.write(corpus/'manifest.json',manifest)
        plan={**plan,'config':{**plan['config'],'dataRoot':str(corpus),'updates':3000,'optimizer':{**plan['config']['optimizer'],'learningRate':.0001}},
              'corpus':str(corpus),'corpusManifestSha256':role.state.sha(corpus/'manifest.json')}
        folder=root/'new-data-plan';folder.mkdir();path=folder/'study.json';role.probe.write(path,plan)
        p=patch.object(language_trial,'verify',return_value=(factor,None));p.start();self.addCleanup(p.stop)
        return plan,path,factor,manifest

    def test_explicit_fresh_plan_without_sibling_checkpoint_and_fixed_profile(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);plan,path,factor,_=self.fixture(root)
            with patch.object(factor,'development_admission',side_effect=AssertionError('no new-data checkpoint exists')):
                study=fresh.prepare(path,role.state.sha(path),root/'fresh')
                self.assertEqual(study['version'],'fresh-data-role-training.v1')
                self.assertEqual(study['dataPlan'],str(path.resolve()));self.assertNotIn('parent',study)
                self.assertFalse((path.parent/'train').exists())
                self.assertEqual(study['inputProfile'],profile.declaration('literal-mentions.v1'))
                self.assertEqual(study['horizons'],[3000,4500,6000]);self.assertFalse(study['qualified'])
                self.assertEqual(role.verify(study),(plan,factor));self.assertEqual(fresh.verify(study),(plan,factor))
            self.assertIn(str(Path(fresh.__file__).resolve()),study['sources'])
            with self.assertRaises(FileExistsError):fresh.prepare(path,role.state.sha(path),root/'fresh')
            with self.assertRaises(ValueError):fresh.prepare(path,role.state.sha(path),path.parent/'nested')
            with self.assertRaises(ValueError):fresh.construct(path,'0'*64)
            with self.assertRaises((ValueError,RuntimeError)):role.construct(path,role.state.sha(path),'literal-mentions.v1')

    def test_unknown_or_inexact_plans_and_original_retention_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);plan,path,_,manifest=self.fixture(root)
            original=path.read_bytes();mp=Path(plan['corpus'])/'manifest.json';mb=mp.read_bytes()
            for key,value in [('version','matched-role-training.v1'),('trainingUpdates',6000),('trainingUpdates',3000.0),('qualified',True),('resourceMode','exclusive')]:
                role.probe.write(path,{**plan,key:value})
                with self.subTest(key=key,value=value),self.assertRaises((ValueError,RuntimeError)):fresh.construct(path,role.state.sha(path))
            path.write_bytes(original)
            for changes in [{'updates':3000.0},{'optimizer':{'learningRate':.0002}},{'optimizer':{'learningRate':True}},{'inputProfile':profile.declaration('literal-mentions.v1')}]:
                role.probe.write(path,{**plan,'config':{**plan['config'],**changes}})
                with self.assertRaises(ValueError):fresh.construct(path,role.state.sha(path))
            path.write_bytes(original)
            cases=[{**manifest,'variant':'additive-binding'},{**manifest,'partitions':{'training':{'rows':16472.0}}},
                   {**manifest,'retention':{**manifest['retention'],'retainedRows':15000.0}},
                   {**manifest,'retention':{**manifest['retention'],'retainedTrainingSha256':'0'*64}}]
            for altered in cases:
                role.probe.write(mp,altered);role.probe.write(path,{**plan,'corpusManifestSha256':role.state.sha(mp)})
                with self.assertRaises(ValueError):fresh.construct(path,role.state.sha(path))
            mp.write_bytes(mb);path.write_bytes(original)
            with patch.object(language_trial,'verify',side_effect=RuntimeError('original base/control/source admission failed')):
                with self.assertRaises(RuntimeError):fresh.construct(path,role.state.sha(path))

    def test_required_module_and_current_verifier_hashes_precede_dynamic_imports(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,path,_,_=self.fixture(root);study=fresh.prepare(path,role.state.sha(path),root/'fresh')
            for required in ['fresh_role_training.py','role_training.py']:
                key=str(Path(role.__file__).resolve().parent/required)
                for sources in [{k:v for k,v in study['sources'].items() if k!=key},{**study['sources'],key:'0'*64}]:
                    with patch.object(role.importlib.util,'spec_from_file_location',side_effect=AssertionError('import too early')):
                        with self.assertRaises(RuntimeError):role.verify({**study,'sources':sources})
            for name in ['fresh_role_training','language_trial','ontology_contrast','language_coverage']:
                with patch.dict(sys.modules,{name:types.SimpleNamespace(__file__='/foreign/'+name+'.py')}):
                    with self.assertRaises(RuntimeError):role.verify(study)
            for key,value in [('inputProfile',profile.declaration('field-context.v1')),('dataPlanSha256','0'*64),('referencePolicy','other'),('horizons',[6000]),('qualified',True),('unexpected',True)]:
                with self.assertRaises((ValueError,RuntimeError)):role.verify({**study,key:value})

    def test_fresh_plan_source_drift_is_rejected_before_language_dependencies(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);plan,path,_,_=self.fixture(root)
            key=next(iter(plan['sources']));role.probe.write(path,{**plan,'sources':{**plan['sources'],key:'0'*64}})
            with patch.object(language_trial,'verify',side_effect=AssertionError('dependencies too early')):
                with self.assertRaises(RuntimeError):fresh.construct(path,role.state.sha(path))

    def test_existing_worker_requires_fresh_bound_proof_and_unchanged_configuration(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);plan,path,factor,_=self.fixture(root);study=fresh.prepare(path,role.state.sha(path),root/'fresh')
            with patch.object(role.guard,'validate_budget'),patch.object(role.base,'check_resume'),patch.object(role,'require_parity',side_effect=ValueError('own real proof required')):
                with self.assertRaises(ValueError):role.worker(study,root/'candidate','candidate',3000,{'id':'CPU-only'})
            with patch.object(role.guard,'validate_budget'),patch.object(role.base,'check_resume'),patch.object(role.core,'train_stage',return_value={'qualified':False}) as train:
                result=role.worker(study,root/'reference','reference',50,{'id':'CPU-only'})
                self.assertFalse(result['qualified'])
                self.assertEqual(train.call_args.args[1],{**plan['config'],'updates':50,'inputProfile':study['inputProfile']})
                self.assertIs(train.call_args.kwargs['loader'],profile.ProfileEngine)
            with self.assertRaises(ValueError):role.require_parity(study,None)

    def test_cli_and_fresh_import_never_load_models(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);_,path,_,_=self.fixture(root)
            with patch.object(sys,'argv',['fresh','prepare','--data-plan',str(path),'--data-plan-sha',role.state.sha(path),'--destination',str(root/'cli')]):fresh.main()
            self.assertEqual(role.probe.read(root/'cli/study.json')['version'],fresh.VERSION)
            with patch.object(sys,'argv',['fresh','prepare']),self.assertRaises(SystemExit):fresh.main()
        program="import sys;import fresh_role_training;assert not {'mlx','numpy','torch','transformers','domain','dataset','training','protocol'} & set(sys.modules);print(fresh_role_training.VERSION)"
        result=subprocess.run([sys.executable,'-c',program],cwd=Path(role.__file__).resolve().parent,capture_output=True,text=True,check=True)
        self.assertEqual(result.stdout.strip(),fresh.VERSION)

    def test_fresh_module_first_import_rejects_foreign_cached_role_verifier(self):
        program="""
import sys,types
foreign=types.ModuleType('role_training');foreign.__file__='/foreign/role_training.py'
sys.modules['role_training']=foreign
try:
    import fresh_role_training
except RuntimeError:
    print('foreign verifier rejected before first import')
else:
    raise AssertionError('foreign cached role verifier accepted')
"""
        result=subprocess.run([sys.executable,'-c',program],cwd=Path(role.__file__).resolve().parent,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('rejected before first import',result.stdout)


if __name__=='__main__':unittest.main()
