/** Private diagnostic records. No network sender, gameplay authority or confidence fit. */
export interface Outcome {
  execution: 'pending' | 'succeeded' | 'failed' | 'cancelled' | 'unavailable';
  semantic: 'unverified' | 'correct' | 'incorrect';
  elapsedMs: number | null;
  confidence: null;
  goldSource?: 'fixture' | 'user';
  failureCode?: 'download' | 'integrity' | 'quota' | 'unsupported' | 'execution' | 'interrupted' | 'cancelled';
}
export interface JournalRecord { id: string; createdAt: number; modelRevision: string; outcome: Outcome; epoch?:string; revision?:string; pendingUntil?:number; iv: Uint8Array; ciphertext: Uint8Array; }
export interface JournalStorage { list(): Promise<JournalRecord[]>; put(record: JournalRecord, condition:{kind:'create';maximum:number}|{kind:'replace';revision?:string}): Promise<void>; delete(id: string, revision?:string, epoch?:string): Promise<void>; clear(): Promise<unknown>; }
export interface JournalRequest { text: string; modelRevision: string; context?: unknown; resolver?:{modelId:string;manifestSha256:string;protocol:string}; }
export interface JournalFeedback {assessment:'correct'|'incorrect'|'unverified';createdAt:number;source:'user'}
interface PrivatePayload { request: JournalRequest; result?: unknown; feedback?:JournalFeedback[]; }
const encoder = new TextEncoder();
function error(code:string):never { throw new Error(code); }
function validateOutcome(value: Outcome, terminal = false): void {
  if (!value || !['pending','succeeded','failed','cancelled','unavailable'].includes(value.execution) ||
      !['unverified','correct','incorrect'].includes(value.semantic) ||
      (value.elapsedMs !== null && (!Number.isFinite(value.elapsedMs) || value.elapsedMs < 0)) ||
      (value.goldSource !== undefined && !['fixture','user'].includes(value.goldSource)) ||
      (value.failureCode !== undefined && !['download','integrity','quota','unsupported','execution','interrupted','cancelled'].includes(value.failureCode)) ||
      (terminal && (value.execution === 'pending' || value.elapsedMs === null)) ||
      (value.execution !== 'succeeded' && value.semantic !== 'unverified')) error('INVALID_OUTCOME');
  if (value.confidence !== null) error('UNCALIBRATED');
  if (value.semantic !== 'unverified' && value.goldSource === undefined) error('GOLD_REQUIRED');
}
/** Aggregates intentionally omit text, model IDs, record IDs, timestamps and results. */
export function summariseDeviceOutcomes(outcomes: readonly Outcome[]) {
  const result = { total:outcomes.length, pending:0, executed:0, failed:0, cancelled:0, unavailable:0,
    correct:0, incorrect:0, userCorrect:0, userIncorrect:0, unverified:0, late:0, qualified:false as const };
  for (const outcome of outcomes) {
    validateOutcome(outcome);
    if (outcome.execution === 'succeeded') result.executed++;
    else result[outcome.execution]++;
    if (outcome.semantic === 'unverified') result.unverified++;
    else if (outcome.goldSource === 'fixture') result[outcome.semantic]++;
    else result[outcome.semantic === 'correct' ? 'userCorrect' : 'userIncorrect']++;
    if (outcome.elapsedMs !== null && outcome.elapsedMs >= 250) result.late++;
  }
  return result;
}
export function createDeviceJournal(options: { storage: JournalStorage; key(): Promise<CryptoKey>; keyContext?:()=>Promise<{epoch:string;key:CryptoKey}>; keyForEpoch?:(epoch:string)=>Promise<CryptoKey>; now?:()=>number; retentionMs?:number; maxRecords?:number; pendingLeaseMs?:number }) {
  const now = options.now ?? Date.now;
  const retention = options.retentionMs ?? 7*24*60*60*1000;
  const maximum = options.maxRecords ?? 500;
  const lease = options.pendingLeaseMs ?? 60_000;
  if (!Number.isFinite(lease)||lease<1000||lease>3_600_000||!Number.isFinite(retention) || retention <= 0 || !Number.isInteger(maximum) || maximum < 1 || maximum > 10000) error('INVALID_LIMITS');
  let queue: Promise<unknown> = Promise.resolve();
  function serial<T>(work:()=>Promise<T>): Promise<T> { const next=queue.then(work); queue=next.catch(()=>undefined); return next; }
  function aad(record: Pick<JournalRecord,'id'|'createdAt'|'modelRevision'|'outcome'|'epoch'|'revision'|'pendingUntil'>) {
    if(record.revision)return encoder.encode(JSON.stringify(['device-journal.v2',record.id,record.createdAt,record.modelRevision,record.outcome,record.epoch??null,record.revision,record.pendingUntil??null]));
    return encoder.encode(JSON.stringify(['device-journal.v1',record.id,record.createdAt,record.modelRevision,record.outcome]));
  }
  const expired=(row:JournalRecord)=>row.outcome.execution!=='pending'||now()>=(row.pendingUntil??row.createdAt+lease);
  async function prune(reserve=0, expectedEpoch?:string) {
    const epoch=expectedEpoch??(await options.keyContext?.())?.epoch;
    const rows=(await options.storage.list()).sort((a,b)=>a.createdAt-b.createdAt || a.id.localeCompare(b.id));
    const current:JournalRecord[]=[];
    for(const row of rows){if(row.createdAt<now()-retention)await options.storage.delete(row.id,row.revision,epoch);else current.push(row);}
    let remove=Math.max(0,current.length+reserve-maximum);
    for(const row of current){if(remove&&expired(row)){await options.storage.delete(row.id,row.revision,epoch);remove--;}}
    if(remove)error('JOURNAL_CAPACITY');
  }
  async function decode(row: JournalRecord): Promise<PrivatePayload> {
    try {
      const data=await crypto.subtle.decrypt({name:'AES-GCM',iv:row.iv as Uint8Array<ArrayBuffer>,additionalData:aad(row)},await(row.epoch&&options.keyForEpoch?options.keyForEpoch(row.epoch):options.key()),row.ciphertext as Uint8Array<ArrayBuffer>);
      return JSON.parse(new TextDecoder().decode(data)) as PrivatePayload;
    } catch { return error('JOURNAL_CORRUPT'); }
  }
  async function save(row: Omit<JournalRecord,'iv'|'ciphertext'>, payload: PrivatePayload, condition:Parameters<JournalStorage['put']>[1]) {
    let bytes: Uint8Array;
    try { bytes=encoder.encode(JSON.stringify(payload)); } catch { return error('INVALID_REQUEST'); }
    if (bytes.byteLength > 262144) error('INVALID_REQUEST');
    const context=row.epoch&&options.keyForEpoch?{epoch:row.epoch,key:await options.keyForEpoch(row.epoch)}:await options.keyContext?.();
    const checked={...row,revision:crypto.randomUUID(),...(context?{epoch:context.epoch}:{})};
    const iv=crypto.getRandomValues(new Uint8Array(12));
    const ciphertext=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:aad(checked)},context?.key??await options.key(),bytes as Uint8Array<ArrayBuffer>));
    await options.storage.put({...checked,iv,ciphertext},condition);
  }
  return {
    begin(request: JournalRequest, suppliedId?:string): Promise<string> { return serial(async()=>{
      if (!request || typeof request.text!=='string' || !request.text.trim() || request.text.length>8192 || typeof request.modelRevision!=='string' || !/^[a-zA-Z0-9._-]{1,128}$/.test(request.modelRevision)) error('INVALID_REQUEST');
      if(request.resolver!==undefined){const r=request.resolver;if(!r||typeof r!=='object'||Array.isArray(r)||Object.keys(r).length!==3||!Object.keys(r).every(k=>['modelId','manifestSha256','protocol'].includes(k))||typeof r.modelId!=='string'||!/^[a-zA-Z0-9._-]{1,128}$/.test(r.modelId)||typeof r.manifestSha256!=='string'||!/^[a-f0-9]{64}$/.test(r.manifestSha256)||typeof r.protocol!=='string'||!/^[a-zA-Z0-9._-]{1,128}$/.test(r.protocol))error('INVALID_REQUEST');}
      // Validate before evicting any existing record.
      try { if (encoder.encode(JSON.stringify(request)).byteLength>131072) error('INVALID_REQUEST'); } catch { error('INVALID_REQUEST'); }
      if(suppliedId!==undefined&&!/^[a-f0-9-]{36}$/.test(suppliedId))error('INVALID_REQUEST');
      const context=await options.keyContext?.();
      const id=suppliedId??crypto.randomUUID();if((await options.storage.list()).some(r=>r.id===id))error('DUPLICATE_REQUEST');await prune(1,context?.epoch);
      await save({id,createdAt:now(),...(context?{epoch:context.epoch}:{}),modelRevision:request.modelRevision,pendingUntil:now()+lease,outcome:{execution:'pending',semantic:'unverified',elapsedMs:null,confidence:null}},{request},{kind:'create',maximum});return id;
    }); },
    finish(id:string,outcome:Outcome,result:unknown):Promise<void> { return serial(async()=>{
      validateOutcome(outcome,true); await prune();const row=(await options.storage.list()).find(r=>r.id===id);
      if (!row) error('REQUEST_NOT_FOUND');if (row.outcome.execution!=='pending') error('ALREADY_TERMINAL');
      const payload=await decode(row);await save({...row,outcome:{...outcome}},{request:payload.request,result},{kind:'replace',revision:row.revision});
    }); },
    recover():Promise<void> { return serial(async()=>{
      await prune();for (const row of await options.storage.list()) if(row.outcome.execution==='pending'&&expired(row)) {
        const payload=await decode(row);await save({...row,outcome:{execution:'failed',semantic:'unverified',confidence:null,elapsedMs:null,failureCode:'interrupted'}},payload,{kind:'replace',revision:row.revision});
      }
    }); },
    annotate(id:string,assessment:'correct'|'incorrect'|'unverified'):Promise<void> { return serial(async()=>{
      if(!['correct','incorrect','unverified'].includes(assessment))error('INVALID_FEEDBACK');await prune();const row=(await options.storage.list()).find(r=>r.id===id);
      if(!row)error('REQUEST_NOT_FOUND');if(row.outcome.execution!=='succeeded')error('FEEDBACK_REQUIRES_EXECUTION');const payload=await decode(row);const feedback=payload.feedback??[];if(feedback.length>=100)error('FEEDBACK_LIMIT');
      await save(row,{...payload,feedback:[...feedback,{assessment,createdAt:now(),source:'user'}]},{kind:'replace',revision:row.revision});
    }); },
    exportPrivate():Promise<Array<{id:string;createdAt:number;outcome:Outcome;request:JournalRequest;result?:unknown;feedback?:JournalFeedback[]}>> { return serial(async()=>{
      await prune();return Promise.all((await options.storage.list()).map(async row=>({id:row.id,createdAt:row.createdAt,outcome:row.outcome,...await decode(row)})));
    }); },
    summary() { return serial(async()=>{await prune();const rows=await options.storage.list();for(const row of rows) await decode(row);return summariseDeviceOutcomes(rows.map(r=>r.outcome));}); },
    clear() { return serial(async()=>{await options.storage.clear();}); },
  };
}
