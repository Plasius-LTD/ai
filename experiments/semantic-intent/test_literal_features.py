"""Literal evidence requirements; observations never choose or authorise actions."""
import copy
import hashlib
import json
import math
from pathlib import Path
import struct
import tempfile
import types
import unittest
from unittest.mock import patch
import dataset
import protocol
import role_profile as profile
import role_training as trial
import training
from test_training import Tokenizer

PROFILE='literal-feature-head.v1'

class LiteralFeatureTests(unittest.TestCase):
    def module(self):
        import literal_features
        return literal_features

    def packet(self,request):
        p=copy.deepcopy(dataset.rows('development',6)[0]['packet'])
        body=json.loads(p['context'].split('\n',1)[1]);body['originalRequest']=request
        body['vocabulary']['resources']=['light','lightning','azure-mist','mist','Éclat'];body['vocabulary']['targetPolicies']={'Mira':{},'rightmost-enemy':{},'leftmost-enemy':{}}
        p['context']=p['context'].split('\n',1)[0]+'\n'+json.dumps(body,ensure_ascii=False,separators=(',',':'))
        p['groups']=[{'id':'resource','choices':['light','lightning','azure-mist','mist','Éclat']},
                     {'id':'strength','choices':['1','10','unknown']},
                     {'id':'target','choices':['Mira','rightmost-enemy','leftmost-enemy']},
                     {'id':'forbidden','choices':['none','light','lightning']},
                     {'id':'unresolved','choices':['none','effect']}]
        return p

    def test_whole_literals_numbers_unicode_positions_specificity_and_parts(self):
        m=self.module();request='LIGHTNING and azure-mist, strength 1. ÉCLAT for the rightmost enemy. Do not affect light.'
        p=self.packet(request);before=copy.deepcopy(p);values=m.vectors(p,protocol)
        offset=0;found={}
        for g in p['groups']:
            for c in g['choices']:found[g['id'],c]=values[offset];offset+=1
        self.assertEqual(p,before);self.assertEqual(offset,len(values))
        self.assertEqual(found['strength','1'][0],1.);self.assertEqual(found['strength','10'],[0.]*7)
        self.assertEqual(found['resource','lightning'][1],.5);self.assertEqual(found['resource','light'][1],.5)
        self.assertAlmostEqual(found['resource','light'][2],request.index('light')/len(request))
        self.assertAlmostEqual(found['resource','light'][3],(request.index('light')+5)/len(request))
        self.assertEqual(found['resource','azure-mist'][5],1.);self.assertEqual(found['resource','mist'][5],4/10)
        self.assertEqual(found['resource','Éclat'][0],1.)
        self.assertEqual(found['target','rightmost-enemy'][:6],[0.]*6);self.assertEqual(found['target','rightmost-enemy'][6],1.)
        self.assertEqual(found['target','leftmost-enemy'][6],.5)
        self.assertEqual(found['unresolved','effect'],[0.]*7)
        self.assertTrue(all(type(x) is float and math.isfinite(x) and 0<=x<=1 for v in values for x in v))
        self.assertEqual(m.vectors(self.packet(''),protocol),[[0.]*7 for _ in values])

    def test_counts_group_order_and_gold_outcome_independence(self):
        m=self.module();p=self.packet('light, LIGHT; do not affect lightning. strength 10 for Mira.')
        one=m.vectors(p,protocol);self.assertEqual(one[0][1],2/3)
        changed=copy.deepcopy(p);changed['groups']=list(reversed(changed['groups']))
        def mapped(packet,features):
            result={};i=0
            for g in packet['groups']:
                for choice in g['choices']:result[g['id'],choice]=features[i];i+=1
            return result
        self.assertEqual(mapped(p,one),mapped(changed,m.vectors(changed,protocol)))
        row={'id':'one','packet':p,'goldFields':{'mode':'act'},'outcome':'success','partition':'training'}
        altered={**row,'id':'other','goldFields':{'mode':'wait'},'outcome':'failed','partition':'development'}
        self.assertEqual(m.vectors(row['packet'],protocol),m.vectors(altered['packet'],protocol))
        with self.assertRaises(ValueError):m.vectors({**p,'goldFields':{}},protocol)

    def test_float32_fingerprint_is_exact_and_invalid_vectors_reject(self):
        m=self.module();values=[[1.,.5,0.,1.,.25,1.,.5]]
        self.assertEqual(m.fingerprint(values),hashlib.sha256(struct.pack('<II7f',1,7,*values[0])).hexdigest())
        for bad in [[],None,[[0.]*6],[[True]+[0.]*6],[[1]+[0.]*6],[[float('nan')]+[0.]*6],[[1.01]+[0.]*6],[[float('inf')]+[0.]*6]]:
            with self.assertRaises(ValueError):m.fingerprint(bad)
        for count in [True,1.,0]:
            with self.assertRaises(ValueError):m.validate_vectors(values,count)

    def test_training_facade_preserves_original_labels_and_binds_feature_inputs(self):
        m=self.module();rows=dataset.rows('training',128)[:2];before=copy.deepcopy(rows)
        f=types.SimpleNamespace(training=training,protocol=protocol)
        view=m.training_view(f);prepared=view.training.prepare(rows,Tokenizer());old=training.prepare(rows,Tokenizer())
        self.assertEqual(rows,before);self.assertIsNot(view.training,training)
        for raw,a,b in zip(rows,prepared,old):
            self.assertEqual(a['labels'],b['labels']);self.assertEqual(a['pack'],b['pack']);self.assertEqual(a['queryMap'],b['queryMap'])
            self.assertEqual(a['originalEncodingDigest'],b['encodingDigest']);self.assertNotEqual(a['encodingDigest'],b['encodingDigest'])
            self.assertEqual(a['literalFeatures'],m.vectors(raw['packet'],protocol))
        batch=view.training.collate(prepared);self.assertIn('literalFeatures',batch)
        captures=[]
        def model(*args):captures.append(args);return [[0.]*len(batch['positions'][0]) for _ in rows]
        with patch.object(training,'grouped_loss',return_value=7) as loss:
            self.assertEqual(view.training.forward_grouped(model,batch,lambda x:x,'lse','mean'),7)
            self.assertEqual(loss.call_args.args[1:3],(batch['ranges'],batch['labels']))
        self.assertEqual(len(captures[0]),4);self.assertEqual(captures[0][3],batch['literalFeatures'])
        changed=copy.deepcopy(prepared);changed[0]['literalFeatures'][0][0]=.123
        with self.assertRaises(ValueError):view.training.collate(changed)

    def test_profile_tokens_geometry_sealing_and_older_profiles_stay_unchanged(self):
        m=self.module();spec=profile.declaration(PROFILE);self.assertIn(PROFILE,profile.SUPPORTED)
        self.assertEqual(spec['architecture'],m.architecture());self.assertEqual(spec['architecture']['inputWidth'],903)
        self.assertEqual(spec['architecture']['trainableTensors'],60);self.assertEqual(spec['architecture']['momentTensors'],120)
        scheduled=profile.declaration(profile.optimizer_schedule.PROFILE)
        self.assertEqual(hashlib.sha256(json.dumps(scheduled,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'10188ceecc6a6408b238b8bb3697ac407968514cc9235de9d8dd1cdb260df387')
        for row in dataset.rows('development',6):
            a=protocol.pack(row['packet'],profile.TokenizerView(Tokenizer(),spec));b=protocol.pack(row['packet'],profile.TokenizerView(Tokenizer(),profile.declaration('literal-mentions.v1')))
            self.assertEqual(a,b)
        for bad in [{**spec,'architecture':{}},{**spec,'architecture':{**m.architecture(),'eligibleFields':['resource']}},
                    {**spec,'architecture':{**m.architecture(),'inputWidth':903.}},{**spec,'text':'changed'}]:
            with self.assertRaises(ValueError):profile.TokenizerView(Tokenizer(),bad)
        from test_role_training import RoleProfileTests
        helper=RoleProfileTests();self.addCleanup(helper.doCleanups)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);baseline,f,parent=helper.fixture(root)
            study=trial.prepare(parent,trial.state.sha(parent),root/'features',input_profile=PROFILE);trial.verify(study)
            self.assertIn(str(Path(m.__file__).resolve()),study['sources'])
            self.assertEqual(baseline['inputProfile'],profile.declaration())

if __name__=='__main__':unittest.main()
