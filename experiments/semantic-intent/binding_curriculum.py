"""Training-only binding compositions; never a runtime recogniser or answer repair."""
from collections import Counter
import copy
import json
import random
import dataset
import domain
import language_coverage as coverage
import protocol
import retained_coverage as retained

VERSION='public-retained-binding.v1'
GRAMMAR={
    'act-passive':[
        'The recipient {target} is to receive this effect: {spec}.',
        'An effect is required for {target}: {spec}. Execute this request.',
        'For {target}, the effect to be performed is {spec}.',
    ],
    'act-selection':[
        'I choose {spec} as the effect. Its recipient policy is {target}; execute it.',
        'I have selected the following effect: {spec}. Apply it to {target}.',
        'Here is the effect I approve: {spec}. The recipient I specify is {target}.',
    ],
    'act-parameters':[
        'Recipient {target}; {spec}. These parameters describe my current order.',
        'Carry out the requested operation on {target}. Its parameters are {spec}.',
        'Use this complete specification for {target}: {spec}. Permission to proceed is given.',
    ],
    'wait':[
        'Revoke the proposed instruction. No effect is authorised now.',
        'This is a report about earlier events; it grants no permission to act.',
        'Stand by. There is no current order to execute.',
    ],
    'clarify':[
        'I am requesting an action, but its effect and recipient are undecided. Ask for those details.',
        'Please arrange an action after asking me which effect and recipient; I have specified neither.',
        'I need an action but cannot specify the effect or who receives it. Seek both missing details.',
    ],
}
FAMILIES={'binding-'+key:('act' if key.startswith('act-') else key) for key in GRAMMAR}


def inventory():
    return {'version':VERSION,'grammar':GRAMMAR,'families':FAMILIES,
            'mixture':'Retain three of each four per-mode G rows verbatim; replace the fourth with binding compositions.',
            'case':'Original parameters and target-policy vocabulary are literal; active parameter order varies.',
            'meaning':'Explicit active effects preserve every requested parameter; WAIT denies authority and CLARIFY leaves effect/recipient unspecified.'}


def transformed(originals):
    result=retained.transformed(originals);counts=Counter()
    for index,(source,row) in enumerate(zip(originals,result)):
        mode=source['goldFields']['mode'];replace=counts[mode]%4==3;counts[mode]+=1
        if not replace:continue
        new=copy.deepcopy(row);gold=source['goldFields'];rng=random.Random(61517+index)
        if mode=='act':
            flow=domain.FLOW[gold['flow']]
            parts=[f"resource {gold['resource']}",f"flow {gold['flow']} from {flow['source']} to {flow['destination']}",
                   f"shape {gold['shape']}",f"strength {gold['strength']}",f"reach {gold['reach']}",f"duration {gold['duration']}"]
            rng.shuffle(parts);spec=', '.join(parts);kind=rng.choice(['act-passive','act-selection','act-parameters'])
            text=rng.choice(GRAMMAR[kind]).format(spec=spec,target=dataset.TARGET_WORDS[gold['target']])
            text+=(' No resource is excluded.' if gold['forbidden']=='none' else f" Do not affect {gold['forbidden']}.")
            text+=dataset.CONDITION_WORDS[gold['condition']]
        else:kind=mode;text=rng.choice(GRAMMAR[kind])
        packet=new['packet'];body=coverage.body(packet['context']);body['originalRequest']=text
        packet['context']=packet['context'][:packet['context'].index('{')]+json.dumps(body,ensure_ascii=False,separators=(',',':'))
        packet['requestId']=protocol.digest({'context':packet['context'],'groups':packet['groups']})
        new['constructionFamily']='binding-'+kind;protocol.validate(packet);result[index]=new
    return result
