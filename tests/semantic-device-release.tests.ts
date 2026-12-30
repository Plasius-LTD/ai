import { afterEach, describe, expect, it, vi } from 'vitest';
import * as fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import {PORTABLE_RUNTIME,PORTABLE_INPUTS,PORTABLE_ROPE_FREQUENCIES} from '../experiments/semantic-intent/device/portable-profile.mjs';
import { validateDeviceAssetManifest } from '../experiments/semantic-intent/device/assets.js';
const modulePath=process.cwd()+'/experiments/semantic-intent/device/stage-release.mjs';
const CHECKPOINT='c5e732ccb7171fb597dc7db1a1e89039af4407d1d0270ebb7e3b1dde69821950';
const runtime=PORTABLE_RUNTIME;
const hash=(bytes:Uint8Array|string)=>createHash('sha256').update(bytes).digest('hex');
const temporary:string[]=[];afterEach(async()=>{for(const name of temporary.splice(0))await fs.rm(name,{recursive:true,force:true});});
async function fixture(large=false){const root=await fs.mkdtemp(path.join(os.tmpdir(),'device-release-'));temporary.push(root);const input=path.join(root,'export');await fs.mkdir(input);const profile={version:2,checkpointSha256:CHECKPOINT,baseSha256:'ddffab9cbc7bf6dde941c6724841eeca8981fcfa81ca20ff8efff1396326d153',runtime:{id:String(runtime.id),version:String(runtime.version),protocol:String(runtime.protocol)},graph:'scorer.onnx',weights:'weights.bin',tokenizer:'tokenizer.json',tokenizerConfig:'tokenizer_config.json',maxTokens:4096,maxQueries:256,vocabSize:151936,profile:'literal-mentions',precision:'float32-dequantized-merged',parity:'unverified',confidence:null,inputs:[...PORTABLE_INPUTS] as string[],outputs:['scores'],headDimension:64,ropeTheta:1000000,ropeInverseFrequencies:[...PORTABLE_ROPE_FREQUENCIES],scoreLayout:'queries-column',qualifications:{exportOnly:true,inference:false,physicalDevice:false,calibrated:false}};
 const files:Record<string,Buffer>={'scorer.onnx':Buffer.from('synthetic graph, not an executable model'),'weights.bin':Buffer.alloc(large?16*1024**2+19:23,7),'tokenizer.json':Buffer.from('{"synthetic":true}'),'tokenizer_config.json':Buffer.from('{}'),'profile.json':Buffer.from(JSON.stringify(profile))};
 for(const[name,data]of Object.entries(files))await fs.writeFile(path.join(input,name),data);
 const receipt={version:1,checkpointSha256:CHECKPOINT,actualForwards:0,files:Object.entries(files).map(([name,data])=>({name,bytes:data.length,sha256:hash(data)}))};const receiptBytes=JSON.stringify(receipt);await fs.writeFile(path.join(input,'export-receipt.json'),receiptBytes);return{root,input,output:path.join(root,'release'),files,profile,receipt,receiptSha256:hash(receiptBytes)};}
