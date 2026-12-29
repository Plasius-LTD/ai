"""Host field routing requirements; CPU doubles are not model qualification."""
import copy
import unittest
import types
import field_heads as typed


class FieldRoutingTests(unittest.TestCase):
    FIELDS=['mode','resource','forbidden']

    def test_real_original_adamw_mapping_has_two_moments_per_parameter(self):
        import training
        import domain
        spec=typed.declaration([g['id'] for g in domain.groups()])
        params={f'p{i}':float(i+1) for i in range(100)}
        updated,moments,_=training.adamw_step(params,{k:.01 for k in params},{},1,dict(training.OPTIMIZER))
        self.assertEqual(set(moments),set(updated));self.assertEqual(len(moments),100)
        self.assertEqual(sum(len(pair) for pair in moments.values()),200)
        typed.validate_counts(updated,moments,spec)

    def test_moment_map_rejects_flat_missing_replaced_or_incomplete_state(self):
        import domain
        spec=typed.declaration([g['id'] for g in domain.groups()])
        params={f'p{i}':i for i in range(100)};moments={k:(0.,0.) for k in params}
        bad=[None,{}, {f'm{i}':0. for i in range(200)},
             {**{k:v for k,v in moments.items() if k!='p99'},'unknown':(0.,0.)},
             {**moments,'p99':(0.,)},{**moments,'p99':(0.,0.,0.)},
             {**moments,'p99':None}]
        for value in bad:
            with self.subTest(value=type(value)),self.assertRaises(ValueError):typed.validate_counts(params,value,spec)
        typed.validate_counts(params,None,spec,parameters_only=True)
        with self.assertRaises(ValueError):typed.validate_counts(params,moments,spec,parameters_only=True)
        with self.assertRaises(ValueError):typed.validate_counts(params,None,spec,parameters_only=1)
        altered=copy.deepcopy(spec);altered['architecture']['momentTensors']=199
        with self.assertRaises(ValueError):typed.validate_counts(params,moments,altered)

    def test_routes_field_identity_under_group_and_choice_permutations(self):
        groups=[('forbidden',3),('mode',2),('resource',4)]
        ranges=[[0,3],[3,5],[5,9]]
        self.assertEqual(typed.route_ids(groups,ranges,9,self.FIELDS),[2,2,2,0,0,1,1,1,1])
        self.assertEqual(typed.route_ids([('resource',2),('forbidden',4),('mode',2)],[[0,2],[2,6],[6,8]],8,self.FIELDS),[1,1,2,2,2,2,0,0])
        # No candidate text, expected label, request, score or outcome is supplied.
        self.assertEqual(groups,[('forbidden',3),('mode',2),('resource',4)])

    def test_rejects_unknown_duplicate_missing_and_malformed_routing(self):
        good=[('mode',2),('resource',2),('forbidden',2)]
        ranges=[[0,2],[2,4],[4,6]]
        bad_groups=[[],[('mode',2)],good+[('extra',2)],
                    [('mode',2),('mode',2),('forbidden',2)],
                    [('mode',2),('unknown',2),('forbidden',2)],
                    [('mode',True),('resource',2),('forbidden',2)],
                    [('mode',1),('resource',2),('forbidden',2)],
                    [('mode',2.0),('resource',2),('forbidden',2)]]
        for groups in bad_groups:
            with self.subTest(groups=groups),self.assertRaises(ValueError):typed.route_ids(groups,ranges,6,self.FIELDS)
        for bad in [[],[[0,2],[3,5],[5,7]],[[0,2],[2,4],[4,5]],[[0,2],[2,4],[4,7]],[[False,2],[2,4],[4,6]]]:
            with self.subTest(ranges=bad),self.assertRaises(ValueError):typed.route_ids(good,bad,6,self.FIELDS)
        for fields in [[],['mode','mode'],['mode',None],None]:
            with self.subTest(fields=fields),self.assertRaises(ValueError):typed.route_ids(good,ranges,6,fields)
        for total in [True,0,5,257]:
            with self.assertRaises(ValueError):typed.route_ids(good,ranges,total,self.FIELDS)

    def test_batch_metadata_is_independent_of_valid_gold_choice(self):
        fields=['mode','resource']
        rows=[{'queryMap':[('resource',['one','two','three']),('mode',['wait','act'])],
               'pack':{'ranges':[[0,3],[3,5]],'positions':[1,2,3,4,5]},'labels':[1,3]},
              {'queryMap':[('mode',['act','wait']),('resource',['a','b'])],
               'pack':{'ranges':[[0,2],[2,4]],'positions':[1,2,3,4]},'labels':[0,3]}]
        def collate(values):
            return {'valid':[[True]*5,[True]*4+[False]],'positions':[[1,2,3,4,5],[1,2,3,4,0]],'labels':[r['labels'] for r in values]}
        before=copy.deepcopy(rows)
        a=typed.collate_with_fields(rows,collate,fields)
        changed=copy.deepcopy(rows);changed[0]['labels']=[2,4];changed[1]['labels']=[1,2]
        b=typed.collate_with_fields(changed,collate,fields)
        self.assertEqual(a['fieldIds'],[[1,1,1,0,0],[0,0,1,1,0]])
        self.assertEqual(a['fieldIds'],b['fieldIds']);self.assertEqual(rows,before)
        with self.assertRaises(ValueError):typed.collate_with_fields(rows,lambda r:{'valid':[[False]*5,[True]*5],'positions':[[1]*5,[1]*5]},fields)

    def test_profile_geometry_is_declared_separately_from_original_tokens(self):
        fields=['mode','flow','resource','shape','strength','reach','duration','target','forbidden','condition','unresolved']
        spec=typed.declaration(fields)
        self.assertEqual(spec['id'],'field-typed-heads.v1');self.assertEqual(spec['text'],'')
        self.assertEqual(spec['queryPolicy'],'original-field-question.v1')
        self.assertEqual(spec['architecture']['fields'],fields)
        self.assertEqual(spec['architecture']['trainableTensors'],100)
        self.assertEqual(spec['architecture']['momentTensors'],200)
        self.assertEqual(spec['architecture']['routing'],'group-id-metadata.v1')
        typed.validate_counts({str(i):i for i in range(100)},{str(i):(0.,0.) for i in range(100)},spec)
        for params,moments in [(99,100),(100,99),(101,100)]:
            with self.assertRaises(ValueError):typed.validate_counts({str(i):i for i in range(params)},{str(i):(0.,0.) for i in range(moments)},spec)

    def test_training_adapter_preserves_loss_and_original_module(self):
        calls=[]
        original=types.SimpleNamespace(collate=lambda rows:{'positions':[[1,2,3,4]],'valid':[[True]*4],
                                    'tokens':[[1,2,3,4]],'ranges':[[[0,2],[2,4]]],'labels':[[1,2]]},
                                       grouped_loss=lambda *args:calls.append(args) or 7)
        f=types.SimpleNamespace(training=original,unchanged='control')
        view=typed.training_view(f,['mode','resource'])
        rows=[{'queryMap':[('resource',['a','b']),('mode',['act','wait'])],
               'pack':{'positions':[1,2,3,4],'ranges':[[0,2],[2,4]]}}]
        batch=view.training.collate(rows)
        def model(*args):
            self.assertEqual(len(args),4);self.assertEqual(args[3],[[1,1,0,0]])
            return [[.1,.2,.3,.4]]
        self.assertEqual(view.training.forward_grouped(model,batch,lambda x:x,'lse','mean'),7)
        self.assertEqual(calls[0][1:],(batch['ranges'],batch['labels'],'lse','mean'))
        self.assertIs(f.training,original);self.assertNotIn('fieldIds',original.collate(rows))
        self.assertEqual(view.unchanged,'control')

    def test_original_evaluator_code_is_reused_with_local_routing_and_clock(self):
        import evaluate_checkpoint as evaluation
        import protocol
        import domain
        from test_training import Tokenizer
        original=evaluation.evaluate_rows.__globals__['protocol']
        for groups in [[{'id':'mode','choices':['wait','act']},{'id':'unresolved','choices':['none','unknown']}],
                       [{'id':'unresolved','choices':['none','unknown']},{'id':'mode','choices':['wait','act']}]]:
            packet={'version':protocol.VERSION,'requestId':'CPU','context':'Wait.',
                    'groups':groups,'maxTokens':4096,'budgetMs':250}
            gold={'mode':'wait','unresolved':'none'}
            row={'id':'CPU','constructionFamily':'CPU-only','packet':packet,'goldFields':gold,'goldIntent':domain.assemble(gold)}
            records=[];expected=[0,0,1,1] if groups[0]['id']=='mode' else [1,1,0,0]
            def forward(packed):
                self.assertEqual(packed['fieldIds'],expected)
                return {'scores':[2,0,2,0],'actualBackbonePythonForwards':1}
            summary=typed.routed_evaluation(evaluation.evaluate_rows,[row],Tokenizer(),forward,records.append,
                                             ['mode','unresolved'],clock=lambda:0)
            self.assertEqual(summary['exactIR'],1);self.assertEqual(summary['actualBackbonePythonForwards'],1)
            self.assertEqual(records[0]['packet'],packet);self.assertIs(evaluation.evaluate_rows.__globals__['protocol'],original)

    def test_new_profile_keeps_original_encoding_and_rejects_geometry_drift(self):
        import role_profile as profile
        import dataset
        import protocol
        from test_training import Tokenizer
        spec=profile.declaration(typed.PROFILE)
        view=profile.TokenizerView(Tokenizer(),spec)
        for row in dataset.rows('development',128)[:12]:
            self.assertEqual(protocol.pack(row['packet'],view),protocol.pack(row['packet'],Tokenizer()))
        bad=copy.deepcopy(spec);bad['architecture']['trainableTensors']=99
        with self.assertRaises(ValueError):profile.validate(bad)

if __name__=='__main__':unittest.main()
