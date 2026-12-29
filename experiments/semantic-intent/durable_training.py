"""Full-state orchestration reusing frozen experiment maths; no eager ML imports."""
import importlib.metadata
import importlib.util
import json
import math
from pathlib import Path
import platform
import sys
import time
import training_state as state


def write(path,value):
    with Path(path).open('x') as stream:
        Path(path).chmod(0o600);stream.write(json.dumps(value,indent=2,allow_nan=False)+'\n')


def capture_rng(mx):
    values=list(mx.random.state)
    if len(values)!=1 or tuple(values[0].shape)!=(2,) or values[0].dtype!=mx.uint32:raise ValueError('One actual training-thread uint32[2] PRNG key required')
    return values


def restore_rng(mx,values):
    if not isinstance(values,(list,tuple)) or len(values)!=1 or tuple(values[0].shape)!=(2,) or values[0].dtype!=mx.uint32:raise ValueError('One complete saved uint32[2] PRNG key required')
    words=values[0].tolist()
    if len(words)!=2 or any(type(v) is not int or not 0<=v<=0xffffffff for v in words):raise ValueError('Exact saved key words required')
    # Public key(uint64) maps its high/low words directly; this is the saved key,
    # not the initial training seed. The sentinel is intentionally nonmutable.
    mx.random.seed((words[0]<<32)|words[1]);mx.eval(mx.random.state)
    if capture_rng(mx)[0].tolist()!=words:raise RuntimeError('Actual training-thread PRNG restoration differs')


def runtime_identity(mx,body_module):
    return {'python':sys.version,'platform':platform.platform(),'device':str(mx.default_device()),
            'mlx':importlib.metadata.version('mlx'),'mlx_lm':importlib.metadata.version('mlx-lm'),
            'coreSha256':state.sha(mx.__file__),'bodySha256':state.sha(sys.modules[body_module].__file__),
            'pythonSha256':state.sha(sys.executable),'statePolicy':'single-training-thread-stateless-full-context-dropout0.v1'}


def contract_for(cfg,ad,source_digest,identity):
    return {'config':{k:v for k,v in cfg.items() if k!='updates'},'baseFiles':ad['baseFiles'],'outerSourceDigest':source_digest,'runtime':identity}


def original_with_state(f,cfg,ad,destination,state_root,source_digest):
    """Compatibility-only passive observation of the immutable original runner."""
    f.training.verify_admission(cfg,ad)
    if cfg['updates']!=50 or sys.gettrace() is not None:raise ValueError('Untraced fixed50 compatibility worker required')
    captured={}
    def observe(frame,event,arg):
        if frame.f_code is f.training.run_training.__code__:
            if 'model' in frame.f_locals:captured['body']=type(frame.f_locals['model'].backbone.model).__module__
            if event=='return' and isinstance(arg,dict) and arg.get('completedUpdates')==50:
                captured.update(parameters=frame.f_locals['updated'],moments=frame.f_locals['state'])
            return observe
        return None
    sys.settrace(observe)
    try:meta=f.training.run_training(cfg,ad,destination)
    finally:sys.settrace(None)
    import mlx.core as mx
    if set(captured)!={'body','parameters','moments'}:raise RuntimeError('Original full state was not observed')
    rows=f.training.read_rows(Path(cfg['dataRoot'])/'training.jsonl')
    plan=[[rows[i]['id'] for i in ids] for ids in f.training.plan_batches(len(rows),50,cfg['batchSize'],cfg['seed'])]
    journal=f.training.read_rows(Path(destination)/'updates.jsonl');snap_root=Path(state_root);snap_root.mkdir(parents=True,exist_ok=False,mode=0o700)
    snap=snap_root/'step-000050'
    def save(path,arrays):mx.eval(arrays);mx.save_safetensors(str(path),arrays)
    seal=state.commit(snap,contract=contract_for(cfg,ad,source_digest,runtime_identity(mx,captured['body'])),parameters=captured['parameters'],moments=captured['moments'],rng=list(mx.random.state),step=50,target=50,journal=journal,plan=plan,save_arrays=save,is_finite=lambda x:mx.all(mx.isfinite(x)).item(),allowed_root=snap_root)
    return {'completedUpdates':50,'newUpdates':50,'historicalUpdates':0,'snapshotPath':str(snap.resolve()),'snapshotSha256':seal,'modelSha256':meta['modelSha256'],'qualified':False}


