/** Forward-free, bounded streaming of a trusted export into an immutable browser release. */
import * as fs from 'node:fs/promises';
import { constants } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import {PORTABLE_RUNTIME,PORTABLE_INPUTS,isPortableGeometry} from './portable-profile.mjs';
export const DEVICE_RELEASE_CHECKPOINT='c5e732ccb7171fb597dc7db1a1e89039af4407d1d0270ebb7e3b1dde69821950';
const BASE='ddffab9cbc7bf6dde941c6724841eeca8981fcfa81ca20ff8efff1396326d153';
const RUNTIME=PORTABLE_RUNTIME;
const CHUNK_BYTES=16*1024**2;const TOTAL_BYTES=4*1024**3;
const FILES=Object.freeze({'scorer.onnx':'graph','weights.bin':'weights','tokenizer.json':'tokenizer','tokenizer_config.json':'profile','profile.json':'profile'});
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const invalid=()=>{throw Error('Invalid or incompatible trusted export');};
const closed=(value,keys)=>value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===keys.length&&keys.every(k=>Object.hasOwn(value,k));
async function regular(file,maxBytes){
 const handle=await fs.open(file,constants.O_RDONLY|constants.O_NOFOLLOW|constants.O_NONBLOCK);
 try{const stat=await handle.stat();if(!stat.isFile()||!Number.isSafeInteger(stat.size)||stat.size<1||stat.size>maxBytes)invalid();return{handle,stat};}catch(error){await handle.close();throw error;}
}
async function smallFile(file,maxBytes){const{handle}=await regular(file,maxBytes);try{const bytes=await handle.readFile();if(bytes.length>maxBytes)invalid();return bytes;}finally{await handle.close();}}
function profileValid(p){
 if(!p||p.version!==2||p.checkpointSha256!==DEVICE_RELEASE_CHECKPOINT||p.baseSha256!==BASE||!closed(p.runtime,['id','version','protocol'])||Object.entries(RUNTIME).some(([k,v])=>p.runtime[k]!==v)||p.graph!=='scorer.onnx'||p.weights!=='weights.bin'||p.tokenizer!=='tokenizer.json'||p.tokenizerConfig!=='tokenizer_config.json'||p.maxTokens!==4096||p.maxQueries!==256||p.vocabSize!==151936||p.profile!=='literal-mentions'||p.precision!=='float32-dequantized-merged'||p.parity!=='unverified'||p.confidence!==null||JSON.stringify(p.inputs)!==JSON.stringify(PORTABLE_INPUTS)||JSON.stringify(p.outputs)!=='["scores"]'||!isPortableGeometry(p)||!closed(p.qualifications,['exportOnly','inference','physicalDevice','calibrated'])||p.qualifications.exportOnly!==true||p.qualifications.inference!==false||p.qualifications.physicalDevice!==false||p.qualifications.calibrated!==false)invalid();
}
export async function stageDeviceRelease(options){
 if(!options||typeof options.exportDirectory!=='string'||!options.exportDirectory||typeof options.outputDirectory!=='string'||!options.outputDirectory||!/^[a-f0-9]{64}$/.test(options.receiptSha256??''))invalid();
 const timeout=options.timeoutMs??1_800_000;if(!Number.isSafeInteger(timeout)||timeout<1||timeout>3_600_000)invalid();const end=performance.now()+timeout;
 const check=()=>{options.signal?.throwIfAborted();if(performance.now()>=end)throw Error('Release staging deadline exceeded');};check();
 const input=path.resolve(options.exportDirectory);const inputStat=await fs.lstat(input);if(!inputStat.isDirectory()||inputStat.isSymbolicLink())invalid();const inputReal=await fs.realpath(input);
 const output=path.resolve(options.outputDirectory);const parentReal=await fs.realpath(path.dirname(output));const resolvedOutput=path.join(parentReal,path.basename(output));if(resolvedOutput===inputReal||resolvedOutput.startsWith(inputReal+path.sep))invalid();
 try{await fs.lstat(output);throw Error('Output already exists; preserve prior release epochs');}catch(error){if(error.code!=='ENOENT')throw error;}
 const receiptBytes=await smallFile(path.join(input,'export-receipt.json'),65536);check();if(hash(receiptBytes)!==options.receiptSha256)invalid();const receipt=JSON.parse(receiptBytes.toString('utf8'));
 if(!closed(receipt,['version','checkpointSha256','actualForwards','files'])||receipt.version!==1||receipt.checkpointSha256!==DEVICE_RELEASE_CHECKPOINT||receipt.actualForwards!==0||!Array.isArray(receipt.files)||receipt.files.length!==5)invalid();
 const entries=new Map();let totalBytes=0;
 for(const entry of receipt.files){if(!closed(entry,['name','bytes','sha256'])||!Object.hasOwn(FILES,entry.name)||entries.has(entry.name)||!Number.isSafeInteger(entry.bytes)||entry.bytes<1||entry.bytes>TOTAL_BYTES||!/^[a-f0-9]{64}$/.test(entry.sha256))invalid();entries.set(entry.name,Object.freeze({...entry}));totalBytes+=entry.bytes;}
 if(totalBytes>TOTAL_BYTES)invalid();
 const profileBytes=await smallFile(path.join(input,'profile.json'),65536);const profileEntry=entries.get('profile.json');if(profileBytes.length!==profileEntry.bytes||hash(profileBytes)!==profileEntry.sha256)invalid();profileValid(JSON.parse(profileBytes.toString('utf8')));
 // Reject special files and symlinks before reserving output, then recheck each opened inode while streaming.
 for(const entry of entries.values()){const{handle,stat}=await regular(path.join(input,entry.name),TOTAL_BYTES);await handle.close();if(stat.size!==entry.bytes)invalid();}
 check();await fs.mkdir(output,{mode:0o700});
 // A failed job deliberately leaves its own unblessed partial directory; no previous output is removed.
 const chunks=[];const serverFiles={};const buffer=Buffer.alloc(CHUNK_BYTES);
 for(const name of Object.keys(FILES)){
  check();const expected=entries.get(name);const filePath=path.join(input,name);const{handle,stat}=await regular(filePath,TOTAL_BYTES);const whole=createHash('sha256');let offset=0;
  try{
   if(stat.size!==expected.bytes)invalid();
   while(offset<expected.bytes){check();const{bytesRead}=await handle.read(buffer,0,Math.min(CHUNK_BYTES,expected.bytes-offset),offset);check();if(bytesRead===0||chunks.length>=4096)invalid();const bytes=buffer.subarray(0,bytesRead);whole.update(bytes);const sha256=hash(bytes);const chunkName=`chunk-${String(chunks.length).padStart(5,'0')}.bin`;await fs.writeFile(path.join(output,chunkName),bytes,{flag:'wx',mode:0o600});check();chunks.push({name:chunkName,file:name,offset,bytes:bytesRead,sha256});serverFiles[chunkName]={bytes:bytesRead,sha256};offset+=bytesRead;}
   const finalStat=await handle.stat();const pathStat=await fs.lstat(filePath);if(whole.digest('hex')!==expected.sha256||offset!==expected.bytes||finalStat.size!==stat.size||finalStat.mtimeMs!==stat.mtimeMs||finalStat.ctimeMs!==stat.ctimeMs||pathStat.isSymbolicLink()||pathStat.ino!==stat.ino||pathStat.dev!==stat.dev)invalid();
  }finally{await handle.close();}
 }
 // Recheck pinned receipt/profile identities; no metadata is published for a changed export.
 if(hash(await smallFile(path.join(input,'export-receipt.json'),65536))!==options.receiptSha256||hash(await smallFile(path.join(input,'profile.json'),65536))!==profileEntry.sha256)invalid();check();
 const manifest={version:1,modelId:'device-analyst-query-scorer',revision:DEVICE_RELEASE_CHECKPOINT,runtime:RUNTIME,totalBytes,files:Object.keys(FILES).map(name=>({...entries.get(name),kind:FILES[name]})),chunks};
 const manifestBytes=Buffer.from(JSON.stringify(manifest,null,2)+'\n');if(manifestBytes.length>1024**2)invalid();const manifestSha256=hash(manifestBytes);serverFiles['manifest.json']={bytes:manifestBytes.length,sha256:manifestSha256};
 const release={version:1,checkpointSha256:DEVICE_RELEASE_CHECKPOINT,exportReceiptSha256:options.receiptSha256,manifestSha256,totalBytes,actualForwards:0,qualified:false,qualifications:{parity:false,inference:false,physicalDevice:false,calibrated:false}};
 const write=async(name,bytes)=>{check();await fs.writeFile(path.join(output,name),bytes,{flag:'wx',mode:0o600});check();};
 await write('serverfiles.json',JSON.stringify({version:1,files:serverFiles},null,2)+'\n');await write('release-receipt.json',JSON.stringify(release,null,2)+'\n');
 // The manifest is the final completion publication; metadata alone is never a model-ready cache marker.
 await write('manifest.pending',manifestBytes);check();await fs.rename(path.join(output,'manifest.pending'),path.join(output,'manifest.json'));
 // Successful atomic publication is the commit point; no fallible work follows it.
 return{manifestSha256,totalBytes,modelId:manifest.modelId,revision:manifest.revision,qualified:false};
}
export async function stageReleaseCommand(args=process.argv.slice(2)){
 const keys=new Set(['--export-dir','--receipt-sha','--output-dir']);const values={};for(let i=0;i<args.length;i++){const key=args[i];if(!keys.has(key)||Object.hasOwn(values,key)||!args[i+1]||args[i+1].startsWith('--'))invalid();values[key]=args[++i];}
 return stageDeviceRelease({exportDirectory:values['--export-dir'],receiptSha256:values['--receipt-sha'],outputDirectory:values['--output-dir']});
}
if(process.argv[1]&&pathToFileURL(path.resolve(process.argv[1])).href===import.meta.url){stageReleaseCommand().then(value=>console.log(JSON.stringify(value))).catch(()=>{console.error('Release staging failed; no ready or qualified release was granted. Preserve any partial output and use a new output directory.');process.exitCode=1;});}
