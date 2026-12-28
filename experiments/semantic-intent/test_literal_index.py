"""Requirements-first literal metadata tests; no model predictions or gold repair."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import dataset
import protocol
import role_profile as profile
import role_training as trial
from test_training import Tokenizer


class LiteralIndexTests(unittest.TestCase):
    def test_mentions_without_role_definitions_are_separate_while_old_profiles_stay_identical(self):
        import literal_index as index
        import contextlib,io,sys
        only=profile.declaration(index.ONLY)
        self.assertEqual(only['id'],'literal-mentions.v1');self.assertEqual(only['text'],index.HEADER)
        self.assertIn(index.ONLY,profile.SUPPORTED)
        self.assertNotIn('Semantic field definitions',only['text'])
        self.assertEqual(profile.declaration(index.VERSION)['textSha256'],'50edc3e0c93ad132b425a39a649cf9840c752a23c8ee41561a60c7d3c685e3d9')
        self.assertEqual(profile.declaration(),profile.roles().declaration(profile.PROFILE))
        packet=dataset.rows('development',6)[0]['packet'];original=packet['context']
        delegate=type('Capture',(),{'encode':lambda self,text,**kw:text})()
        actual=profile.TokenizerView(delegate,only).encode(original)
        combined=profile.declaration(index.VERSION);both=profile.TokenizerView(delegate,combined).encode(original)
        self.assertEqual(actual[len(only['text']):],both[len(combined['text']):])
        from test_role_training import RoleProfileTests
        helper=RoleProfileTests();self.addCleanup(helper.doCleanups)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);baseline,f,parent=helper.fixture(root)
            args=['trial','prepare','--parent',str(parent),'--parent-sha',trial.state.sha(parent),'--destination',str(root/'mentions'),'--input-profile',index.ONLY]
            with patch.object(sys,'argv',args),contextlib.redirect_stdout(io.StringIO()):trial.main()
            study=json.loads((root/'mentions/study.json').read_text());self.assertEqual(study['inputProfile'],only);trial.verify(study)
        with self.assertRaises(ValueError):index.declaration(profile.declaration(),'unknown')

    def test_profile_separately_declared_all_mentions_and_unchanged_query_encoding(self):
        import literal_index as index
        row=dataset.rows('development',6)[0];packet=copy.deepcopy(row['packet']);before=copy.deepcopy(packet)
        spec=profile.declaration(index.VERSION);self.assertEqual(spec['id'],'literal-index.v1')
        self.assertNotEqual(spec,profile.declaration());view=profile.TokenizerView(Tokenizer(),spec)
        packed=protocol.pack(packet,view);self.assertEqual(packet,before)
        self.assertGreater(len(packed['tokens']),len(protocol.pack(packet,Tokenizer())['tokens']))
        for group in packet['groups']:
            for choice in group['choices']:
                query=f"\nField {group['id']}: {choice}. Correct?"
                self.assertEqual(view.encode(query),Tokenizer().encode(query))
        for bad in [{**spec,'text':spec['text']+'changed'},{**spec,'encoderPolicy':'other'},{**spec,'id':'unknown'},None]:
            with self.assertRaises(ValueError):profile.TokenizerView(Tokenizer(),bad)

    def test_literal_boundaries_offsets_case_unicode_overlap_and_no_role_selection(self):
        import literal_index as index
        body={'vocabulary':{'resources':['light','lightning','azure-grain','Éclat'],'targetPolicies':{'Mira':{},'Mira Moon':{}}},'characterContext':{},'originalRequest':'LIGHTNING, light. Do not affect light; azure-grain stays azure-grain. ÉCLAT for MIRA MOON.'}
        before=copy.deepcopy(body);records=index.mentions(body,['none','selected','light'])
        self.assertEqual(body,before)
        self.assertEqual(records,sorted(records,key=lambda r:(r['start'],r['end'],r['identity'])))
        for item in records:
            self.assertEqual(set(item),{'identity','start','end','text'})
            self.assertEqual(item['text'],body['originalRequest'][item['start']:item['end']])
        self.assertEqual([x['text'] for x in records if x['identity']=='light'],['light','light'])
        self.assertEqual([x['text'] for x in records if x['identity']=='azure-grain'],['azure-grain','azure-grain'])
        self.assertTrue(any(x['identity']=='Éclat' and x['text']=='ÉCLAT' for x in records))
        self.assertTrue(any(x['identity']=='Mira' for x in records));self.assertTrue(any(x['identity']=='Mira Moon' for x in records))
        self.assertFalse(any(x['identity'] in ['life','heat','none','selected'] for x in records))
        self.assertEqual(records,index.mentions(body,list(reversed(['selected','none','light']))))
        self.assertEqual(index.mentions({**body,'originalRequest':'unprovided alias, lights, skylight, unLIGHTning'},[]),[])

    def test_malformed_vocabulary_rejected_and_index_is_metadata_not_a_new_body(self):
        import literal_index as index
        body={'vocabulary':{'resources':['life'],'targetPolicies':{}},'characterContext':{},'originalRequest':'life and life'}
        for vocabulary in [None,{}, {'resources':None,'targetPolicies':{}},{'resources':[''],'targetPolicies':{}},{'resources':[1],'targetPolicies':{}},{'resources':['life'],'targetPolicies':[]},{'resources':['life'],'targetPolicies':{'':{}}}]:
            with self.assertRaises(ValueError):index.mentions({**body,'vocabulary':vocabulary},[])
        for request in [None,1]:
            with self.assertRaises(ValueError):index.mentions({**body,'originalRequest':request},[])
        for candidates in [None,[''],[1]]:
            with self.assertRaises(ValueError):index.mentions(body,candidates)
        for invalid in [None,{**body,'goldFields':{}},{}]:
            with self.assertRaises(ValueError):index.mentions(invalid,[])
        row=dataset.rows('development',6)[0];packet=row['packet'];original=packet['context']
        spec=profile.declaration(index.VERSION)
        delegate=type('Capture',(),{'encode':lambda self,text,**kw:text})()
        text=profile.TokenizerView(delegate,spec).encode(original)
        self.assertTrue(text.startswith(spec['text']));self.assertTrue(text.endswith(original))
        metadata=text[len(spec['text']):-len(original)].strip();decoded=json.loads(metadata)
        self.assertEqual(set(decoded),{'knownLiteralMentions'})
        self.assertTrue(all(set(x)=={'identity','start','end','text'} for x in decoded['knownLiteralMentions']))

    def test_source_bound_preparation_and_cli_choose_profile_without_changing_default(self):
        import literal_index as index
        from test_role_training import RoleProfileTests
        helper=RoleProfileTests();self.addCleanup(helper.doCleanups)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);baseline,f,parent=helper.fixture(root)
            with patch.object(trial.probe,'dependencies',return_value=(f,None)):
                study=trial.prepare(parent,trial.state.sha(parent),root/'literal',input_profile=index.VERSION)
                self.assertEqual(baseline['inputProfile'],profile.declaration())
                self.assertEqual(study['inputProfile'],profile.declaration(index.VERSION));trial.verify(study)
                self.assertIn(str(Path(index.__file__).resolve()),study['sources'])
                changed=copy.deepcopy(study);changed['inputProfile']=baseline['inputProfile']
                self.assertNotEqual(changed,study)
                import sys,contextlib,io
                with patch.object(sys,'argv',['trial','prepare','--parent',str(parent),'--parent-sha',trial.state.sha(parent),'--destination',str(root/'cli-literal'),'--input-profile',index.VERSION]),contextlib.redirect_stdout(io.StringIO()):trial.main()
                self.assertEqual(json.loads((root/'cli-literal/study.json').read_text())['inputProfile'],study['inputProfile'])
                with self.assertRaises(ValueError):trial.prepare(parent,trial.state.sha(parent),root/'bad',input_profile='unknown')
                with patch.object(sys,'argv',['trial','run','--input-profile',index.VERSION]),contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit):trial.main()

if __name__=='__main__':unittest.main()