class MLXEngine:
    def __init__(self,f,cfg,ad,factory_loader=None):
        factory_ad=f.training.verify_admission(cfg,ad)
        import mlx.core as mx
        import mlx.nn as nn
        from mlx.utils import tree_flatten,tree_unflatten
        self.f=f;self.cfg=cfg;self.mx=mx;self.flatten=tree_flatten;self.unflatten=tree_unflatten;self.model=None;self.moments={}
        try:
            if factory_loader is None:
                spec=importlib.util.spec_from_file_location('durable_verified_factory',f.training.FACTORY)
                factory=importlib.util.module_from_spec(spec);spec.loader.exec_module(factory)
            else:factory=factory_loader()
            self.model,self.tokenizer=factory.build_scorer(cfg['variant'],factory_ad,cfg['base'],cfg['seed'])
            capture_rng(mx)
            self.rows=f.training.read_rows(Path(cfg['dataRoot'])/'training.jsonl');dev=f.training.read_rows(Path(cfg['dataRoot'])/'development.jsonl')
            f.training.verify_split(self.rows,dev)
            self.encoded=f.training.prepare(self.rows,self.tokenizer);encoded_dev=f.training.prepare(dev,self.tokenizer)
            f.training.verify_split(self.rows,dev,self.encoded,encoded_dev)
            self.audit={'trainingRows':len(self.encoded),'developmentRows':len(encoded_dev),'maxTrainingTokens':max(len(r['pack']['tokens']) for r in self.encoded),'maxDevelopmentTokens':max(len(r['pack']['tokens']) for r in encoded_dev),'truncated':0,'backbonePasses':0}
            self.model.train()
            def loss(network,batch):return f.training.forward_grouped(network,batch,mx.array,mx.logsumexp,lambda xs:mx.mean(mx.stack(xs)))
            self.value_grad=nn.value_and_grad(self.model,loss)
            self.identity=runtime_identity(mx,type(self.model.backbone.model).__module__)
        except BaseException:
            self.close();raise
    @property
    def parameters(self):return dict(self.flatten(self.model.trainable_parameters()))
    @property
    def moment_tensors(self):return self.moments
    @property
    def rng(self):return capture_rng(self.mx)
    def finite(self,value):return self.mx.all(self.mx.isfinite(value)).item()
    def save_arrays(self,path,arrays):self.mx.eval(arrays);self.mx.save_safetensors(str(path),arrays)
    def load_arrays(self,path):return self.mx.load(str(path))
    def restore(self,snapshot):
        self.f.evaluation.validate_weights(self.parameters,snapshot['parameters'],list(snapshot['parameters']),self.finite)
        self.model.update(self.unflatten(list(snapshot['parameters'].items())));self.moments=snapshot['moments'];restore_rng(self.mx,snapshot['rng'])
        self.mx.eval(self.model.parameters(),self.moments,self.mx.random.state)
    def update(self,indices,step):
        batch=self.f.training.collate([self.encoded[i] for i in indices]);started=time.perf_counter()
        with self.f.training.BackboneCounter(self.model.backbone.model) as count:
            value,grads=self.value_grad(self.model,batch);self.mx.eval(value,grads)
        if count.count!=1:raise RuntimeError('Exactly one observed training backbone call required')
        flat=self.parameters;gradients=dict(self.flatten(grads))
        updated,self.moments,clip=self.f.training.adamw_step(flat,gradients,self.moments,step,self.cfg['optimizer'],self.mx.sqrt,lambda x:self.mx.sum(x.astype(self.mx.float32)**2).item())
        if not math.isfinite(value.item()) or any(not self.finite(p) for p in updated.values()):raise RuntimeError('Nonfinite loss/weights')
        self.model.update(self.unflatten(list(updated.items())));self.mx.eval(self.model.parameters(),self.moments)
        return {'loss':value.item(),'supervisedFieldDecisions':sum(len(y) for y in batch['labels']),'actualBackbonePythonForwards':count.count,'elapsedMs':(time.perf_counter()-started)*1000,**clip}
    def close(self):self.model=None;self.moments={};self.mx.clear_cache()


