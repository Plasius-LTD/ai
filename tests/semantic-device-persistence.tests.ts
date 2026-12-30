import { describe,it,expect,vi } from 'vitest';
import { IDBFactory } from 'fake-indexeddb';
import { createBrowserJournal } from '../experiments/semantic-intent/device/persistence.js';
describe('encrypted private IndexedDB persistence',()=>{
 it('reopens encrypted records with a persisted nonextractable key and clears old key/history',async()=>{
  const factory=new IDBFactory();const first=await createBrowserJournal(factory);
  const id=await first.begin({text:'private words',modelRevision:'best'});
  await first.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:12,confidence:null},{value:1});
  const second=await createBrowserJournal(factory);expect((await second.exportPrivate())[0].request.text).toBe('private words');
  await second.clear();expect(await second.exportPrivate()).toEqual([]);
  const next=await createBrowserJournal(factory);await next.begin({text:'new history',modelRevision:'best'});await next.recover();expect((await next.summary()).pending).toBe(1);
 });
});

describe('cross-instance journal lifecycle',()=>{
 it('does not recover another instance live request',async()=>{const factory=new IDBFactory();const a=await createBrowserJournal(factory);const id=await a.begin({text:'live',modelRevision:'best'});const b=await createBrowserJournal(factory);await b.recover();expect((await b.summary()).pending).toBe(1);await a.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:12,confidence:null},{});expect((await b.summary()).executed).toBe(1);});
 it('rotates a cleared epoch without allowing a cached writer to create orphaned ciphertext',async()=>{const factory=new IDBFactory();const a=await createBrowserJournal(factory);await a.begin({text:'old',modelRevision:'best'});const b=await createBrowserJournal(factory);await b.clear();await a.begin({text:'new after clear',modelRevision:'best'});const c=await createBrowserJournal(factory);expect((await c.exportPrivate()).map(row=>row.request.text)).toEqual(['new after clear']);});
});

describe('transactional clear and writer fencing',()=>{
 it('rejects an in-flight encryption from a cleared epoch and allows a fresh writer',async()=>{
  const factory=new IDBFactory();const a=await createBrowserJournal(factory);const b=await createBrowserJournal(factory);const original=crypto.subtle.encrypt.bind(crypto.subtle);let release:()=>void=()=>{};let captured=false;
  const spy=vi.spyOn(crypto.subtle,'encrypt').mockImplementation(async(...args)=>{const encrypted=await original(...args);await new Promise<void>(resolve=>{release=resolve;captured=true;});return encrypted;});
  try{const pending=a.begin({text:'must not resurrect',modelRevision:'best'});const rejected=expect(pending).rejects.toThrow('JOURNAL_STALE_EPOCH');await vi.waitFor(()=>expect(captured).toBe(true));await b.clear();release();await rejected;}finally{spy.mockRestore();}
  await a.begin({text:'new epoch',modelRevision:'best'});const c=await createBrowserJournal(factory);expect((await c.exportPrivate()).map(r=>r.request.text)).toEqual(['new epoch']);
 });
 it('uses a write-transaction capacity bound without evicting another live request',async()=>{const factory=new IDBFactory();const a=await createBrowserJournal(factory,{maxRecords:1});const b=await createBrowserJournal(factory,{maxRecords:1});const outcomes=await Promise.allSettled([a.begin({text:'first',modelRevision:'best'}),b.begin({text:'second',modelRevision:'best'})]);expect(outcomes.filter(r=>r.status==='fulfilled')).toHaveLength(1);expect(outcomes.filter(r=>r.status==='rejected')).toHaveLength(1);expect((await a.summary()).pending).toBe(1);});
 it('allows only one terminal writer rather than overwriting a different tab',async()=>{const factory=new IDBFactory();const a=await createBrowserJournal(factory);const b=await createBrowserJournal(factory);const id=await a.begin({text:'live',modelRevision:'best'});const outcome={execution:'succeeded' as const,semantic:'unverified' as const,elapsedMs:20,confidence:null};const attempts=await Promise.allSettled([a.finish(id,outcome,{writer:'a'}),b.finish(id,outcome,{writer:'b'})]);expect(attempts.filter(r=>r.status==='fulfilled')).toHaveLength(1);expect((await a.summary()).executed).toBe(1);});
 it('expires a pending lease honestly while privacy retention stays independent',async()=>{let now=1000;const factory=new IDBFactory();const a=await createBrowserJournal(factory,{now:()=>now,pendingLeaseMs:1000,retentionMs:10000});await a.begin({text:'orphaned',modelRevision:'best'});const b=await createBrowserJournal(factory,{now:()=>now,pendingLeaseMs:1000,retentionMs:10000});await b.recover();expect((await b.summary()).pending).toBe(1);now=2001;await b.recover();const record=(await b.exportPrivate())[0];expect(record.outcome).toMatchObject({execution:'failed',failureCode:'interrupted',elapsedMs:null});expect((await b.summary()).late).toBe(0);
 const short=await createBrowserJournal(new IDBFactory(),{now:()=>now,retentionMs:100,pendingLeaseMs:1000});await short.begin({text:'short privacy lifetime',modelRevision:'best'});now+=101;await short.recover();expect(await short.exportPrivate()).toEqual([]);
 });
});

