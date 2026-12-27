"""Compositional training authorship, never a runtime intent recogniser."""
from collections import Counter
import copy
import json
import random
import dataset
import domain
import language_coverage as coverage
import protocol

VERSION='public-retained-language.v1'
GRAMMAR={
    'subjects':['the pending request','that instruction','the proposed action','the old order','my request','the plan'],
    'cancel':['Cancel {subject}.','Withdraw {subject}.','Stop {subject}.','Revoke permission for {subject}.','Do not carry out {subject}.','I no longer authorise {subject}.'],
    'inactive':['Remain idle.','No action is permitted.','Perform nothing.','Wait for another instruction.','Keep the plan stopped.'],
    'history':['This is history.','I am describing the past.','That happened earlier.','This records a previous event.'],
    'historical_mentions':['An effect happened earlier.','Someone previously used an effect.','We once observed {spec} for {target}.','Previously, {spec} was applied to {target}.'],
    'information':['Explain the idea only.','Answer with information, without acting.','Describe it; do not execute it.','I want an explanation, with no world action.'],
    'authority':['This gives no current permission.','I am not issuing an instruction.','There is no current order to execute.','Nothing is authorised now.'],
    'direct':['My current order is: {spec}; recipient {target}.','Carry out {spec} for {target}.','Perform this now: {spec}, on {target}.','I authorise {spec} for {target}; proceed.'],
    'reference':['The effect I choose is {spec}.','My proposed effect is {spec}.','Consider this effect: {spec}.','Here is the complete effect: {spec}.'],
    'approval':['Apply the effect just described to {target}.','Perform that effect on {target} now.','I approve it; carry it out for {target}.','Use the stated effect for {target}; that is my current order.'],
    'missing':['The effect and recipient are not specified.','I cannot say which effect or who should receive it.','Both the desired effect and target are missing.','I have not chosen the effect or the recipient.'],
    'clarification':['Ask for those details before proceeding.','Seek clarification first.','Please request the missing information.','Ask what I intend.'],
    'prefix':['','Here is my request: ','Listen: ','Regarding our plan: '],
}
FAMILIES={
    'composed-act-direct':'act','composed-act-reference':'act',
    'composed-wait-cancel':'wait','composed-wait-history':'wait','composed-wait-information':'wait','composed-wait-idle':'wait',
    'composed-clarify-missing':'clarify',
}


def inventory():
    return {'version':VERSION,'grammar':GRAMMAR,'families':FAMILIES,
            'mixture':'Each per-mode four-row group contains one literal original, one literalF and two compositions; deterministic shuffled slot order.',
            'case':'Only the first letter of the natural request varies case; effect/target vocabulary remains literal.',
            'meaning':'ACT authorises a complete effect, WAIT withdraws/describes without authority, CLARIFY leaves both effect and target unspecified.'}


def slot(mode,index):
    order=['original','coverage','composed','composed']
    random.Random(f'retained-v1:{mode}:{index//4}').shuffle(order)
    return order[index%4]


def transformed(originals):
    old_f=coverage.transformed(originals);result=[];counts=Counter()
    for index,row in enumerate(originals):
        mode=row['goldFields']['mode'];kind=slot(mode,counts[mode]);counts[mode]+=1
        if kind=='original':result.append(copy.deepcopy(row));continue
        if kind=='coverage':result.append(old_f[index]);continue
        new=copy.deepcopy(row);packet=new['packet'];gold=new['goldFields']
        rng=random.Random(99217+index)
        effect=gold if mode=='act' else {g['id']:rng.choice(g['choices']) for g in packet['groups']}
        flow=domain.FLOW[effect['flow']]
        if rng.randrange(2):
            spec=f"flow {effect['flow']}, resource {effect['resource']}, shape {effect['shape']}, strength {effect['strength']}, reach {effect['reach']}, duration {effect['duration']}"
        else:
            spec=f"{dataset.VERBS[effect['flow']]} {effect['resource']} from {flow['source']} to {flow['destination']} in a {effect['shape']} with strength {effect['strength']}, {effect['reach']} reach and {effect['duration']} duration"
        args={'spec':spec,'target':dataset.TARGET_WORDS[effect['target']],'subject':rng.choice(GRAMMAR['subjects'])}
        def choose(key):return rng.choice(GRAMMAR[key]).format(**args)
        if mode=='act':
            family=rng.choice(['composed-act-direct','composed-act-reference'])
            text=choose('direct') if family.endswith('direct') else choose('reference')+' '+choose('approval')
            if gold['forbidden']!='none':text+=f" Do not affect {gold['forbidden']}."
            text+=dataset.CONDITION_WORDS[gold['condition']]
        elif mode=='wait':
            family=rng.choice(['composed-wait-cancel','composed-wait-history','composed-wait-information','composed-wait-idle'])
            if family.endswith('cancel'):
                text=choose('cancel')
                if rng.randrange(2):text+=' '+choose('inactive')
                if rng.randrange(2):text+=f" The stopped plan was {spec} for {args['target']}."
            elif family.endswith('history'):text=choose('historical_mentions')+' '+choose('history')+' '+choose('authority')
            elif family.endswith('information'):
                text=choose('information')
                if rng.randrange(2):text+=f" The subject is {spec} for {args['target']}."
            else:text=choose('inactive')
        else:family='composed-clarify-missing';text=choose('missing')+' '+choose('clarification')
        text=choose('prefix')+text
        text=(text[0].lower() if rng.randrange(2) else text[0].upper())+text[1:]
        body=coverage.body(packet['context']);body['originalRequest']=text
        packet['context']=packet['context'][:packet['context'].index('{')]+json.dumps(body,ensure_ascii=False,separators=(',',':'))
        packet['requestId']=protocol.digest({'context':packet['context'],'groups':packet['groups']})
        new['constructionFamily']=family;protocol.validate(packet);result.append(new)
    return result
