import { describe, it, expect } from 'vitest';
import { createDeviceJournal, summariseDeviceOutcomes, type JournalRecord } from '../experiments/semantic-intent/device/journal.js';
function fixture() {
  const rows = new Map<string, JournalRecord>(); let time = 1000;
  const key = crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']);
  const journal = createDeviceJournal({ storage: { list: async()=>[...rows.values()], put:async r=>{rows.set(r.id,r);}, delete:async id=>{rows.delete(id);}, clear:async()=>rows.clear() }, key:()=>key, now:()=>time, retentionMs:10000, pendingLeaseMs:1000, maxRecords:2 });
  return {journal,rows,tick:(ms=10001)=>{time+=ms;}};
}
describe('private device diagnostic journal',()=>{
 it('encrypts exact requests and private outputs; summaries expose only aggregate outcomes',async()=>{
  const {journal,rows}=fixture();const id=await journal.begin({text:'private request phrase',modelRevision:'best-v1',context:{secret:'context'}});
  await journal.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:20,confidence:null},{selected:{resource:'heat'}});
  expect(JSON.stringify([...rows.values()])).not.toContain('private request phrase');expect(JSON.stringify([...rows.values()])).not.toContain('context');
  const restored=await journal.exportPrivate();expect(restored[0].request.text).toBe('private request phrase');expect(restored[0].result).toEqual({selected:{resource:'heat'}});
  const metrics=await journal.summary();expect(metrics.executed).toBe(1);expect(metrics.correct).toBe(0);expect(metrics.unverified).toBe(1);expect(JSON.stringify(metrics)).not.toContain(id);expect(JSON.stringify(metrics)).not.toContain('best-v1');
 });
 it('keeps unknown gold and uncalibrated confidence distinct from success',async()=>{
  const {journal}=fixture();const id=await journal.begin({text:'Do something',modelRevision:'best'});
  await expect(journal.finish(id,{execution:'succeeded',semantic:'correct',elapsedMs:10,confidence:null},{})).rejects.toThrow('GOLD_REQUIRED');
  // @ts-expect-error Negative runtime case: calibrated confidence is not supplied by this tool.
  await expect(journal.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:10,confidence:.99},{})).rejects.toThrow('UNCALIBRATED');
  await journal.finish(id,{execution:'succeeded',semantic:'correct',elapsedMs:250,confidence:null,goldSource:'fixture'},{});
  const s=await journal.summary();expect(s.correct).toBe(1);expect(s.late).toBe(1);expect(s.qualified).toBe(false);
 });
 it('bounds inputs and outcomes without leaking rejected values',async()=>{
  const {journal}=fixture();await expect(journal.begin({text:'x'.repeat(8193),modelRevision:'best'})).rejects.toThrow('INVALID_REQUEST');
  const id=await journal.begin({text:'test',modelRevision:'best'});
  await expect(journal.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:NaN,confidence:null},{})).rejects.toThrow('INVALID_OUTCOME');
  await journal.finish(id,{execution:'failed',semantic:'unverified',elapsedMs:12,confidence:null,failureCode:'execution'},{});
  await expect(journal.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:13,confidence:null},{})).rejects.toThrow('ALREADY_TERMINAL');
 });
 it('enforces retention/count limits and explicit deletion',async()=>{
  const {journal,rows,tick}=fixture();const first=await journal.begin({text:'one',modelRevision:'best'});await journal.finish(first,{execution:'succeeded',semantic:'unverified',elapsedMs:1,confidence:null},{});await journal.begin({text:'two',modelRevision:'best'});await journal.begin({text:'three',modelRevision:'best'});expect(rows.size).toBe(2);
  tick();expect(await journal.exportPrivate()).toEqual([]);expect(rows.size).toBe(0);
  await journal.begin({text:'four',modelRevision:'best'});await journal.clear();expect(rows.size).toBe(0);
 });
 it('marks interrupted pending requests honestly and rejects corrupted ciphertext',async()=>{
  const {journal,rows,tick}=fixture();const id=await journal.begin({text:'pending',modelRevision:'best'});tick(1001);await journal.recover();expect((await journal.summary()).failed).toBe(1);
  const row=rows.get(id)!;row.ciphertext[0]^=1;await expect(journal.exportPrivate()).rejects.toThrow('JOURNAL_CORRUPT');
 });
 it('does not treat user feedback as authoritative fixture accuracy',()=>{
  const s=summariseDeviceOutcomes([{execution:'succeeded',semantic:'incorrect',elapsedMs:11,confidence:null,goldSource:'user'}]);expect(s.userIncorrect).toBe(1);expect(s.incorrect).toBe(0);
 });
});

describe('pending recovery leases',()=>{
 it('keeps a recent pending record live instead of assigning an interruption',async()=>{const{journal}=fixture();await journal.begin({text:'live',modelRevision:'best'});await journal.recover();expect((await journal.summary()).pending).toBe(1);});
});

