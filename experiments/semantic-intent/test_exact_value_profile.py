"""TDR0037 requirements; CPU doubles never establish model accuracy."""
import copy
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock,patch
import dataset
import domain
import protocol
import role_profile as profile
import role_training as role
import test_role_training as helpers
from test_training import Tokenizer

NAME='literal-exact-values.v1'
POLICY='distinct-resource-identity-exact-integers.v1'
CONTRACT=('Treat each supplied resource name as a distinct identity. Described properties '
          'do not make that name an alias of another resource. Preserve an explicitly '
          'requested integer strength exactly.\n')
OLD={
 'field-context.v1':'b1e6159d0f8a92ff40e035662bfabb0f50fdb98aa4fdac9eb600526598b3ec4b',
 'literal-index.v1':'bdba938fd01bd6cafc06aa1a0c003f37cdbe5f1675fc3608e9ff3da1e04eebf7',
 'literal-mentions.v1':'403a98d4083f165085fb98e40a60499f9b034527099550f10bf49ec3d6e88e88',
 'field-value-query.v1':'94dfd6f889beb7eeb22274a92d4b4c8811f72d7defe4319159f8b321d3821cd8',
 'field-typed-heads.v1':'689e64aab53c2432db7d50deaa0ab119f8475037346cb39cc5ffb90daaf2c9a4',
 'literal-hybrid-query.v1':'7c66975d0d0e08eeb4555c6b42e2ce56549927866a04a0acd529b16a16ac4ed9',
 'literal-cosine-training.v1':'10188ceecc6a6408b238b8bb3697ac407968514cc9235de9d8dd1cdb260df387',
 'literal-feature-head.v1':'9bffa8e77846e6254b8eaf97b1f9a9c64cb405bc21c821b90a6a118023957084',
}