async function repin(f:Awaited<ReturnType<typeof fixture>>){const data=JSON.stringify(f.receipt);await fs.writeFile(path.join(f.input,'export-receipt.json'),data);f.receiptSha256=hash(data);}
async function rewriteProfile(f:Awaited<ReturnType<typeof fixture>>){const data=JSON.stringify(f.profile);await fs.writeFile(path.join(f.input,'profile.json'),data);Object.assign(f.receipt.files.find(r=>r.name==='profile.json')!,{bytes:Buffer.byteLength(data),sha256:hash(data)});await repin(f);}
describe('trusted export release staging (synthetic fixtures only)',()=>{
 it('streams a file larger than one chunk, verifies all identities, and emits compatible immutable manifests',async()=>{
  const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);const f=await fixture(true);const before=await fs.readFile(path.join(f.input,'export-receipt.json'));
  const result=await stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output});const manifestBytes=await fs.readFile(path.join(f.output,'manifest.json'));const{manifest}=await validateDeviceAssetManifest(new Uint8Array(manifestBytes),{sha256:result.manifestSha256,runtime});
  expect(manifest.files).toHaveLength(5);expect(manifest.chunks.filter(c=>c.file==='weights.bin')).toHaveLength(2);const server=JSON.parse(await fs.readFile(path.join(f.output,'serverfiles.json'),'utf8'));
  for(const logical of manifest.files){const pieces=[];for(const chunk of manifest.chunks.filter(c=>c.file===logical.name)){expect(chunk.bytes).toBeLessThanOrEqual(16*1024**2);const data=await fs.readFile(path.join(f.output,chunk.name));expect(hash(data)).toBe(chunk.sha256);expect(server.files[chunk.name]).toEqual({bytes:data.length,sha256:hash(data)});pieces.push(data);}// Native byte comparison checks every byte without Vitest walking 16 million indices.
   expect(Buffer.compare(Buffer.concat(pieces),f.files[logical.name])).toBe(0);}
  expect(server.files['manifest.json']).toEqual({bytes:manifestBytes.length,sha256:result.manifestSha256});expect(server.files['release-receipt.json']).toBeUndefined();expect(server.files['export-receipt.json']).toBeUndefined();
  const receipt=JSON.parse(await fs.readFile(path.join(f.output,'release-receipt.json'),'utf8'));expect(receipt).toMatchObject({checkpointSha256:CHECKPOINT,exportReceiptSha256:f.receiptSha256,manifestSha256:result.manifestSha256,qualified:false,actualForwards:0});expect(receipt.qualifications).toEqual({parity:false,inference:false,physicalDevice:false,calibrated:false});expect(await fs.readFile(path.join(f.input,'export-receipt.json'))).toEqual(before);
  await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();expect(await fs.readFile(path.join(f.output,'manifest.json'))).toEqual(manifestBytes);
 });
 it('rejects an unpinned receipt and byte corruption without a published release',async()=>{const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);const f=await fixture();await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:'0'.repeat(64),outputDirectory:f.output})).rejects.toThrow();await expect(fs.stat(path.join(f.output,'manifest.json'))).rejects.toThrow();await fs.writeFile(path.join(f.input,'weights.bin'),Buffer.alloc(23,8));await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();await expect(fs.stat(path.join(f.output,'manifest.json'))).rejects.toThrow();});
 it('rejects unsafe/duplicate entries, invalid lengths and unsupported checkpoint/runtime/token profiles',async()=>{const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);
  for(const mutate of [(f:Awaited<ReturnType<typeof fixture>>)=>{f.receipt.files[0].name='../secret';},f=>{f.receipt.files[1].name=f.receipt.files[0].name;},f=>{f.receipt.files[0].bytes=0;},f=>{f.receipt.actualForwards=1;} ] as ((f:Awaited<ReturnType<typeof fixture>>)=>void)[]){const f=await fixture();mutate(f);await repin(f);await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();}
  for(const mutate of [(f:Awaited<ReturnType<typeof fixture>>)=>{f.profile.maxTokens=1024;},f=>{f.profile.checkpointSha256='0'.repeat(64);},f=>{f.profile.runtime.version='0';},f=>{f.profile.qualifications.calibrated=true;}] as ((f:Awaited<ReturnType<typeof fixture>>)=>void)[]){const f=await fixture();mutate(f);await rewriteProfile(f);await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();}
 });
 it('refuses symlink inputs, aborted jobs and output within the frozen export',async()=>{const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);const f=await fixture();const data=path.join(f.root,'outside');await fs.rename(path.join(f.input,'weights.bin'),data);await fs.symlink(data,path.join(f.input,'weights.bin'));await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();const c=new AbortController();c.abort();await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output,signal:c.signal})).rejects.toThrow();await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:path.join(f.input,'nested')})).rejects.toThrow();});
 it('validates CLI fields and job limits without creating output',async()=>{
  const{stageReleaseCommand,stageDeviceRelease}=await import(/* @vite-ignore */modulePath);const f=await fixture();
  for(const args of [[],['--export-dir'],['--export-dir','x','--export-dir','y'],['--receipt-sha','A'.repeat(64)]])await expect(stageReleaseCommand(args)).rejects.toThrow();
  await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output,timeoutMs:0})).rejects.toThrow();await expect(fs.stat(f.output)).rejects.toThrow();
  await fs.mkdir(f.output);await fs.writeFile(path.join(f.output,'prior'),'preserved');await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow(/exists/);expect(await fs.readFile(path.join(f.output,'prior'),'utf8')).toBe('preserved');
 });
 it('CLI prints copyable metadata with qualification false and fails closed on invalid arguments',async()=>{const f=await fixture();const run=promisify(execFile);const result=await run(process.execPath,[modulePath,'--export-dir',f.input,'--receipt-sha',f.receiptSha256,'--output-dir',f.output]);expect(JSON.parse(result.stdout)).toMatchObject({qualified:false,manifestSha256:expect.stringMatching(/^[a-f0-9]{64}$/),totalBytes:expect.any(Number)});await expect(run(process.execPath,[modulePath,'--unknown','x'])).rejects.toThrow();});
});

