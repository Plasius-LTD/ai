"""Public training-only contrasts; no evaluation input or runtime recogniser."""
from collections import Counter
import copy
import hashlib
import json
import random
import additive_binding
import binding_curriculum as binding
import dataset
import domain
import protocol

VERSION='public-ontology-contrast.v1'
CONTROL='ontology-contrast-control'
GRID='ontology-contrast-grid'
VARIANTS=(CONTROL,GRID)
SEED=17
ADDITION_COUNTS={'act':920,'wait':368,'clarify':184}
MODE_COUNTS={'act':10295,'wait':4118,'clarify':2059}
RETAINED_SHA256='38fd9ae5835cf781fb0095f3449adb8eb73923bed1d206a0a0072d83155e90c7'
DEVELOPMENT_SHA256='b4f696d94e8f3e69344bbdfdd13e40da07f653334e8582ce896ffd7299a8352a'
FAMILIES={'ontology-act':'act','ontology-wait':'wait','ontology-clarify':'clarify'}
COMPARISON=('Controlled ontology role/strength coverage versus equal-sized independent '
            'ontology sampling; marginals may differ. Pairing alone is not causally isolated.')


def validate_variant(variant):
    if not isinstance(variant,str) or variant not in VARIANTS:
        raise ValueError('Exact ontology contrast variant required')
    return variant


def canonical_rows(rows):
    return ''.join(protocol.canonical(row)+'\n' for row in rows).encode()


def _frame(rng,required=()):
    dynamic=list(required)
    dynamic+=rng.sample([x for x in dataset.CUSTOM_RESOURCES if x not in dynamic],2-len(dynamic))
    resources=domain.RESOURCES+dynamic;rng.shuffle(resources)
    packet=domain.packet('pending','pending',copy.deepcopy(dataset.CHARACTER),resources,dataset.resource_definitions(dynamic))
    rng.shuffle(packet['groups'])
    for group in packet['groups']:rng.shuffle(group['choices'])
    gold={g['id']:rng.choice(g['choices']) for g in packet['groups']}
    gold.update(mode='act',unresolved='none')
    kind=rng.choice(['act-passive','act-selection','act-parameters'])
    template=rng.choice(binding.GRAMMAR[kind])
    order=['resource','flow','shape','strength','reach','duration'];rng.shuffle(order)
    return packet,gold,template,order


def _record(packet,gold,text,identity):
    packet=copy.deepcopy(packet)
    prefix=packet['context'][:packet['context'].index('{')]
    body=json.loads(packet['context'][len(prefix):]);body['originalRequest']=text
    packet['context']=prefix+json.dumps(body,ensure_ascii=False,separators=(',',':'))
    packet['requestId']=protocol.digest({'context':packet['context'],'groups':packet['groups']})
    protocol.validate(packet)
    return {'id':identity,'partition':'training','constructionFamily':'ontology-'+gold['mode'],
            'packet':packet,'goldFields':copy.deepcopy(gold),'goldIntent':domain.assemble(gold)}


def _act(packet,gold,template,order,identity):
    flow=domain.FLOW[gold['flow']]
    parts={k:f'{k} {gold[k]}' for k in order}
    parts['flow']=f"flow {gold['flow']} from {flow['source']} to {flow['destination']}"
    text=template.format(spec=', '.join(parts[k] for k in order),target=dataset.TARGET_WORDS[gold['target']])
    text+=f" Do not affect {gold['forbidden']}."+dataset.CONDITION_WORDS[gold['condition']]
    row=_record(packet,gold,text,identity);row['authoringTemplate']=template
    return row


def additions(variant):
    validate_variant(variant);rows=[];rng=random.Random(SEED)
    if variant==GRID:
        for index,anchor in enumerate(domain.RESOURCES+dataset.CUSTOM_RESOURCES):
            dynamic=() if anchor in domain.RESOURCES else (anchor,)
            packet,gold,template,order=_frame(rng,dynamic)
            foil=(domain.RESOURCES[(index+1)%len(domain.RESOURCES)] if anchor in domain.RESOURCES
                  else domain.RESOURCES[dataset.CUSTOM_RESOURCES.index(anchor)%len(domain.RESOURCES)])
            for strength in domain.STRENGTHS:
                for resource,forbidden in [(anchor,foil),(foil,anchor)]:
                    label={**gold,'resource':resource,'forbidden':forbidden,'strength':strength}
                    rows.append(_act(packet,label,template,order,f'ontology-addition:{variant}:act:{len(rows)}'))
    else:
        for index in range(920):
            packet,gold,template,order=_frame(rng)
            resources=next(g['choices'] for g in packet['groups'] if g['id']=='resource')
            gold['forbidden']=rng.choice([x for x in resources if x!=gold['resource']])
            rows.append(_act(packet,gold,template,order,f'ontology-addition:{variant}:act:{index}'))
    # Shared independent non-action authorship; defaults remain supervised labels.
    rng=random.Random(SEED+1009)
    for mode,count in [('wait',368),('clarify',184)]:
        for index in range(count):
            packet,_,_,_=_frame(rng)
            gold={**dataset.DEFAULTS,'mode':mode,'unresolved':'unknown' if mode=='clarify' else 'none'}
            text=rng.choice(binding.GRAMMAR[mode])
            row=_record(packet,gold,text,f'ontology-addition:shared:{mode}:{index}');row['authoringTemplate']=text
            rows.append(row)
    dataset.validate_rows(rows)
    return rows


