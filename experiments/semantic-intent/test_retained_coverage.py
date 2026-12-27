"""Retained/compositional training contracts; no model-quality claim."""
from collections import Counter,defaultdict
import copy
import json
from pathlib import Path
import tempfile
import unittest
import retained_coverage as retained
import language_coverage as coverage
import dataset
import protocol
import training


class RetainedCoverageTests(unittest.TestCase):
    def test_balanced_mixture_preserves_original_and_f_rows_literally(self):
        original=dataset.rows('training',1024);before=copy.deepcopy(original)
        f=coverage.transformed(original);new=retained.transformed(original)
        self.assertEqual(original,before);self.assertEqual(new,retained.transformed(original))
        modes=defaultdict(list)
        for i,(a,b) in enumerate(zip(original,new)):
            for key in ['id','partition','goldFields','goldIntent']:self.assertEqual(a[key],b[key])
            for key in ['version','groups','maxTokens','budgetMs']:self.assertEqual(a['packet'][key],b['packet'][key])
            old_body=coverage.body(a['packet']['context']);new_body=coverage.body(b['packet']['context'])
            old_body.pop('originalRequest');new_body.pop('originalRequest');self.assertEqual(old_body,new_body)
            mode=a['goldFields']['mode'];slot=retained.slot(mode,len(modes[mode]));modes[mode].append(slot)
            if slot=='original':self.assertEqual(a,b)
            elif slot=='coverage':self.assertEqual(f[i],b)
            else:self.assertTrue(b['constructionFamily'].startswith('composed-'))
        for mode,slots in modes.items():
            for i in range(0,len(slots),4):self.assertEqual(Counter(slots[i:i+4]),{'original':1,'coverage':1,'composed':2})
            self.assertGreater(len({r['constructionFamily'] for r in new if r['goldFields']['mode']==mode and r['constructionFamily'].startswith('coverage-')}),1)
        training.verify_split(new,dataset.rows('development',60))

    def test_compositions_have_declared_meanings_and_both_short_and_long_nonactions(self):
        rows=retained.transformed(dataset.rows('training',4096));inventory=retained.inventory()
        families={r['constructionFamily'] for r in rows}
        self.assertTrue(families <= set(dataset.TRAIN_FAMILIES)|set(coverage.inventory('unused')['templates']['training'])|set(inventory['families']))
        text={mode:[coverage.body(r['packet']['context'])['originalRequest'] for r in rows if r['goldFields']['mode']==mode and r['constructionFamily'].startswith('composed-')] for mode in ['act','wait','clarify']}
        self.assertTrue(any('Cancel' in t for t in text['wait']));self.assertTrue(any('cancel' in t for t in text['wait']))
        self.assertTrue(any(len(t)<45 for t in text['wait']));self.assertTrue(any(len(t)>150 for t in text['wait']))
        self.assertTrue(any('history' in t.lower() for t in text['wait']))
        self.assertTrue(any('effect just described' in t.lower() for t in text['act']))
        self.assertTrue(any('current order' in t.lower() for t in text['act']))

    def test_writer_verifier_and_complete_development_sentence_exclusion(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source=root/'source';dataset.write_dataset(source,1024,60)
            seal=training.sha(source/'manifest.json')
            m=coverage.write_dataset(source,root/'mixed',seal,variant='retained-compositional')
            self.assertEqual(m['version'],retained.VERSION);self.assertEqual(m['variant'],'retained-compositional')
            self.assertEqual(m,coverage.verify_prepared(root/'mixed',source,seal))
            train=training.read_rows(root/'mixed/training.jsonl');dev=training.read_rows(source/'development.jsonl')
            self.assertEqual((root/'mixed/development.jsonl').read_bytes(),(source/'development.jsonl').read_bytes())
            self.assertFalse({coverage.body(r['packet']['context'])['originalRequest'] for r in train}&{coverage.body(r['packet']['context'])['originalRequest'] for r in dev})
            self.assertEqual(Counter(r['goldFields']['mode'] for r in train),Counter(r['goldFields']['mode'] for r in training.read_rows(source/'training.jsonl')))
            self.assertIn('retained_coverage.py',m['generatorSources'])
            with self.assertRaises(ValueError):coverage.write_dataset(source,root/'bad',seal,variant='other')
            m['variant']='coverage';(root/'mixed/manifest.json').write_text(json.dumps(m))
            with self.assertRaises(ValueError):coverage.verify_prepared(root/'mixed',source,seal)


if __name__=='__main__':unittest.main()