describe('release guard failure paths',()=>{
 it('rejects an empty regular file, wrong profile digest, inconsistent stat and aggregate byte budgets',async()=>{const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);
  const empty=await fixture();await fs.writeFile(path.join(empty.input,'weights.bin'),'');await expect(stageDeviceRelease({exportDirectory:empty.input,receiptSha256:empty.receiptSha256,outputDirectory:empty.output})).rejects.toThrow();
  const wrongProfile=await fixture();wrongProfile.receipt.files.find(f=>f.name==='profile.json')!.sha256='0'.repeat(64);await repin(wrongProfile);await expect(stageDeviceRelease({exportDirectory:wrongProfile.input,receiptSha256:wrongProfile.receiptSha256,outputDirectory:wrongProfile.output})).rejects.toThrow();
  const wrongStat=await fixture();wrongStat.receipt.files.find(f=>f.name==='weights.bin')!.bytes++;await repin(wrongStat);await expect(stageDeviceRelease({exportDirectory:wrongStat.input,receiptSha256:wrongStat.receiptSha256,outputDirectory:wrongStat.output})).rejects.toThrow();
  const budget=await fixture();budget.receipt.files[0].bytes=2*1024**3+1;budget.receipt.files[1].bytes=2*1024**3+1;await repin(budget);await expect(stageDeviceRelease({exportDirectory:budget.input,receiptSha256:budget.receiptSha256,outputDirectory:budget.output})).rejects.toThrow();
 });
 it('rejects non-directory and symlink export roots plus elapsed job deadlines',async()=>{const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);const f=await fixture();for(const exportDirectory of [path.join(f.input,'weights.bin'),path.join(f.root,'alias')]){if(exportDirectory.endsWith('alias'))await fs.symlink(f.input,exportDirectory);await expect(stageDeviceRelease({exportDirectory,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();}
  let calls=0;const spy=vi.spyOn(performance,'now').mockImplementation(()=>calls++?10:0);try{await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output,timeoutMs:1})).rejects.toThrow('deadline');}finally{spy.mockRestore();}
 });
});