describe('private after-the-fact user assessment',()=>{
 it('appends encrypted user feedback without replacing original raw results or fixture accuracy',async()=>{const{journal,rows}=fixture();const id=await journal.begin({text:'private phrase',modelRevision:'best'});await expect(journal.annotate(id,'correct')).rejects.toThrow('FEEDBACK_REQUIRES_EXECUTION');await journal.finish(id,{execution:'succeeded',semantic:'incorrect',elapsedMs:20,confidence:null,goldSource:'fixture'},{raw:'unchanged'});await journal.annotate(id,'correct');await journal.annotate(id,'unverified');const row=(await journal.exportPrivate())[0];expect(row.result).toEqual({raw:'unchanged'});expect(row.outcome.semantic).toBe('incorrect');expect(row.feedback?.map(v=>v.assessment)).toEqual(['correct','unverified']);expect(row.feedback?.every(v=>v.source==='user')).toBe(true);expect(JSON.stringify([...rows.values()])).not.toContain('assessment');expect((await journal.summary()).incorrect).toBe(1);await expect(journal.annotate('missing','correct')).rejects.toThrow('REQUEST_NOT_FOUND');});
});

describe('journal admission and privacy guards',()=>{
 it('rejects invalid policy configurations before recording data',async()=>{const storage={list:async()=>[],put:async()=>{},delete:async()=>{},clear:async()=>{}};const key=()=>crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']);for(const policy of [{pendingLeaseMs:250},{pendingLeaseMs:3_600_001},{retentionMs:0},{maxRecords:0},{maxRecords:10001}])expect(()=>createDeviceJournal({storage,key,...policy})).toThrow('INVALID_LIMITS');});
 it('bounds private serialization and IDs and never silently replaces a duplicate',async()=>{const{journal}=fixture();const circular:Record<string,unknown>={};circular.self=circular;await expect(journal.begin({text:'private',modelRevision:'best',context:circular})).rejects.toThrow('INVALID_REQUEST');await expect(journal.begin({text:'private',modelRevision:'best',context:'x'.repeat(131072)})).rejects.toThrow('INVALID_REQUEST');await expect(journal.begin({text:'private',modelRevision:'best'},'bad-id')).rejects.toThrow('INVALID_REQUEST');const id=crypto.randomUUID();await journal.begin({text:'original',modelRevision:'best'},id);await expect(journal.begin({text:'replacement',modelRevision:'best'},id)).rejects.toThrow('DUPLICATE_REQUEST');await expect(journal.finish('missing',{execution:'succeeded',semantic:'unverified',elapsedMs:1,confidence:null},{})).rejects.toThrow('REQUEST_NOT_FOUND');await expect(journal.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:1,confidence:null},'x'.repeat(262144))).rejects.toThrow('INVALID_REQUEST');});
 it('rejects exhausted live capacity but can expire a legacy pending row without a stored lease field',async()=>{const{journal,rows,tick}=fixture();const id=await journal.begin({text:'legacy',modelRevision:'best'});tick(1);const live=await journal.begin({text:'live',modelRevision:'best'});await expect(journal.begin({text:'too much',modelRevision:'best'})).rejects.toThrow('JOURNAL_CAPACITY');delete rows.get(id)!.pendingUntil;tick(999);await journal.begin({text:'after expired legacy lease',modelRevision:'best'});expect(rows.has(id)).toBe(false);expect(rows.has(live)).toBe(true);});
 it('keeps positive user assessments separate and enforces feedback bounds',async()=>{const{journal}=fixture();const id=await journal.begin({text:'test',modelRevision:'best'});await journal.finish(id,{execution:'succeeded',semantic:'unverified',elapsedMs:1,confidence:null},{});
 // @ts-expect-error Runtime validation of an invalid UI assessment.
 await expect(journal.annotate(id,'authoritative')).rejects.toThrow('INVALID_FEEDBACK');
 for(let i=0;i<100;i++)await journal.annotate(id,'correct');await expect(journal.annotate(id,'correct')).rejects.toThrow('FEEDBACK_LIMIT');const metrics=summariseDeviceOutcomes([{execution:'succeeded',semantic:'correct',elapsedMs:1,confidence:null,goldSource:'user'}]);expect(metrics.userCorrect).toBe(1);expect(metrics.correct).toBe(0);});
});
it('preserves private resolver provenance and rejects malformed provenance before eviction',async()=>{
 const{journal,rows}=fixture();const legacy=await journal.begin({text:'legacy synthetic',modelRevision:'old'});const resolver={modelId:'best',manifestSha256:'a'.repeat(64),protocol:'semantic-query-scorer.v2'};const id=await journal.begin({text:'new synthetic',modelRevision:'new',resolver});expect((await journal.exportPrivate()).find(r=>r.id===id)?.request.resolver).toEqual(resolver);expect((await journal.exportPrivate()).find(r=>r.id===legacy)?.request).not.toHaveProperty('resolver');
 for(const invalid of [null,[],{...resolver,extra:true},{modelId:'best',manifestSha256:'a'.repeat(64)},{...resolver,modelId:1},{...resolver,modelId:'bad/name'},{...resolver,manifestSha256:1},{...resolver,manifestSha256:'A'.repeat(64)},{...resolver,protocol:1},{...resolver,protocol:'bad/protocol'}])await expect(journal.begin({text:'invalid synthetic',modelRevision:'new',resolver:invalid} as never)).rejects.toThrow('INVALID_REQUEST');expect(rows.size).toBe(2);expect(JSON.stringify([...rows.values()])).not.toContain(resolver.manifestSha256);expect(await journal.summary()).not.toHaveProperty('resolver');
});