def train_stage(f,cfg,ad,destination,state_root,source_digest,*,loader=None,resume=None,interval=1000):
    f.training.verify_admission(cfg,ad)
    if not isinstance(source_digest,str) or len(source_digest)!=64 or type(interval) is not int or not 1<=interval<=1000:raise ValueError('Bound source identity and checkpoint cadence required')
    dest=Path(destination);snap_root=Path(state_root)
    if dest.exists() or dest.is_symlink():raise FileExistsError('New immutable training execution required')
    protected=[Path(cfg['dataRoot']).resolve(),Path(cfg['base']).resolve(),Path(__file__).resolve().parent,*{Path(p).resolve().parent for p in cfg['sourceFiles']}]
    if resume is not None:protected.append(Path(resume[0]).resolve())
    if any(p==x.resolve() or p in x.resolve().parents for p in protected for x in [dest,snap_root]) or snap_root.is_symlink():raise ValueError('Cannot alter source/data/base/parent snapshot')
    dest.mkdir(parents=True,exist_ok=False,mode=0o700);snap_root.mkdir(parents=True,exist_ok=True,mode=0o700)
    write(dest/'config.json',cfg);write(dest/'admission.json',ad)
    engine=None;completed=historical=new=0;written=False;snapshot_path=None;snapshot_sha=None
    try:
        engine=(loader or MLXEngine)(f,cfg,ad)
        initial_keys=list(engine.parameters);plan=f.training.plan_batches(len(engine.rows),cfg['updates'],cfg['batchSize'],cfg['seed'])
        plan_ids=[[engine.rows[i]['id'] for i in ids] for ids in plan]
        contract=contract_for(cfg,ad,source_digest,engine.identity)
        journal=[]
        if resume is not None:
            path,seal,allowed_root=resume
            loaded=state.restore(path,expected_sha=seal,contract=contract,expected_parameters=engine.parameters,expected_rng=engine.rng,plan=plan_ids,load_arrays=engine.load_arrays,is_finite=engine.finite,allowed_root=allowed_root)
            if loaded['step']>cfg['updates'] or loaded['target']>cfg['updates'] or (loaded['step']!=loaded['target'] and loaded['target']!=cfg['updates']):raise ValueError('Incomplete targets cannot change or shrink')
            engine.restore(loaded);completed=historical=loaded['step'];journal=loaded['journal'];snapshot_path=str(Path(path).resolve());snapshot_sha=seal
        write(dest/'token-audit.json',engine.audit);write(dest/'batch-plan.json',plan)
        with (dest/'updates.jsonl').open('x') as stream:
            (dest/'updates.jsonl').chmod(0o600)
            for row in journal:stream.write(state.canonical(row)+'\n')
            stream.flush()
            for step in range(completed+1,cfg['updates']+1):
                row=engine.update(plan[step-1],step)
                if type(row.get('actualBackbonePythonForwards')) is not int or row['actualBackbonePythonForwards']!=1:raise RuntimeError('Unobserved new forward cannot be accepted')
                row.update(update=step,rowIds=plan_ids[step-1],originExecutionId=ad['resourceAdmissionId'])
                journal.append(row);stream.write(state.canonical(row)+'\n');stream.flush();completed=step;new+=1
                if step%interval==0 or step==cfg['updates']:
                    path=snap_root/('step-'+str(step).zfill(6))
                    seal=state.commit(path,contract=contract,parameters=engine.parameters,moments=engine.moment_tensors,rng=engine.rng,step=step,target=cfg['updates'],journal=journal,plan=plan_ids,save_arrays=engine.save_arrays,is_finite=engine.finite,allowed_root=snap_root)
                    snapshot_path=str(path.resolve());snapshot_sha=seal
                    receipt={'step':step,'path':snapshot_path,'sha256':seal,'kind':'completed-horizon' if step==cfg['updates'] else 'resume-only','qualified':False}
                    with (dest/'snapshots.jsonl').open('a') as out:(dest/'snapshots.jsonl').chmod(0o600);out.write(state.canonical(receipt)+'\n');out.flush()
        engine.save_arrays(dest/'model.safetensors',engine.parameters)
        meta={'version':f.training.VERSION,'variant':cfg['variant'],'completedUpdates':completed,'seed':cfg['seed'],'initialTrainableKeys':sorted(initial_keys),
              'sourceDigest':ad['sourceDigest'],'dataDigest':ad['dataDigest'],'configDigest':ad['configDigest'],'baseFiles':ad['baseFiles'],
              'modelSha256':state.sha(dest/'model.safetensors'),'tokenAuditDigest':state.sha(dest/'token-audit.json'),'batchPlanDigest':state.sha(dest/'batch-plan.json'),
              'optimizer':cfg['optimizer'],'groupedFields':[g['id'] for g in f.training.domain.groups()],'developmentEvaluated':False,'qualified':False,
              'runner':'durable-experiment.v1','outerSourceDigest':source_digest,'runtimeIdentity':engine.identity,'newPhysicalUpdates':new,'historicalCommittedUpdates':historical,
              'snapshotPath':snapshot_path,'snapshotSha256':snapshot_sha}
        f.training.verify_admission(cfg,ad);write(dest/'checkpoint-metadata.json',meta);written=True
        return {'completedUpdates':completed,'newUpdates':new,'historicalUpdates':historical,'snapshotPath':snapshot_path,'snapshotSha256':snapshot_sha,'modelSha256':meta['modelSha256'],'qualified':False}
    finally:
        try:
            write(dest/'completion.json',{'completedUpdates':completed,'plannedUpdates':cfg['updates'],'checkpointWritten':written,'developmentEvaluated':False,'qualified':False,'newPhysicalUpdates':new,'historicalCommittedUpdates':historical})
        finally:
            if engine is not None:engine.close()
