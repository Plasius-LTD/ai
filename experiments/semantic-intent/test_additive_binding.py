"""Requirements-first additive authorship; no model-quality evidence."""
from collections import Counter
import copy
import json
from pathlib import Path
import tempfile
import unittest
import additive_binding as additive
import binding_curriculum as binding
import dataset
import language_coverage as coverage
import language_trial as trial
import protocol
import retained_coverage as retained
import training


class AdditiveBindingTests(unittest.TestCase):
    def test_keeps_every_g_row_and_adds_only_binding_rows_with_unique_identity(self):
        original=dataset.rows('training',128);before=copy.deepcopy(original);g=retained.transformed(original);b=binding.transformed(original)
        result=additive.transformed(original);self.assertEqual(result,additive.transformed(original));self.assertEqual(original,before)
        self.assertEqual(result[:128],g);self.assertEqual(len(result),160);self.assertEqual(len({r['id'] for r in result}),160)
        appended=[r for r in b if r['constructionFamily'].startswith('binding-')]
        for got,expected in zip(result[128:],appended):
            self.assertEqual(got,{**expected,'id':'binding-addition:'+expected['id']})
        self.assertEqual(Counter(r['goldFields']['mode'] for r in result),Counter({'act':100,'wait':40,'clarify':20}))
        training.verify_split(result,dataset.rows('development',60))
    def test_population_inventory_roundtrip_and_rehashed_label_or_prefix_corruption_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'source';dataset.write_dataset(source,128,60);seal=training.sha(source/'manifest.json');dest=root/'additive'
            m=coverage.write_dataset(source,dest,seal,variant='additive-binding')
            self.assertEqual(m['version'],additive.VERSION);self.assertEqual(m['partitions']['training']['rows'],160)
            self.assertEqual((dest/'development.jsonl').read_bytes(),(source/'development.jsonl').read_bytes());self.assertFalse(m['qualified']);self.assertEqual(m['modelCalls'],0)
            inv=json.loads((dest/'training-inventory.json').read_text());self.assertEqual(inv['compositionalAuthorship'],additive.inventory())
            self.assertEqual(coverage.verify_prepared(dest,source,seal),m)
            original=(dest/'training.jsonl').read_bytes()
            for index in [0,128]:
                rows=list(map(json.loads,original.splitlines()));rows[index]['id']='rewritten';(dest/'training.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in rows))
                changed={**m,'files':{**m['files'],'training.jsonl':training.sha(dest/'training.jsonl')}};(dest/'manifest.json').write_text(json.dumps(changed))
                with self.assertRaises(ValueError):coverage.verify_prepared(dest,source,seal)
                (dest/'training.jsonl').write_bytes(original);(dest/'manifest.json').write_text(json.dumps(m))
            with self.assertRaises(FileExistsError):coverage.write_dataset(source,dest,seal,variant='additive-binding')
    def test_sealed_rate_parent_accepts_only_verified_additive_corpus_and_full_source_closure(self):
        import test_language_trial
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);helper=test_language_trial.LanguageTrialTests();self.addCleanup(helper.doCleanups);old,args=helper.fixture(root)
            corpus=root/'additive';coverage.write_dataset(root/'data',corpus,training.sha(root/'data/manifest.json'),variant='additive-binding')
            study=trial.prepare(*args[:3],corpus,root/'additive-trial',learning_rate=.0002);trial.verify(study)
            self.assertIn(str(Path(additive.__file__).resolve()),study['sources']);self.assertEqual(study['config']['updates'],3000)
            self.assertEqual(study['config']['optimizer'],{**old['config']['optimizer'],'learningRate':.0002})
            (corpus/'training.jsonl').write_text('drift')
            with self.assertRaises((RuntimeError,ValueError)):trial.verify(study)

if __name__=='__main__':unittest.main()