describe('concurrent source mutation is never a completed release',()=>{
 it('rejects metadata that grows after its regular-file size check',async()=>{const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);const f=await fixture();const{createRequire,syncBuiltinESMExports}=await import('node:module');const mutable=createRequire(import.meta.url)('node:fs/promises');const original=mutable.open.bind(mutable);let changed=false;const spy=vi.spyOn(mutable,'open').mockImplementation(async(...args:unknown[])=>{const handle=await original(...args);if(String(args[0])===path.join(f.input,'export-receipt.json')&&!changed){changed=true;const read=handle.readFile.bind(handle);vi.spyOn(handle,'readFile').mockImplementation(async()=>{await fs.appendFile(String(args[0]),' '.repeat(65537));return read();});}return handle;});syncBuiltinESMExports();try{await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();await expect(fs.stat(path.join(f.output,'manifest.json'))).rejects.toThrow();}finally{spy.mockRestore();syncBuiltinESMExports();}});
 it('rejects size changes or premature EOF after preflight without blessing partial chunks',async()=>{const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);const{createRequire,syncBuiltinESMExports}=await import('node:module');const mutable=createRequire(import.meta.url)('node:fs/promises');const original=mutable.open.bind(mutable);
  for(const shrink of [false,true]){const f=await fixture();let opens=0;const spy=vi.spyOn(mutable,'open').mockImplementation(async(...args:unknown[])=>{const handle=await original(...args);if(String(args[0])===path.join(f.input,'weights.bin')&&++opens===2){if(!shrink)await fs.appendFile(String(args[0]),'mutation');else{const stat=handle.stat.bind(handle);let reads=0;vi.spyOn(handle,'stat').mockImplementation(async()=>{const result=await stat();if(++reads===1)await fs.truncate(String(args[0]),0);return result;});}}return handle;});syncBuiltinESMExports();try{await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();await expect(fs.stat(path.join(f.output,'manifest.json'))).rejects.toThrow();}finally{spy.mockRestore();syncBuiltinESMExports();}}
 });
 it('rejects changed receipt bytes at the final identity fence, even when all logical files match',async()=>{const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);const f=await fixture();const{createRequire,syncBuiltinESMExports}=await import('node:module');const mutable=createRequire(import.meta.url)('node:fs/promises');const write=mutable.writeFile.bind(mutable);let changed=false;const spy=vi.spyOn(mutable,'writeFile').mockImplementation(async(...args:unknown[])=>{await write(...args);if(!changed&&String(args[0]).startsWith(f.output)&&String(args[0]).endsWith('.bin')){changed=true;await fs.appendFile(path.join(f.input,'export-receipt.json'),' ');}});syncBuiltinESMExports();try{await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();expect(changed).toBe(true);await expect(fs.stat(path.join(f.output,'manifest.json'))).rejects.toThrow();}finally{spy.mockRestore();syncBuiltinESMExports();}});
});

describe('portable v2 graph staging contract',()=>{
 it('rejects legacy profile/protocol and invalid geometry or output layout before creating release files',async()=>{
  const{stageDeviceRelease}=await import(/* @vite-ignore */modulePath);
  const mutations:Array<(f:Awaited<ReturnType<typeof fixture>>)=>void>=[
   f=>{f.profile.version=1;f.profile.runtime.protocol='semantic-query-scorer.v1';f.profile.inputs=['tokens','query_positions'];},
   f=>{f.profile.runtime.protocol='semantic-query-scorer.v1';},
   f=>{f.profile.inputs=['tokens','query_positions'];},
   f=>{f.profile.inputs=['tokens','query_positions','rope_cos','token_positions','rope_sin'];},
   f=>{f.profile.headDimension=32;},f=>{f.profile.ropeTheta=10000;},
   f=>{f.profile.ropeInverseFrequencies.pop();},f=>{f.profile.ropeInverseFrequencies[0]=0.5;},
   f=>{f.profile.ropeInverseFrequencies[1]=1;},f=>{f.profile.ropeInverseFrequencies[1]=2;},
   f=>{f.profile.ropeInverseFrequencies[1]=0;},f=>{f.profile.ropeInverseFrequencies[1]=Number.NaN;},
   f=>{f.profile.ropeInverseFrequencies[1]=0.123456789;},f=>{f.profile.scoreLayout='queries-flat';},
  ];
  for(const mutate of mutations){const f=await fixture();mutate(f);await rewriteProfile(f);await expect(stageDeviceRelease({exportDirectory:f.input,receiptSha256:f.receiptSha256,outputDirectory:f.output})).rejects.toThrow();await expect(fs.stat(f.output)).rejects.toThrow();}
 });
});
