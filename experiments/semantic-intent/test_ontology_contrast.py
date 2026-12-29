"""Requirements-first training authorship and admission; no model execution."""
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import additive_binding
import dataset
import domain
import durable_trial
import language_coverage as coverage
import language_trial
import ontology_contrast as contrast
import protocol
import training


class OntologyContrastTests(unittest.TestCase):
    def test_exact_declarations_and_no_eval_inputs(self):
        self.assertEqual(contrast.VERSION,'public-ontology-contrast.v1')
        self.assertEqual(contrast.VARIANTS,('ontology-contrast-control','ontology-contrast-grid'))
        for variant in contrast.VARIANTS:
            inv=contrast.inventory(variant)
            self.assertEqual(inv['version'],contrast.VERSION)
            self.assertEqual(inv['variant'],variant)
            self.assertEqual(inv['additionModeCounts'],{'act':920,'wait':368,'clarify':184})
            self.assertIn('marginals may differ',inv['comparison'])
            self.assertFalse(inv['privateDataRead']);self.assertEqual(inv['modelCalls'],0)
            with self.assertRaises(TypeError):contrast.additions(variant,development=[])
        for bad in [None,True,'grid','additive-binding',{},[]]:
            with self.assertRaises(ValueError):contrast.additions(bad)

    def test_exact_counts_retained_semantics_and_identical_nonactions(self):
        original=dataset.rows('training',128);before=copy.deepcopy(original)
        prefix=additive_binding.transformed(original);prefix_bytes=''.join(protocol.canonical(x)+'\n' for x in prefix).encode()
        populations={}
        for variant in contrast.VARIANTS:
            rows=contrast.transformed(original,variant)
            self.assertEqual(original,before);self.assertEqual(rows[:len(prefix)],prefix)
            self.assertTrue(''.join(protocol.canonical(x)+'\n' for x in rows).encode().startswith(prefix_bytes))
            extra=rows[len(prefix):];populations[variant]=extra
            self.assertEqual(len(extra),1472);self.assertEqual(len({x['id'] for x in rows}),len(rows))
            self.assertEqual(Counter(x['goldFields']['mode'] for x in extra),{'act':920,'wait':368,'clarify':184})
            self.assertEqual(extra,contrast.additions(variant));contrast.validate_additions(extra,variant)
            training.verify_split(rows,dataset.rows('development',60))
        control,grid=(populations[x] for x in contrast.VARIANTS)
        self.assertEqual(control[920:],grid[920:])
        self.assertFalse({protocol.digest(x['packet']) for x in control[:920]}&{protocol.digest(x['packet']) for x in grid[:920]})
        self.assertEqual(set(x['constructionFamily'] for x in control),set(x['constructionFamily'] for x in grid))

    def test_grid_all_identity_strength_roles_and_only_authored_differences(self):
        rows=contrast.additions(contrast.GRID)[:920];identities=domain.RESOURCES+dataset.CUSTOM_RESOURCES
        seen=Counter()
        for anchor_index,anchor in enumerate(identities):
            block=rows[anchor_index*20:(anchor_index+1)*20]
            references={}
            for strength_index,strength in enumerate(domain.STRENGTHS):
                a,b=block[strength_index*2:strength_index*2+2]
                ga,gb=a['goldFields'],b['goldFields']
                self.assertEqual(ga['resource'],anchor);self.assertEqual(gb['forbidden'],anchor)
                self.assertEqual(ga['forbidden'],gb['resource']);self.assertNotEqual(ga['resource'],ga['forbidden'])
                self.assertEqual(ga['strength'],strength);self.assertEqual(gb['strength'],strength)
                self.assertEqual({k:v for k,v in ga.items() if k not in ['resource','forbidden']},{k:v for k,v in gb.items() if k not in ['resource','forbidden']})
                ba=coverage.body(a['packet']['context']);bb=coverage.body(b['packet']['context'])
                self.assertEqual({k:v for k,v in ba.items() if k!='originalRequest'},{k:v for k,v in bb.items() if k!='originalRequest'})
                self.assertEqual(a['packet']['groups'],b['packet']['groups'])
                for role,row in enumerate([a,b]):
                    seen[anchor,strength,role]+=1
                    other={k:v for k,v in row['goldFields'].items() if k!='strength'}
                    if role in references:self.assertEqual(other,references[role])
                    references[role]=other
                    text=coverage.body(row['packet']['context'])['originalRequest']
                    self.assertIn('strength '+strength,text)
                    self.assertIn('Do not affect '+row['goldFields']['forbidden']+'.',text)
                    self.assertEqual(row['goldIntent'],domain.assemble(row['goldFields']))
        self.assertEqual(len(seen),920);self.assertEqual(set(seen.values()),{1})

    def test_definitions_knowledge_menus_and_gold_never_become_metadata(self):
        definitions={x['id']:x for x in dataset.resource_definitions(dataset.CUSTOM_RESOURCES)}
        for variant in contrast.VARIANTS:
            for row in contrast.additions(variant):
                body=coverage.body(row['packet']['context']);v=body['vocabulary']
                self.assertEqual(body['characterContext'],dataset.CHARACTER)
                self.assertEqual(len(v['resources']),12);self.assertTrue(set(domain.RESOURCES)<=set(v['resources']))
                self.assertEqual(len(v['concepts']),2)
                for item in v['concepts']:self.assertEqual(item,definitions[item['id']])
                self.assertEqual({g['id']:set(g['choices']) for g in row['packet']['groups']},{g['id']:set(g['choices']) for g in domain.groups(v['resources'])})
                for forbidden in [row['id'],row['constructionFamily'],'goldFields','pairIndex','anchorIndex',variant]:self.assertNotIn(forbidden,row['packet']['context'])
            dataset.validate_rows(contrast.additions(variant))

    def test_corruption_of_stable_meaning_or_swaps_is_rejected(self):
        original=contrast.additions(contrast.GRID)
        for case in ['definition','knowledge','menu','gold','pair','rows']:
            rows=copy.deepcopy(original)
            if case in ['definition','knowledge']:
                body=coverage.body(rows[0]['packet']['context'])
                if case=='definition':body['vocabulary']['concepts'][0]['definition']='Conflicting properties'
                else:body['characterContext']['knowledgeRevision']='silently-redefined'
                rows[0]['packet']['context']=json.dumps(body)
            elif case=='menu':rows[0]['packet']['groups'][0]['choices'].pop()
            elif case=='gold':rows[0]['goldFields']['strength']='10'
            elif case=='pair':rows[1]=copy.deepcopy(rows[0])
            else:rows.pop()
            with self.subTest(case=case),self.assertRaises(ValueError):contrast.validate_additions(rows,contrast.GRID)

    def test_complete_inventory_is_actual_authored_population(self):
        for variant in contrast.VARIANTS:
            rows=contrast.additions(variant);inv=contrast.inventory(variant)
            actual=contrast.population(rows)
            self.assertEqual(inv['additionPopulation'],actual)
            self.assertEqual(actual['rows'],1472)
            for field in ['resource','forbidden','strength','target','condition']:
                self.assertEqual(actual['actMarginals'][field],dict(sorted(Counter(x['goldFields'][field] for x in rows[:920]).items())))
            self.assertEqual(sum(x['count'] for x in actual['actJoint']),920)

    def test_exact_rate_admission_new_variants_without_legacy_bypass(self):
        cfg={'updates':3000,'optimizer':{'learningRate':.0001}}
        for variant in contrast.VARIANTS:
            manifest={'version':contrast.VERSION,'variant':variant,'partitions':{'training':{'rows':16472},'development':{'rows':3000}},'modeCounts':{'act':10295,'wait':4118,'clarify':2059}}
            durable_trial.validate_declared_rate(cfg,manifest)
            for key,value in [('version','public-additive-binding.v1'),('variant','grid'),('partitions',{'training':{'rows':16472.0}}),('partitions',{'training':{'rows':True}}),('partitions',{'training':{'rows':15000}}),('partitions',{'training':{'rows':16472},'development':{'rows':3000.0}}),('modeCounts',{'act':10295.0,'wait':4118,'clarify':2059}),('modeCounts',{})]:
                with self.subTest(key=key,value=value),self.assertRaises(ValueError):durable_trial.validate_declared_rate(cfg,{**manifest,key:value})
            for rate in [.0002,.0003,True,1,0,'0.0001',None,float('nan')]:
                with self.assertRaises(ValueError):durable_trial.validate_declared_rate({**cfg,'optimizer':{'learningRate':rate}},manifest)

    def test_source_closure_and_cached_authorship_origin_before_dynamic_imports(self):
        import test_language_trial
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);helper=test_language_trial.LanguageTrialTests();self.addCleanup(helper.doCleanups)
            _,args=helper.fixture(root)
            sealed=language_trial.prepare(*args,root/'second')
            self.assertIn(str(Path(contrast.__file__).resolve()),sealed['sources'])
            self.assertIn('ontology_contrast.py',coverage.sources(contrast.GRID))
            with patch.dict(sys.modules,{'ontology_contrast':types.SimpleNamespace(__file__='/foreign/ontology_contrast.py')}),patch.object(language_trial.probe,'dependencies',side_effect=AssertionError('dynamic imports too early')):
                with self.assertRaises(RuntimeError):language_trial.verify(sealed)

    def test_direct_durable_admission_rejects_foreign_cached_validator_before_import(self):
        foreign=types.ModuleType('ontology_contrast');foreign.__file__='/foreign/ontology_contrast.py'
        foreign.validate_manifest=lambda manifest:None
        cfg={'updates':3000,'optimizer':{'learningRate':.0001}}
        malformed={'version':'public-ontology-contrast.v1','variant':'not-an-admitted-variant',
                   'partitions':{'training':{'rows':1}}}
        with patch.dict(sys.modules,{'ontology_contrast':foreign}),self.assertRaises(RuntimeError):
            durable_trial.validate_declared_rate(cfg,malformed)

    def test_standalone_dispatch_inventory_and_writer_reject_foreign_cached_author(self):
        foreign=types.ModuleType('ontology_contrast');foreign.__file__='/foreign/ontology_contrast.py'
        foreign.VERSION=contrast.VERSION;foreign.inventory=contrast.inventory
        foreign.transformed=contrast.transformed;foreign.retention=lambda *args:{}
        foreign.validate_manifest=lambda manifest:None;foreign.validate_retention=lambda *args:None
        foreign.MODE_COUNTS={'act':1020,'wait':408,'clarify':204}
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'source';dataset.write_dataset(source,128,60)
            entries=[lambda:coverage.variant_parts(contrast.GRID),lambda:coverage.inventory('source-sha',contrast.GRID),
                     lambda:coverage.write_dataset(source,root/'forged',training.sha(source/'manifest.json'),variant=contrast.GRID)]
            for index,entry in enumerate(entries):
                with self.subTest(entry=index),patch.dict(sys.modules,{'ontology_contrast':foreign}),self.assertRaises(RuntimeError):entry()

    def test_full_preparation_binds_rebuilt_prefix_and_rejects_rehashed_corruption(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'source';dataset.write_dataset(source,12000,3000)
            seal=training.sha(source/'manifest.json');before={p.name:training.sha(p) for p in source.iterdir()}
            original=training.read_rows(source/'training.jsonl');prefix=additive_binding.transformed(original)
            expected=''.join(protocol.canonical(x)+'\n' for x in prefix).encode()
            self.assertEqual(hashlib.sha256(expected).hexdigest(),contrast.RETAINED_SHA256)
            for variant in contrast.VARIANTS:
                dest=root/variant;m=coverage.write_dataset(source,dest,seal,variant=variant)
                self.assertEqual(m,coverage.verify_prepared(dest,source,seal));self.assertEqual(m['version'],contrast.VERSION)
                self.assertEqual(m['partitions']['training']['rows'],16472)
                self.assertEqual(m['modeCounts'],{'act':10295,'wait':4118,'clarify':2059})
                self.assertEqual(m['retention']['retainedTrainingSha256'],contrast.RETAINED_SHA256)
                self.assertEqual(m['retention']['sourceTrainingRows'],12000)
                self.assertEqual(m['retention']['retainedRows'],15000)
                self.assertTrue((dest/'training.jsonl').read_bytes().startswith(expected))
                self.assertEqual((source/'development.jsonl').read_bytes(),(dest/'development.jsonl').read_bytes())
                self.assertIn('ontology_contrast.py',m['generatorSources'])
                with self.assertRaises(FileExistsError):coverage.write_dataset(source,dest,seal,variant=variant)
                data=(dest/'training.jsonl').read_bytes();manifest=(dest/'manifest.json').read_bytes()
                for index in [0,15000]:
                    rows=list(map(json.loads,data.splitlines()));rows[index]['id']='corrupt-retained-or-new'
                    (dest/'training.jsonl').write_text(''.join(protocol.canonical(x)+'\n' for x in rows))
                    changed={**m,'files':{**m['files'],'training.jsonl':training.sha(dest/'training.jsonl')}}
                    (dest/'manifest.json').write_text(json.dumps(changed))
                    with self.assertRaises(ValueError):coverage.verify_prepared(dest,source,seal)
                    (dest/'training.jsonl').write_bytes(data);(dest/'manifest.json').write_bytes(manifest)
                (dest/'manifest.json').write_text(json.dumps({**m,'retention':{**m['retention'],'retainedRows':15000.0}}))
                with self.assertRaises(ValueError):coverage.verify_prepared(dest,source,seal)
            self.assertEqual(before,{p.name:training.sha(p) for p in source.iterdir()})

    def test_small_or_wrong_original_source_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for count,seed in [(128,17),(12000,18)]:
                source=root/str(count);dataset.write_dataset(source,count,60,seed)
                dest=root/('bad-'+str(count))
                with self.assertRaises(ValueError):coverage.write_dataset(source,dest,training.sha(source/'manifest.json'),variant=contrast.GRID)
                self.assertFalse(dest.exists())

    def test_cli_exact_variants_and_fresh_cpu_imports(self):
        import contextlib,io
        with contextlib.redirect_stderr(io.StringIO()),patch.object(sys,'argv',['coverage','--help']),self.assertRaises(SystemExit) as exc:coverage.main()
        self.assertEqual(exc.exception.code,0)
        code="import sys;sys.path.insert(0,'experiments/semantic-intent');import ontology_contrast,language_coverage,language_trial,durable_trial;assert not {'mlx','numpy','transformers','torch'} & set(sys.modules);print(ontology_contrast.VERSION)"
        result=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,check=True)
        self.assertEqual(result.stdout.strip(),contrast.VERSION)


if __name__=='__main__':unittest.main()
