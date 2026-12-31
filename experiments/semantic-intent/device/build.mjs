/** CPU-only local bundling. Never exports weights or starts inference. */
import { build } from 'esbuild';
import { createHash, randomUUID } from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import * as fs from 'node:fs/promises';
const here=path.dirname(fileURLToPath(import.meta.url));
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
export async function buildDevice(options={}) {
 const source=options.sourceDirectory??here;
 const outdir=path.resolve(options.outdir??path.join(here,'../../../output/device-analyst'));
 try {await fs.lstat(outdir);throw Error('Build output already exists; preserve the previous epoch.');}catch(error){if(error.code!=='ENOENT')throw error;}
 const staging=outdir+'.building-'+randomUUID();await fs.mkdir(staging,{recursive:true});
 try {
  const settings={bundle:true,format:'esm',platform:'browser',target:'es2022',splitting:true,outdir:staging,entryNames:'[name]',chunkNames:'chunks/[name]-[hash]',logLevel:'silent'};
  await build({...settings,stdin:{contents:"import {startDevicePage} from './page.ts'; import {createController} from './controller.ts'; void startDevicePage(()=>createController());",resolveDir:source,sourcefile:'page-entry.ts'},outExtension:{'.js':'.js'}});
  // stdin outputs stdin.js; give the explicit HTML entry a stable filename.
  await fs.rename(path.join(staging,'stdin.js'),path.join(staging,'page.js'));
  const candidate=options.includeJsepCandidate===true&&!options.sourceDirectory;
  await build({...settings,entryPoints:{worker:path.join(source,'worker.ts'),...(options.sourceDirectory?{}:{qualification:path.join(source,'qualification.ts'),profiling:path.join(source,'profiling.ts'),...(candidate?{'jsep-candidate':path.join(source,'jsep-candidate.ts')}:{})})}});
  await fs.copyFile(path.join(source,'index.html'),path.join(staging,'index.html'));
  const require=createRequire(import.meta.url);
  const ort=options.ortDirectory??path.dirname(require.resolve('onnxruntime-web'));
  const runtimeFiles=(await fs.readdir(ort)).filter(name=>/^ort-wasm-simd-threaded\.(?:asyncify|jsep)\.(?:wasm|mjs)$/.test(name)&&(candidate||name.includes('.asyncify.')));
  if(runtimeFiles.length!==(candidate?4:2))throw Error('Local runtime assets unavailable');
  for(const name of runtimeFiles)await fs.copyFile(path.join(ort,name),path.join(staging,name));
  const files={};let total=0;
  async function visit(directory,prefix='') {for(const entry of await fs.readdir(directory,{withFileTypes:true})){const name=prefix+entry.name;if(entry.isDirectory())await visit(path.join(directory,entry.name),name+'/');else{if(!entry.isFile()||!/^[-a-zA-Z0-9_./]+$/.test(name))throw Error('Invalid build output');const bytes=await fs.readFile(path.join(directory,entry.name));if(bytes.length>128*1024**2)throw Error('Static asset too large');total+=bytes.length;if(total>512*1024**2)throw Error('Static build too large');files[name]={bytes:bytes.length,sha256:digest(bytes)};}}}
  await visit(staging);
  const workerSource=path.join(here,'service-worker.ts');
  const version=digest(Buffer.from(JSON.stringify(files)+(await fs.readFile(workerSource,'utf8')))).slice(0,24);
  const plan={cacheName:'device-static-v1-'+version,assets:Object.entries(files).map(([name,entry])=>({path:name,...entry}))};
  await build({...settings,stdin:{contents:`import {installDeviceStaticWorker} from ${JSON.stringify(workerSource)};installDeviceStaticWorker(self,${JSON.stringify(plan)});`,resolveDir:source,sourcefile:'service-worker-entry.ts'}});
  await fs.rename(path.join(staging,'stdin.js'),path.join(staging,'service-worker.js'));
  const serviceWorker=await fs.readFile(path.join(staging,'service-worker.js'));files['service-worker.js']={bytes:serviceWorker.length,sha256:digest(serviceWorker)};
  if(Object.keys(files).length>256)throw Error('Too many static assets');
  const html=await fs.readFile(path.join(staging,'index.html'),'utf8');
  const styleHashes=[...html.matchAll(/<style>([\s\S]*?)<\/style>/g)].map(match=>createHash('sha256').update(match[1]).digest('base64'));
  const manifest={version:1,files,styleHashes};await fs.writeFile(path.join(staging,'static-manifest.json'),JSON.stringify(manifest,null,2),{flag:'wx'});
  await fs.rename(staging,outdir);return manifest;
 }catch(error){await fs.rm(staging,{recursive:true,force:true});throw error;}
}
export function buildDeviceOptions(args=process.argv.slice(2)){if(!args.length)return{};if((args.length!==2&&!(args.length===3&&args[2]==='--jsep-candidate'))||args[0]!=='--output-dir'||!args[1]||args[1].startsWith('--'))throw Error('Use --output-dir with a fresh directory and optional --jsep-candidate.');return{outdir:args[1],...(args.length===3?{includeJsepCandidate:true}:{})};}
if(process.argv[1]&&pathToFileURL(path.resolve(process.argv[1])).href===import.meta.url){Promise.resolve().then(()=>buildDevice(buildDeviceOptions())).then(()=>console.log('Local diagnostic build complete. No model was exported or executed.')).catch(()=>{console.error('Diagnostic build failed; no output was published.');process.exitCode=1;});}
