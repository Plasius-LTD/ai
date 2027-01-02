"""Matched, training-only authorship for direction; never an inference rule."""
from collections import Counter
import copy
import json
import additive_binding
import dataset
import language_coverage as coverage
import protocol

VERSION='public-flow-language-contrast.v1'
VARIANT='flow-language-contrast'

# Every construction denotes exactly one of the four declared directed effects.
# The recipient selector still binds the target in both transfer directions.
GRAMMAR={
    'create':(
        'Bring {resource} into being at {target}.',
        'Make {resource} appear from nothing at {target}.',
        'Let {resource} that did not exist begin to exist at {target}.',
    ),
    'remove':(
        'Make it so {resource} at {target} no longer exists.',
        'Take {resource} at {target} out of existence.',
        'Cause the {resource} at {target} to cease to exist.',
    ),
    'inbound':(
        'Take {resource} from {target} into yourself.',
        'Have {resource} pass out of {target} and into you.',
        'Move {resource} away from {target} to yourself.',
    ),
    'outbound':(
        'Pass {resource} from yourself into {target}.',
        'Let {resource} travel from you to {target}.',
        'Give {target} some of your own {resource}.',
    ),
}
FAMILIES={f'flow-language-{index}':'act' for index in range(3)}


def inventory():
    base=additive_binding.inventory()
    return {**base,'version':VERSION,'grammar':{**base['grammar'],'flowLanguage':GRAMMAR},
            'families':{**base['families'],**FAMILIES},
            'mixture':'Matched additive rows; alternate active rows independently within each flow; rotate three authored surfaces; retain all inactive rows.',
            'meaning':'Request surfaces emphasize direction; canonical flow labels, all other supervised fields, menu and knowledge remain unchanged.',
            'modelCalls':0,'privateDataRead':False}


def text(gold,index):
    if gold['mode']!='act' or type(index) is not int or not 0<=index<3:
        raise ValueError('Explicit active direction construction required')
    target=dataset.TARGET_WORDS[gold['target']]
    result=GRAMMAR[gold['flow']][index].format(resource=gold['resource'],target=target)
    result+=f" Use a {gold['shape']} shape, strength {gold['strength']}, {gold['reach']} reach and {gold['duration']} duration."
    if gold['forbidden']!='none':result+=f" Do not affect {gold['forbidden']}."
    return result+dataset.CONDITION_WORDS[gold['condition']]


def transformed(originals):
    control=additive_binding.transformed(originals)
    result=[]; counts=Counter()
    for source in control:
        gold=source['goldFields']
        if gold['mode']!='act':
            result.append(source);continue
        flow=gold['flow']; slot=counts[flow];counts[flow]+=1
        if slot%2:
            result.append(source);continue
        index=(slot//2)%3
        row=copy.deepcopy(source);packet=row['packet']
        body=coverage.body(packet['context']);body['originalRequest']=text(gold,index)
        prefix=packet['context'][:packet['context'].index('{')]
        packet['context']=prefix+json.dumps(body,ensure_ascii=False,separators=(',',':'))
        packet['requestId']=protocol.digest({'context':packet['context'],'groups':packet['groups']})
        row['constructionFamily']=f'flow-language-{index}'
        protocol.validate(packet);result.append(row)
    return result
