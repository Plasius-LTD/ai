"""Requirements-first authored training-data contracts; no model qualification."""
import copy
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
import binding_curriculum as binding
import dataset
import domain
import language_coverage as coverage
import retained_coverage as retained
import protocol
import training


class BindingCurriculumTests(unittest.TestCase):
    def test_exact_three_of_four_retention_and_unchanged_semantic_identity(self):
        originals=dataset.rows('training',128);prior=retained.transformed(originals);before=copy.deepcopy(originals)
        result=binding.transformed(originals);counters=Counter()
        self.assertEqual(result,binding.transformed(originals));self.assertEqual(originals,before)
        for source,g,new in zip(originals,prior,result):
            mode=source['goldFields']['mode'];replace=counters[mode]%4==3;counters[mode]+=1
            if not replace:self.assertEqual(new,g);continue
            self.assertNotEqual(new['packet']['context'],g['packet']['context'])
            for key in ['id','partition','goldFields','goldIntent']:self.assertEqual(new[key],source[key])
            for key in ['version','groups','maxTokens','budgetMs']:self.assertEqual(new['packet'][key],source['packet'][key])
            a=coverage.body(source['packet']['context']);b=coverage.body(new['packet']['context'])
            self.assertEqual({k:v for k,v in a.items() if k!='originalRequest'},{k:v for k,v in b.items() if k!='originalRequest'})
            if mode=='act':
                text=b['originalRequest'];gold=source['goldFields']
                for k in ['resource','shape','strength','reach','duration']:self.assertIn(gold[k],text)
                self.assertIn(dataset.TARGET_WORDS[gold['target']],text)
                self.assertIn('not',text) if gold['forbidden']!='none' else self.assertIn('excluded',text)
        self.assertEqual(Counter(r['goldFields']['mode'] for r in result),Counter(r['goldFields']['mode'] for r in originals))
        self.assertTrue(set(r['constructionFamily'] for r in result)&set(binding.FAMILIES))
        self.assertEqual(dataset.validate_rows(result)['rows'],128)
        dev=dataset.rows('development',60)
        self.assertFalse({coverage.body(r['packet']['context'])['originalRequest'] for r in result}&{coverage.body(r['packet']['context'])['originalRequest'] for r in dev})

    def test_same_fixed_schedule_controller_accepts_only_verified_new_corpus(self):
        import test_language_trial
        import language_trial
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);helper=test_language_trial.LanguageTrialTests();self.addCleanup(helper.doCleanups)
            old,args=helper.fixture(root)
            corpus=root/'binding';coverage.write_dataset(root/'data',corpus,training.sha(root/'data/manifest.json'),variant='retained-binding')
            study=language_trial.prepare(*args[:3],corpus,root/'binding-trial',updates=6000)
            language_trial.verify(study)
            self.assertEqual(study['config']['updates'],6000)
            self.assertEqual({k:v for k,v in study['config'].items() if k not in language_trial.DATA_KEYS|{'updates'}},{k:v for k,v in old['config'].items() if k not in language_trial.DATA_KEYS|{'updates'}})
            self.assertIn(str(Path(binding.__file__).resolve()),study['sources'])
            (corpus/'training.jsonl').write_text('drift')
            with self.assertRaises((ValueError,RuntimeError)):language_trial.verify(study)

    def test_variant_roundtrip_split_byte_identity_and_rehashed_repair_rejection(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source=root/'original';dataset.write_dataset(source,128,60)
            dest=root/'binding';seal=training.sha(source/'manifest.json')
            manifest=coverage.write_dataset(source,dest,seal,variant='retained-binding')
            self.assertFalse(manifest['qualified']);self.assertEqual(manifest['modelCalls'],0)
            self.assertEqual((dest/'development.jsonl').read_bytes(),(source/'development.jsonl').read_bytes())
            self.assertEqual(manifest['version'],binding.VERSION)
            self.assertEqual(coverage.verify_prepared(dest,source,seal),manifest)
            with self.assertRaises(FileExistsError):coverage.write_dataset(source,dest,seal,variant='retained-binding')
            rows=training.read_rows(dest/'training.jsonl');rows[0]['goldFields']['strength']='8';rows[0]['goldIntent']=domain.assemble(rows[0]['goldFields'])
            (dest/'training.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in rows))
            manifest['files']['training.jsonl']=training.sha(dest/'training.jsonl');(dest/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):coverage.verify_prepared(dest,source,seal)


if __name__=='__main__':unittest.main()