class ExactValueProfileTests(unittest.TestCase):
    def test_all_eight_older_declarations_and_default_are_pinned(self):
        self.assertEqual(profile.SUPPORTED[:8],tuple(OLD))
        self.assertEqual(profile.PROFILE,'field-context.v1')
        for name,digest in OLD.items():
            raw=json.dumps(profile.declaration(name),ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),digest)

    def test_new_declaration_binds_only_the_fixed_contract(self):
        self.assertEqual(profile.SUPPORTED,(*OLD,NAME))
        old=profile.declaration('literal-mentions.v1');spec=profile.declaration(NAME)
        self.assertEqual(spec,{**old,'id':NAME,'text':CONTRACT+old['text'],
                              'textSha256':hashlib.sha256((CONTRACT+old['text']).encode()).hexdigest(),
                              'semanticContractPolicy':POLICY})
        self.assertIs(profile.validate(spec),spec)
        self.assertNotIn('architecture',spec);self.assertNotIn('trainingSchedule',spec)

    def test_prefix_preserves_complete_context_mentions_queries_and_candidates(self):
        spec=profile.declaration(NAME)
        for request in ['Use copper-charge at strength 7. Do not affect charge.',
                        'Tell me about charge and copper-charge. Do not execute anything.']:
            packet=domain.packet('CPU-only',request,copy.deepcopy(dataset.CHARACTER),['charge','copper-charge'])
            before=copy.deepcopy(packet);old_delegate=Tokenizer();new_delegate=Tokenizer()
            old_view=profile.TokenizerView(old_delegate,profile.declaration('literal-mentions.v1'))
            new_view=profile.TokenizerView(new_delegate,spec)
            old=protocol.pack(packet,old_view);new=protocol.pack(packet,new_view)
            self.assertEqual(new_delegate.segments[0],CONTRACT+old_delegate.segments[0])
            self.assertTrue(new_delegate.segments[0].endswith(packet['context']))
            self.assertEqual(new_delegate.segments[1:],old_delegate.segments[1:])
            self.assertEqual(new['ranges'],old['ranges']);self.assertEqual(new['packetDigest'],old['packetDigest'])
            self.assertEqual(len(new['positions']),len(old['positions']))
            shift=len(new['tokens'])-len(old['tokens']);self.assertGreater(shift,0)
            self.assertEqual([a-b for a,b in zip(new['positions'],old['positions'])],[shift]*len(old['positions']))
            self.assertEqual(packet,before)
            for value in ['1','10','copper-charge','some invented name']:
                query=f'\nField resource: {value}. Correct?'
                self.assertEqual(new_view.encode(query),Tokenizer().encode(query))

    def test_tampered_contract_policy_text_or_extra_parser_is_rejected(self):
        spec=profile.declaration(NAME)
        for bad in [{**spec,'text':spec['text']+' '},{**spec,'textSha256':'0'*64},
                    {**spec,'semanticContractPolicy':'different'},
                    {**spec,'semanticContractPolicy':True},{**spec,'parser':'longest-name'},
                    {k:v for k,v in spec.items() if k!='semanticContractPolicy'}]:
            with self.assertRaises(ValueError):profile.TokenizerView(Tokenizer(),bad)

    def test_original_factory_engine_and_runtime_keep_scalar_math(self):
        with tempfile.TemporaryDirectory() as temp:
            factory=Path(temp)/'factory.py'
            factory.write_text('from test_training import Tokenizer\ndef build_scorer(*args):return {"original":args},Tokenizer()\n')
            f=types.SimpleNamespace(training=types.SimpleNamespace(FACTORY=factory,verify_admission=Mock()))
            cfg={'inputProfile':profile.declaration(NAME),'variant':'CPU','base':'local-only','seed':17}
            calls=[]
            def init(instance,factor,*args,**kwargs):
                calls.append(factor);instance.model,instance.tokenizer=kwargs['factory_loader']().build_scorer('CPU')
            with patch.object(profile.core.MLXEngine,'__init__',init),patch.object(profile.field_heads,'build_model') as typed,patch.object(profile.literal_features,'build_model') as featured,patch.object(profile.optimizer_schedule,'training_view') as scheduled:
                engine=profile.ProfileEngine(f,cfg,{})
                self.assertEqual(engine.model,{'original':('CPU',)})
                self.assertIsInstance(engine.tokenizer,profile.TokenizerView)
                self.assertEqual(calls,[f]);self.assertIsNone(engine.typed_spec);self.assertIsNone(engine.geometry_spec)
                result={'actualBackbonePythonForwards':1}
                with patch.object(profile.core.MLXEngine,'update',return_value=result):self.assertIs(engine.update([0],1),result)
                typed.assert_not_called();featured.assert_not_called();scheduled.assert_not_called()
            runtime=types.SimpleNamespace(tokenizer=Tokenizer());f.load_runtime=Mock(return_value=runtime)
            self.assertIs(profile.runtime(f,cfg,{},None,{}),runtime)
            f.load_runtime.assert_called_once_with(cfg,{},None,{})
            self.assertIsInstance(runtime.tokenizer,profile.TokenizerView)

    def test_source_bound_preparation_and_cli_use_the_new_profile_explicitly(self):
        helper=helpers.RoleProfileTests();self.addCleanup(helper.doCleanups)
        with tempfile.TemporaryDirectory() as temp,contextlib.redirect_stdout(io.StringIO()):
            root=Path(temp);study,_,parent=helper.fixture(root,NAME)
            self.assertEqual(study['inputProfile'],profile.declaration(NAME));role.verify(study)
            argv=['role','prepare','--parent',str(parent),'--parent-sha',role.state.sha(parent),
                  '--destination',str(root/'cli'),'--input-profile',NAME]
            with patch.object(sys,'argv',argv):role.main()
            self.assertEqual(role.probe.read(root/'cli/study.json')['inputProfile'],study['inputProfile'])


if __name__=='__main__':unittest.main()
