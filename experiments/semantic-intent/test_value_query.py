"""Direct-query requirements; no player phrase interpretation or model predictions."""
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


class ValueQueryTests(unittest.TestCase):
    def test_context_and_all_choices_are_retained_while_scores_move_to_value_tokens(self):
        packet=dataset.rows('development',6)[0]['packet'];original=copy.deepcopy(packet)
        spec=profile.declaration(profile.VALUE_QUERY);self.assertEqual(spec['text'],'')
        self.assertEqual(spec['queryPolicy'],'field-equals-value.v1')
        tokenizer=Tokenizer();packed=protocol.pack(packet,profile.TokenizerView(tokenizer,spec))
        self.assertEqual(packet,original);self.assertEqual(tokenizer.segments[0],packet['context'])
        expected=[f"\n{g['id']}={c}" for g in protocol.validate(packet) for c in g['choices']]
        self.assertEqual(tokenizer.segments[1:],expected)
        cursor=len(Tokenizer().encode(packet['context']));positions=[]
        for text in expected:
            cursor+=len(Tokenizer().encode(text));positions.append(cursor-1)
        self.assertEqual(packed['positions'],positions)
        baseline=protocol.pack(packet,Tokenizer());self.assertEqual(packed['packetDigest'],baseline['packetDigest']);self.assertEqual(packed['ranges'],baseline['ranges'])
        self.assertLess(len(packed['tokens']),len(baseline['tokens']))
        capture=type('Capture',(),{'encode':lambda self,text,**kw:text})()
        view=profile.TokenizerView(capture,spec)
        for value in ['Éclat-unseen','registered name','alpha{beta}','a. Correct?']:
            self.assertEqual(view.encode(f'\nField resource: {value}. Correct?'),f'\nresource={value}')

    def test_other_query_encodings_and_declarations_stay_identical_and_drift_is_rejected(self):
        import literal_index as index
        for identifier in [profile.PROFILE,index.VERSION,index.ONLY]:
            view=profile.TokenizerView(Tokenizer(),profile.declaration(identifier))
            text='\nField resource: novel-identity. Correct?'
            self.assertEqual(view.encode(text),Tokenizer().encode(text))
        self.assertEqual(profile.declaration(index.VERSION)['textSha256'],'50edc3e0c93ad132b425a39a649cf9840c752a23c8ee41561a60c7d3c685e3d9')
        self.assertEqual(profile.declaration(index.ONLY)['text'],index.HEADER)
        spec=profile.declaration(profile.VALUE_QUERY)
        for bad in [{**spec,'queryPolicy':'other'},{**spec,'text':'role hints'},{**spec,'textSha256':'0'*64},{**spec,'id':'unknown'}]:
            with self.assertRaises(ValueError):profile.TokenizerView(Tokenizer(),bad)
        with self.assertRaises(ValueError):profile.TokenizerView(Tokenizer(),spec).encode('\nField unknown: value. Correct?')
        import contextlib,io,sys
        from test_role_training import RoleProfileTests
        helper=RoleProfileTests();self.addCleanup(helper.doCleanups)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);baseline,f,parent=helper.fixture(root)
            args=['trial','prepare','--parent',str(parent),'--parent-sha',trial.state.sha(parent),'--destination',str(root/'value'),'--input-profile',profile.VALUE_QUERY]
            with patch.object(sys,'argv',args),contextlib.redirect_stdout(io.StringIO()):trial.main()
            study=json.loads((root/'value/study.json').read_text());self.assertEqual(study['inputProfile'],spec);trial.verify(study)

if __name__=='__main__':unittest.main()
