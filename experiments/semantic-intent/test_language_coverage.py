"""Training-surface coverage contracts; no model or private bank is involved."""
from collections import Counter
import copy
import json
from pathlib import Path
import tempfile
import unittest
import language_coverage as coverage
import dataset
import protocol
import training


class LanguageCoverageTests(unittest.TestCase):
    def fixture(self, root):
        source=root/'source';dataset.write_dataset(source,256,60)
        return source,training.sha(source/'manifest.json')

    def test_training_labels_menus_knowledge_and_mode_counts_are_literal_and_dev_bytes_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source,seal=self.fixture(root);before={p.name:p.read_bytes() for p in source.iterdir()}
            m=coverage.write_dataset(source,root/'coverage',seal)
            self.assertEqual(m,coverage.verify_prepared(root/'coverage',source,seal))
            self.assertFalse(m['qualified']);self.assertEqual(m['modelCalls'],0)
            self.assertEqual((source/'development.jsonl').read_bytes(),(root/'coverage/development.jsonl').read_bytes())
            old=training.read_rows(source/'training.jsonl');new=training.read_rows(root/'coverage/training.jsonl')
            self.assertEqual(Counter(r['goldFields']['mode'] for r in old),Counter(r['goldFields']['mode'] for r in new))
            self.assertEqual(len({r['constructionFamily'] for r in new}),22)
            inv=json.loads((root/'coverage/training-inventory.json').read_text())
            self.assertEqual(set(inv['templates']['training']),{r['constructionFamily'] for r in new})
            for a,b in zip(old,new):
                for k in ['id','partition','goldFields','goldIntent']:self.assertEqual(a[k],b[k])
                for k in ['version','groups','maxTokens','budgetMs']:self.assertEqual(a['packet'][k],b['packet'][k])
                x=coverage.body(a['packet']['context']);y=coverage.body(b['packet']['context'])
                self.assertNotEqual(x.pop('originalRequest'),y.pop('originalRequest'));self.assertEqual(x,y)
                self.assertNotEqual(a['packet']['requestId'],b['packet']['requestId'])
            training.verify_split(new,training.read_rows(root/'coverage/development.jsonl'))
            self.assertEqual(before,{p.name:p.read_bytes() for p in source.iterdir()})
            old_plan=training.plan_batches(256,3000,4,17);self.assertEqual(old_plan,training.plan_batches(len(new),3000,4,17))

    def test_generation_is_deterministic_and_does_not_copy_development_sentences(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source,seal=self.fixture(root)
            coverage.write_dataset(source,root/'one',seal);coverage.write_dataset(source,root/'two',seal)
            self.assertEqual({p.name:p.read_bytes() for p in (root/'one').iterdir()},{p.name:p.read_bytes() for p in (root/'two').iterdir()})
            train=training.read_rows(root/'one/training.jsonl');dev=training.read_rows(source/'development.jsonl')
            self.assertFalse({coverage.body(r['packet']['context'])['originalRequest'] for r in train}&{coverage.body(r['packet']['context'])['originalRequest'] for r in dev})
            text='\n'.join(coverage.body(r['packet']['context'])['originalRequest'] for r in train)
            self.assertIn('not a cancellation',text);self.assertIn('cancel the outstanding',text)
            self.assertIn('plan just described',text);self.assertIn('current order',text)

    def test_overwrite_nested_output_and_source_drift_are_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source,seal=self.fixture(root)
            coverage.write_dataset(source,root/'out',seal)
            before={p.name:p.read_bytes() for p in (root/'out').iterdir()}
            with self.assertRaises(FileExistsError):coverage.write_dataset(source,root/'out',seal)
            self.assertEqual(before,{p.name:p.read_bytes() for p in (root/'out').iterdir()})
            with self.assertRaises(ValueError):coverage.write_dataset(source,source/'nested',seal)
            (source/'training.jsonl').write_text('changed')
            with self.assertRaises(ValueError):coverage.write_dataset(source,root/'wrong',seal)
            self.assertFalse((root/'wrong').exists())

    def test_rehashed_label_development_or_source_identity_edits_cannot_pass(self):
        for case in ['label','development','sources','mode-count','declaration']:
            with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
                root=Path(td);source,seal=self.fixture(root);dest=root/'out';coverage.write_dataset(source,dest,seal)
                m=json.loads((dest/'manifest.json').read_text())
                if case=='label':
                    rows=training.read_rows(dest/'training.jsonl');rows[0]['goldFields']['mode']='wait'
                    (dest/'training.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in rows));m['files']['training.jsonl']=training.sha(dest/'training.jsonl')
                elif case=='development':
                    (dest/'development.jsonl').write_text((dest/'development.jsonl').read_text()+' ');m['files']['development.jsonl']=training.sha(dest/'development.jsonl')
                elif case=='sources':m['generatorSources']['language_coverage.py']='0'*64
                elif case=='mode-count':m['modeCounts']['act']=0
                else:m['qualified']=True
                (dest/'manifest.json').write_text(json.dumps(m))
                with self.assertRaises(ValueError):coverage.verify_prepared(dest,source,seal)


if __name__=='__main__':unittest.main()
