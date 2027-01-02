"""Public direction authorship contract; no model or frozen probes."""
import copy
import json
import sys
from unittest.mock import patch
from types import SimpleNamespace
from collections import Counter
from pathlib import Path
import tempfile
import unittest
import additive_binding
import dataset
import domain
import language_coverage as coverage
import protocol
import training


class FlowLanguageTests(unittest.TestCase):
    def test_matched_candidate_changes_only_alternate_active_rows(self):
        originals=dataset.rows('training',320,seed=719)
        control=additive_binding.transformed(originals)
        before=copy.deepcopy(originals)
        version, render, inventory=coverage.variant_parts('flow-language-contrast')
        candidate=render(originals)
        self.assertEqual(version,'public-flow-language-contrast.v1')
        self.assertEqual(originals,before)
        self.assertEqual(candidate,render(originals))
        self.assertEqual(len(candidate),len(control))
        counts=Counter(); families=Counter(); paired=Counter()
        for a,b in zip(control,candidate):
            gold=a['goldFields']; flow=gold['flow']
            changed=gold['mode']=='act' and counts[flow]%2==0
            if gold['mode']=='act': counts[flow]+=1
            if not changed:
                self.assertEqual(a,b);continue
            self.assertNotEqual(a['packet']['requestId'],b['packet']['requestId'])
            self.assertEqual({k:v for k,v in a.items() if k not in ['packet','constructionFamily']},
                             {k:v for k,v in b.items() if k not in ['packet','constructionFamily']})
            self.assertEqual({k:v for k,v in a['packet'].items() if k not in ['context','requestId']},
                             {k:v for k,v in b['packet'].items() if k not in ['context','requestId']})
            source=coverage.body(a['packet']['context']); target=coverage.body(b['packet']['context'])
            self.assertEqual({k:v for k,v in source.items() if k!='originalRequest'},
                             {k:v for k,v in target.items() if k!='originalRequest'})
            text=target['originalRequest']
            self.assertNotRegex(text.lower(),r'\b'+flow+r'\b')
            for field in ('resource','shape','strength','reach','duration'):
                self.assertIn(gold[field],text)
            self.assertIn(dataset.TARGET_WORDS[gold['target']],text)
            if gold['forbidden']!='none':self.assertIn('Do not affect '+gold['forbidden'],text)
            self.assertTrue(text.endswith(dataset.CONDITION_WORDS[gold['condition']]))
            protocol.validate(b['packet'])
            families[b['constructionFamily']]+=1
            paired[flow,b['constructionFamily']]+=1
        self.assertEqual(set(families),set(inventory['families'])-set(additive_binding.inventory()['families']))
        for flow in domain.FLOW:
            values=[paired[flow,name] for name in families]
            self.assertLessEqual(max(values)-min(values),1)
            self.assertEqual(sum(values),(counts[flow]+1)//2)
        dataset.validate_rows(candidate)

    def test_disposable_direction_minimal_pairs(self):
        import flow_language as flow
        gold={**dataset.DEFAULTS,'mode':'act','resource':'copper-charge','shape':'cone',
              'strength':'7','reach':'far','duration':'brief','target':'Soren','forbidden':'heat','condition':'burning'}
        # These contrast frames were not sampled from the frozen source or probes.
        expected={
            'create':('into being','from nothing','not exist'),
            'remove':('no longer exists','out of existence','cease to exist'),
            'inbound':('into yourself','into you','to yourself'),
            'outbound':('from yourself','from you','your own'),
        }
        for i in range(3):
            rendered=[]
            for name in domain.FLOW:
                text=flow.text({**gold,'flow':name},i)
                self.assertIn(expected[name][i],text)
                self.assertNotRegex(text.lower(),r'\b(?:create|remove|inbound|outbound)\b')
                self.assertIn('copper-charge',text)
                self.assertIn('Soren',text)
                self.assertIn('Do not affect heat.',text)
                rendered.append(text)
            self.assertEqual(len(set(rendered)),4)
        with self.assertRaises(ValueError):flow.text(gold,3)
        with self.assertRaises(ValueError):flow.text(dataset.DEFAULTS,0)

    def test_immutable_preparation_and_drift_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'original';dataset.write_dataset(source,320,60,seed=719)
            seal=training.sha(source/'manifest.json');dest=root/'candidate'
            manifest=coverage.write_dataset(source,dest,seal,variant='flow-language-contrast')
            self.assertFalse(manifest['qualified']);self.assertEqual(manifest['modelCalls'],0)
            self.assertEqual((source/'development.jsonl').read_bytes(),(dest/'development.jsonl').read_bytes())
            self.assertIn('flow_language.py',manifest['generatorSources'])
            self.assertEqual(coverage.verify_prepared(dest,source,seal),manifest)
            with self.assertRaises(FileExistsError):coverage.write_dataset(source,dest,seal,variant='flow-language-contrast')
            rows=training.read_rows(dest/'training.jsonl');rows[0]['packet']['context']+=' drift'
            (dest/'training.jsonl').write_text(''.join(protocol.canonical(r)+'\n' for r in rows))
            with self.assertRaises(ValueError):coverage.verify_prepared(dest,source,seal)
            manifest['files']['training.jsonl']=training.sha(dest/'training.jsonl')
            (dest/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):coverage.verify_prepared(dest,source,seal)

    def test_controller_seals_author_and_rejects_foreign_import(self):
        import language_trial
        import test_language_trial
        with patch.dict(sys.modules,{'flow_language':SimpleNamespace(__file__='/foreign/flow_language.py')}):
            with self.assertRaises(RuntimeError):coverage.variant_parts('flow-language-contrast')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);helper=test_language_trial.LanguageTrialTests();self.addCleanup(helper.doCleanups)
            old,args=helper.fixture(root)
            dest=root/'candidate';coverage.write_dataset(root/'data',dest,training.sha(root/'data/manifest.json'),variant='flow-language-contrast')
            study=language_trial.prepare(*args[:3],dest,root/'flow-trial',updates=6000)
            language_trial.verify(study)
            self.assertIn(str(Path(__file__).with_name('flow_language.py').resolve()),study['sources'])
            self.assertEqual({k:v for k,v in study['config'].items() if k not in language_trial.DATA_KEYS|{'updates'}},
                             {k:v for k,v in old['config'].items() if k not in language_trial.DATA_KEYS|{'updates'}})
            (dest/'training.jsonl').write_text('drift')
            with self.assertRaises((ValueError,RuntimeError)):language_trial.verify(study)


if __name__=='__main__':unittest.main()
