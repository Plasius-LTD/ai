"""Fixed hybrid query requirements; no gold-based policy or model predictions."""
import copy
import hashlib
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

HYBRID='literal-hybrid-query.v1'

class HybridQueryTests(unittest.TestCase):
    def test_same_literal_context_and_every_choice_with_only_two_fixed_query_changes(self):
        packet=copy.deepcopy(dataset.rows('development',6)[0]['packet']);before=copy.deepcopy(packet)
        spec=profile.declaration(HYBRID);self.assertIn(HYBRID,profile.SUPPORTED)
        self.assertEqual(spec['valueQueryFields'],['strength','forbidden'])
        delegate=Tokenizer();packed=protocol.pack(packet,profile.TokenizerView(delegate,spec))
        other=Tokenizer();baseline=protocol.pack(packet,profile.TokenizerView(other,profile.declaration('literal-mentions.v1')))
        self.assertEqual(delegate.segments[0],other.segments[0]);self.assertEqual(packet,before)
        expected=[]
        for group in packet['groups']:
            for choice in group['choices']:
                expected.append(f"\n{group['id']}={choice}" if group['id'] in ['strength','forbidden'] else f"\nField {group['id']}: {choice}. Correct?")
        self.assertEqual(delegate.segments[1:],expected)
        cursor=len(Tokenizer().encode(delegate.segments[0]));positions=[]
        for segment in expected:
            cursor+=len(Tokenizer().encode(segment));positions.append(cursor-1)
        self.assertEqual(packed['positions'],positions);self.assertEqual(len(positions),sum(len(g['choices']) for g in packet['groups']))
        self.assertEqual(packed['ranges'],baseline['ranges']);self.assertEqual(packed['packetDigest'],baseline['packetDigest'])
        self.assertLess(len(packed['tokens']),len(baseline['tokens']))

    def test_all_five_older_declarations_and_query_policies_stay_identical(self):
        expected={'field-context.v1':'b1e6159d0f8a92ff40e035662bfabb0f50fdb98aa4fdac9eb600526598b3ec4b','literal-index.v1':'bdba938fd01bd6cafc06aa1a0c003f37cdbe5f1675fc3608e9ff3da1e04eebf7','literal-mentions.v1':'403a98d4083f165085fb98e40a60499f9b034527099550f10bf49ec3d6e88e88','field-value-query.v1':'94dfd6f889beb7eeb22274a92d4b4c8811f72d7defe4319159f8b321d3821cd8','field-typed-heads.v1':'689e64aab53c2432db7d50deaa0ab119f8475037346cb39cc5ffb90daaf2c9a4'}
        capture=type('Capture',(),{'encode':lambda self,text,**kwargs:text})()
        for name,digest in expected.items():
            spec=profile.declaration(name);self.assertEqual(hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest(),digest)
            view=profile.TokenizerView(capture,spec)
            for field in ['strength','forbidden','mode']:
                query=f'\nField {field}: unseen-value. Correct?'
                self.assertEqual(view.encode(query),f'\n{field}=unseen-value' if name=='field-value-query.v1' else query)

    def test_complete_arbitrary_values_are_never_interpreted_or_repaired(self):
        capture=type('Capture',(),{'encode':lambda self,text,**kwargs:text})()
        view=profile.TokenizerView(capture,profile.declaration(HYBRID))
        for value in ['1','10','Éclat-unseen','lightning','new spell name','a. Correct?','alpha{beta}\nmore']:
            for field in ['strength','forbidden','resource','target','mode']:
                q=f'\nField {field}: {value}. Correct?'
                self.assertEqual(view.encode(q),f'\n{field}={value}' if field in ['strength','forbidden'] else q)
        with self.assertRaises(ValueError):view.encode('\nField unknown: 1. Correct?')

    def test_modified_field_policy_or_context_declaration_is_rejected(self):
        spec=profile.declaration(HYBRID)
        for bad in [{**spec,'queryPolicy':'other'},{**spec,'valueQueryFields':['strength']},{**spec,'valueQueryFields':['forbidden','strength']},{**spec,'valueQueryFields':['strength','target']},{**spec,'text':'changed'},{**spec,'encoderPolicy':'changed'},{**spec,'unexpected':True}]:
            with self.assertRaises(ValueError):profile.TokenizerView(Tokenizer(),bad)

    def test_immutable_cli_study_binds_the_profile_and_preserves_original_configuration(self):
        from test_role_training import RoleProfileTests
        import contextlib,io,sys
        helper=RoleProfileTests();self.addCleanup(helper.doCleanups)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);baseline,f,parent=helper.fixture(root);before=trial.probe.read(parent)
            args=['trial','prepare','--parent',str(parent),'--parent-sha',trial.state.sha(parent),'--destination',str(root/'hybrid'),'--input-profile',HYBRID]
            with patch.object(sys,'argv',args),contextlib.redirect_stdout(io.StringIO()):trial.main()
            study=json.loads((root/'hybrid/study.json').read_text());self.assertEqual(study['inputProfile'],profile.declaration(HYBRID));trial.verify(study)
            self.assertEqual(trial.probe.read(parent),before);self.assertEqual(baseline['inputProfile'],profile.declaration())
            altered={**study,'inputProfile':profile.declaration('literal-mentions.v1')}
            self.assertNotEqual(trial.state.digest(altered),trial.state.digest(study))
            path=root/'altered.json';path.write_text(json.dumps(altered))
            args=['trial','run','--study',str(path),'--expected-sha',trial.state.sha(root/'hybrid/study.json'),'--destination',str(root/'blocked')]
            with patch.object(sys,'argv',args),patch.object(trial,'execute') as execute,contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):trial.main()
                execute.assert_not_called()

if __name__=='__main__':unittest.main()