def transformed(originals,variant):
    return additive_binding.transformed(originals)+additions(variant)


def validate_additions(rows,variant):
    if rows!=additions(variant):raise ValueError('Authored ontology population/meaning changed')
    return dataset.validate_rows(rows)


def population(rows):
    act=[row for row in rows if row['goldFields']['mode']=='act']
    fields=sorted(dataset.DEFAULTS)
    joint=Counter(tuple(row['goldFields'][key] for key in fields) for row in act)
    return {'rows':len(rows),'modeCounts':dict(Counter(row['goldFields']['mode'] for row in rows)),
            'families':dict(sorted(Counter(row['constructionFamily'] for row in rows).items())),
            'actTemplateCounts':dict(sorted(Counter(row['authoringTemplate'] for row in act).items())),
            'actMarginals':{key:dict(sorted(Counter(row['goldFields'][key] for row in act).items())) for key in fields},
            'actJoint':[{'values':dict(zip(fields,values)),'count':count} for values,count in sorted(joint.items())]}


def inventory(variant):
    validate_variant(variant);base=additive_binding.inventory()
    return {**base,'version':VERSION,'variant':variant,'seed':SEED,
            'grammar':{**base['grammar'],'ontology':binding.GRAMMAR},'families':{**base['families'],**FAMILIES},
            'mixture':'Retain the complete additive prefix verbatim; append 920ACT/368WAIT/184CLARIFY authored rows.',
            'additionModeCounts':ADDITION_COUNTS.copy(),'additionPopulation':population(additions(variant)),
            'comparison':COMPARISON,'meaning':'Original registered identities, definitions, knowledge and supervised semantics remain stable.',
            'privateDataRead':False,'modelCalls':0}


def retention(originals,source_files):
    if len(originals)!=12000:raise ValueError('Original12000 training population required')
    prefix=additive_binding.transformed(originals);digest=hashlib.sha256(canonical_rows(prefix)).hexdigest()
    if len(prefix)!=15000 or digest!=RETAINED_SHA256 or source_files['development.jsonl']!=DEVELOPMENT_SHA256:
        raise ValueError('Original12000=>15000 retained bytes differ from admitted reference')
    return {'sourceTrainingRows':12000,'retainedRows':15000,'additionRows':1472,
            'originalTrainingSha256':source_files['training.jsonl'],'retainedTrainingSha256':digest,
            'developmentSha256':source_files['development.jsonl']}


def validate_manifest(manifest):
    """Strict declaration predicate; full byte/source verification remains separate."""
    if not isinstance(manifest,dict):raise ValueError('Exact ontology manifest required')
    validate_variant(manifest.get('variant'))
    partitions=manifest.get('partitions');train=partitions.get('training') if isinstance(partitions,dict) else None
    count=train.get('rows') if isinstance(train,dict) else None
    development=partitions.get('development') if isinstance(partitions,dict) else None
    dev_count=development.get('rows') if isinstance(development,dict) else None
    modes=manifest.get('modeCounts')
    if (manifest.get('version')!=VERSION or type(count) is not int or count!=16472
            or type(dev_count) is not int or dev_count!=3000
            or not isinstance(modes,dict) or set(modes)!=set(MODE_COUNTS)
            or any(type(modes[k]) is not int or modes[k]!=v for k,v in MODE_COUNTS.items())):
        raise ValueError('Exact16472-row ontology declaration required')


def validate_retention(value,expected):
    if (not isinstance(value,dict) or value!=expected
            or any(type(value.get(k)) is not int for k in ['sourceTrainingRows','retainedRows','additionRows'])):
        raise ValueError('Exact original-source and retained-byte evidence required')