describe('v1 journal migration',()=>{
 it('retains decryptable old history while upgrading the key epoch and conditional writes',async()=>{
  const factory=new IDBFactory();const db=await new Promise<IDBDatabase>((resolve,reject)=>{const open=factory.open('device-analyst-private-v1',1);open.onupgradeneeded=()=>{open.result.createObjectStore('records',{keyPath:'id'});open.result.createObjectStore('keys');};open.onerror=()=>reject(open.error);open.onsuccess=()=>resolve(open.result);});
  const key=await crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']);const id=crypto.randomUUID();const createdAt=Date.now();const outcome={execution:'pending',semantic:'unverified',elapsedMs:null,confidence:null};const iv=crypto.getRandomValues(new Uint8Array(12));
  const ciphertext=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:new TextEncoder().encode(JSON.stringify(['device-journal.v1',id,createdAt,'best',outcome]))},key,new TextEncoder().encode(JSON.stringify({request:{text:'legacy private phrase',modelRevision:'best'}}))));
  await new Promise<void>((resolve,reject)=>{const tx=db.transaction(['records','keys'],'readwrite');tx.objectStore('keys').put(key,'journal');tx.objectStore('records').put({id,createdAt,modelRevision:'best',outcome,iv,ciphertext});tx.oncomplete=()=>resolve();tx.onabort=()=>reject(tx.error);});db.close();
  const upgraded=await createBrowserJournal(factory);expect((await upgraded.exportPrivate())[0].request.text).toBe('legacy private phrase');await upgraded.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:11,confidence:null},{});const second=await createBrowserJournal(factory);expect((await second.summary()).executed).toBe(1);
 });
});

describe('clear during first key creation',()=>{
 it('fences an old begin even before its first cryptographic key is published',async()=>{
  const factory=new IDBFactory();const a=await createBrowserJournal(factory);const b=await createBrowserJournal(factory);const original=crypto.subtle.generateKey.bind(crypto.subtle);let release:()=>void=()=>{};let captured=false;
  const spy=vi.spyOn(crypto.subtle,'generateKey').mockImplementation(async(...args)=>{const key=await original(...args);await new Promise<void>(resolve=>{release=resolve;captured=true;});return key;});
  try{const pending=a.begin({text:'must not return after clear',modelRevision:'best'});const rejected=expect(pending).rejects.toThrow('JOURNAL_STALE_EPOCH');await vi.waitFor(()=>expect(captured).toBe(true));await b.clear();release();await rejected;}finally{spy.mockRestore();}
  const c=await createBrowserJournal(factory);expect(await c.exportPrivate()).toEqual([]);
 });
});

describe('same ID concurrent create fence',()=>{
 it('does not replace a row when two independent tabs encrypt the same request ID',async()=>{const factory=new IDBFactory();const a=await createBrowserJournal(factory);const b=await createBrowserJournal(factory);const id=crypto.randomUUID();let captured=0;const releases:Array<()=>void>=[];const original=crypto.subtle.encrypt.bind(crypto.subtle);const spy=vi.spyOn(crypto.subtle,'encrypt').mockImplementation(async(...args)=>{const ciphertext=await original(...args);captured++;await new Promise<void>(resolve=>releases.push(resolve));return ciphertext;});
 try{const outcomes=Promise.allSettled([a.begin({text:'first',modelRevision:'best'},id),b.begin({text:'second',modelRevision:'best'},id)]);await vi.waitFor(()=>expect(captured).toBe(2));releases.forEach(fn=>fn());const rows=await outcomes;expect(rows.filter(r=>r.status==='fulfilled')).toHaveLength(1);const failure=rows.find(r=>r.status==='rejected');expect(failure?.status==='rejected'?failure.reason.message:'').toBe('DUPLICATE_REQUEST');expect(await a.exportPrivate()).toHaveLength(1);}finally{spy.mockRestore();}
 });
});
