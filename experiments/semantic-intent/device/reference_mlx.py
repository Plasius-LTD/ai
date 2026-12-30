"""Separately admitted offline retained-model reference; no eager MLX imports."""
import hashlib,importlib.metadata,json,subprocess,time
from pathlib import Path
import export_quantized as q
import factor_study as factor
import role_profile as roles
import literal_index,protocol

FACTORY_SHA='eb83e618f6474768c28c3dd9e8f474051e717548038a8bd76cb55be68bdaae82'
VERSIONS={'mlx':'0.33.0','mlx-lm':'0.32.2','tokenizers':'0.23.3'}
ROOT=Path(__file__).resolve().parents[3]
FLAGS={f'harmony.actor.{name}.enabled':False for name in ['runtime','services','knowledge','world-continuity']}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def head():return subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
def versions():return {k:importlib.metadata.version(k)for k in VERSIONS}
def sources():return {str(p.relative_to(ROOT)):sha(p)for p in sorted((ROOT/'experiments/semantic-intent').rglob('*.py'))}

def verify(base,checkpoint,factory,data,admission):
 a=admission
 for module,path in [(protocol,'protocol.py'),(factor,'factor_study.py'),(roles,'role_profile.py'),(literal_index,'literal_index.py'),(factor.training,'training.py'),(factor.evaluation,'evaluate_checkpoint.py')]:
  if Path(module.__file__).resolve()!=ROOT/'experiments/semantic-intent'/path:
   raise ValueError('Foreign reference dependency')
 if not isinstance(a,dict)or a.get('actorFlags')!=FLAGS or any(type(v)is not bool for v in a.get('actorFlags',{}).values()):
  raise ValueError('Actor flags must be off')
 if not isinstance(a,dict)or a.get('sourceHead')!=head()or a.get('sourceFiles')!=sources()or a.get('dataSha256')!=sha(data)or a.get('runtime')!=VERSIONS or versions()!=VERSIONS or a.get('ciChecks')!={'build':'success','integrity':'success','coverage':'success'}or a.get('padding')not in ['none','bucket32']or a.get('mode')!='offline-reference'or not isinstance(a.get('resourceAdmissionId'),str)or not 0<len(a['resourceAdmissionId'])<=128 or a.get('confidenceThreshold')!=.9 or a.get('deadlineMs')!=250 or a.get('scoreTolerance')!=1e-4:
  raise ValueError('Reference admission mismatch')
 if sha(factory)!=FACTORY_SHA or q.digest(base/'model.safetensors')!=q.BASE_SHA or q.digest(checkpoint/'model.safetensors')!=q.CHECKPOINT_SHA:
  raise ValueError('Reference model identity mismatch')
 for name,expected in [('tokenizer.json','a8506e7111b80c6d8635951a02eab0f4e1a8e4e5772da83846579e97b16f61bf'),('tokenizer_config.json','f7c61e32b7a17d19bf8e7037dcb74079a833e53ea9801f24008cac68458f03b7')]:
  if q.digest(base/name)!=expected:
   raise ValueError('Reference tokenizer mismatch')
 q.validate_config(json.loads((base/'config.json').read_text()))
 rows=[json.loads(l)for l in data.read_text().splitlines()]
 if not rows or len({r['id']for r in rows})!=len(rows):
  raise ValueError('Reference rows mismatch')
 for row in rows:
  groups=protocol.validate(row['packet'])
  if 'referenceScores'in row:protocol.select(row['packet'],row['referenceScores'])
  body=json.loads(row['packet']['context'][row['packet']['context'].index('{'):])
  if body.get('originalRequest')!=row['text']or set(row['goldFields'])!={g['id']for g in groups}or any(row['goldFields'][g['id']]not in g['choices']for g in groups):
   raise ValueError('Reference gold/input mismatch')
 return rows

def load_native(base,checkpoint,factory,admission):
 cfg={'variant':'lora4-r8-mlp','base':str(base),'seed':17}
 native_ad={'sourceDigest':protocol.digest(admission['sourceFiles']),'dataDigest':admission['dataSha256'],'resourceAdmissionId':admission['resourceAdmissionId']}
 runtime=factor.load_runtime(cfg,native_ad,checkpoint,json.loads((checkpoint/'checkpoint-metadata.json').read_text()),factory=factory)
 try:runtime.tokenizer=roles.TokenizerView(runtime.tokenizer,roles.declaration(literal_index.ONLY));return runtime
 except BaseException:runtime.close();raise

def run(base,checkpoint,factory,data,admission,destination):
 base,checkpoint,factory,data,destination=map(Path,[base,checkpoint,factory,data,destination]);rows=verify(base,checkpoint,factory,data,admission)
 destination.mkdir(parents=True,exist_ok=False);(destination/'admission.json').write_text(json.dumps(admission,indent=2)+'\n')
 try:runtime=load_native(base,checkpoint,factory,admission)
 except Exception as error:
  (destination/'setup-failure.json').write_text(json.dumps({'failureCode':type(error).__name__,'qualified':False,'confidence':None})+'\n');raise
 records=[]
 try:
  with(destination/'raw.jsonl').open('x')as output:
   for row in rows:
    calls=None;processed=0
    def forward(packed):
     nonlocal calls,processed
     prepared=factor.pad_future(packed,row['packet']['maxTokens'])if admission['padding']=='bucket32'else packed
     result=runtime.score(prepared,packed['positions']);processed=len(prepared['tokens']);calls=result['actualBackbonePythonForwards']
     if calls!=1:
      raise RuntimeError('Unexpected backbone count')
     return result['scores']
    try:
     result=protocol.score(row['packet'],runtime.tokenizer,forward,time.perf_counter)
     if result.get('backbonePasses')==0:calls=0
     record={'id':row['id'],'execution':'not-run'if calls==0 else'completed',**result,'actualBackbonePythonForwards':calls,'exactFields':result.get('selected')==row['goldFields']}
    except Exception as error:record={'id':row['id'],'execution':'failed','failureCode':type(error).__name__,'actualBackbonePythonForwards':calls,'exactFields':False,'timedOut':True}
    if 'scores'in record and 'referenceScores'in row:record['maxAbsoluteDifference']=max(abs(x-y)for x,y in zip(record['scores'],row['referenceScores']))
    record.update(confidence=None,qualified=False,dispatchAdmitted=False,paddingPolicy=admission['padding'],processedTokens=processed);records.append(record);output.write(json.dumps(record,separators=(',',':'))+'\n');output.flush()
    if record['execution']=='failed':break
 finally:runtime.close()
 verify(base,checkpoint,factory,data,admission)
 summary={'planned':len(rows),'recorded':len(records),'exact':sum(r['exactFields']for r in records),'failed':sum(r['execution']=='failed'for r in records),'forwards':sum(r['actualBackbonePythonForwards']or 0 for r in records),'late':sum(r['timedOut']for r in records),'sourceIntegrityAfter':True,'qualified':False,'confidence':None}
 (destination/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');return summary
