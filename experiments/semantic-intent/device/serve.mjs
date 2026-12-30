/** Static local diagnostic only: no uploads, inference endpoints or access logs. */
import http from 'node:http';
import https from 'node:https';
import { createHash } from 'node:crypto';
import { constants } from 'node:fs';
import * as fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url));
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.wasm':'application/wasm','.json':'application/json','.css':'text/css; charset=utf-8'};
export async function createDeviceServer(options={}){
 const host=options.host??'127.0.0.1';const loopback=host==='127.0.0.1'||host==='::1';
 if(!loopback&&(!options.allowLan||!options.certPath||!options.keyPath))throw Error('LAN requires explicit HTTPS certificate and key');
 if(Boolean(options.certPath)!==Boolean(options.keyPath))throw Error('Both TLS paths are required');
 const root=await fs.realpath(options.directory??path.join(here,'../../../output/device-analyst'));
 const manifestBytes=await fs.readFile(path.join(root,'static-manifest.json'));if(manifestBytes.length>65536)throw Error('Invalid static manifest');
 const manifest=JSON.parse(manifestBytes.toString());
 if(manifest.version!==1||!manifest.files||typeof manifest.files!=='object'||Array.isArray(manifest.files)||!Array.isArray(manifest.styleHashes)||manifest.styleHashes.some(s=>typeof s!=='string'||!/^[a-zA-Z0-9+/]{43}=$/.test(s)))throw Error('Invalid static manifest');
 const names=Object.keys(manifest.files);if(!names.includes('index.html')||names.length>256||!names.length)throw Error('Invalid static manifest');
 for(const name of names){const entry=manifest.files[name];if(!/^[a-zA-Z0-9_-][a-zA-Z0-9_./-]*$/.test(name)||name.split('/').some(p=>!p||p==='.'||p==='..')||!mime[path.extname(name)]||!Number.isSafeInteger(entry.bytes)||entry.bytes<0||entry.bytes>128*1024**2||!/^[a-f0-9]{64}$/.test(entry.sha256))throw Error('Invalid static asset');}
 let modelRoot;let modelFiles={};
 if(options.modelDirectory){
  modelRoot=await fs.realpath(options.modelDirectory);const planBytes=await fs.readFile(path.join(modelRoot,'serverfiles.json'));if(planBytes.length>1024**2)throw Error('Invalid model file plan');const plan=JSON.parse(planBytes.toString());
  if(Object.keys(plan).length!==2||plan.version!==1||!plan.files||typeof plan.files!=='object'||Array.isArray(plan.files)||!Object.hasOwn(plan.files,'manifest.json')||Object.keys(plan.files).length>4097)throw Error('Invalid model file plan');let total=0;
  for(const[name,entry]of Object.entries(plan.files)){if(!/^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}\.(?:json|bin|onnx)$/.test(name)||name==='serverfiles.json'||!entry||Object.keys(entry).length!==2||!Number.isSafeInteger(entry.bytes)||entry.bytes<1||entry.bytes>(name==='manifest.json'?1024**2:16*1024**2)||!/^[a-f0-9]{64}$/.test(entry.sha256))throw Error('Invalid model file entry');total+=entry.bytes;}
  if(total>4*1024**3+1024**2)throw Error('Model release too large');modelFiles=plan.files;
 }
 const csp=`default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' ${manifest.styleHashes.map(h=>`'sha256-${h}'`).join(' ')}; connect-src 'self' https:; worker-src 'self' blob:; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`;
 const handler=async(req,res)=>{
  res.setHeader('Cache-Control','no-store');res.setHeader('X-Content-Type-Options','nosniff');res.setHeader('Referrer-Policy','no-referrer');res.setHeader('Content-Security-Policy',csp);res.setHeader('Cross-Origin-Opener-Policy','same-origin');res.setHeader('Cross-Origin-Embedder-Policy','require-corp');res.setHeader('Cross-Origin-Resource-Policy','same-origin');res.setHeader('Permissions-Policy','camera=(), microphone=(), geolocation=(), payment=()');
  try{
   // Prevent DNS rebinding to a loopback HTTP listener. LAN still requires TLS.
   const authority=req.headers.host??'';if(loopback&&!/^(?:127\.0\.0\.1|localhost|\[::1\])(?::[0-9]+)?$/.test(authority)){res.writeHead(403).end();return;}
   if(req.method!=='GET'&&req.method!=='HEAD'){res.setHeader('Allow','GET, HEAD');res.writeHead(405).end();return;}
   if(!/^\/[a-zA-Z0-9_./-]*$/.test(req.url??'')||(req.url??'').split('/').includes('..')){res.writeHead(404).end();return;}
   const modelRequest=req.url.startsWith('/model/');const name=req.url==='/'?'index.html':req.url.slice(modelRequest?7:1);const files=modelRequest?modelFiles:manifest.files;const directory=modelRequest?modelRoot:root;const expected=Object.hasOwn(files,name)?files[name]:null;if(!expected||!directory){res.writeHead(404).end();return;}
   const absolute=path.join(directory,name);if(!(await fs.realpath(absolute)).startsWith(directory+path.sep)){res.writeHead(404).end();return;}
   const file=await fs.open(absolute,constants.O_RDONLY|constants.O_NOFOLLOW);let bytes;
   try{const stat=await file.stat();if(!stat.isFile()||stat.size!==expected.bytes){res.writeHead(503).end();return;}bytes=await file.readFile();}finally{await file.close();}
   if(bytes.length!==expected.bytes||hash(bytes)!==expected.sha256){res.writeHead(503).end();return;}
   let start=0,end=bytes.length-1;const range=req.headers.range;
   if(range){const match=/^bytes=(\d+)-(\d*)$/.exec(range);if(!match){res.writeHead(416,{'Content-Range':`bytes */${bytes.length}`}).end();return;}start=Number(match[1]);end=match[2]?Number(match[2]):Math.min(bytes.length-1,start+8*1024**2-1);if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start>end||end>=bytes.length||end-start+1>8*1024**2){res.writeHead(416,{'Content-Range':`bytes */${bytes.length}`}).end();return;}res.setHeader('Content-Range',`bytes ${start}-${end}/${bytes.length}`);}
   res.setHeader('Accept-Ranges','bytes');res.setHeader('Content-Type',mime[path.extname(name)]??'application/octet-stream');res.setHeader('Content-Length',Math.max(0,end-start+1));res.writeHead(range?206:200);res.end(req.method==='HEAD'?undefined:bytes.subarray(start,end+1));
  }catch{if(!res.headersSent)res.writeHead(503);res.end();}
 };
 const server=options.certPath?https.createServer({cert:await fs.readFile(options.certPath),key:await fs.readFile(options.keyPath)},handler):http.createServer(handler);
 server.requestTimeout=5000;server.headersTimeout=5000;server.maxHeadersCount=64;server.maxRequestsPerSocket=100;return server;
}
export async function serveDevice(args=process.argv.slice(2)){
 const allowed=new Set(['--host','--port','--directory','--cert','--key','--model-dir']);const values={};let allowLan=false;
 for(let i=0;i<args.length;i++){const key=args[i];if(key==='--allow-lan'){allowLan=true;continue;}if(!allowed.has(key)||!args[i+1]||args[i+1].startsWith('--'))throw Error('Invalid server options');values[key]=args[++i];}
 const host=values['--host']??'127.0.0.1';const port=Number(values['--port']??4848);if(!Number.isSafeInteger(port)||port<1||port>65535)throw Error('Invalid port');
 const server=await createDeviceServer({host,allowLan,directory:values['--directory'],certPath:values['--cert'],keyPath:values['--key'],modelDirectory:values['--model-dir']});await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(port,host,resolve);});return server;
}
if(process.argv[1]&&pathToFileURL(path.resolve(process.argv[1])).href===import.meta.url){serveDevice().then(()=>console.log('Local static diagnostic ready. No inference or upload endpoint.')).catch(()=>{console.error('Diagnostic server unavailable; check local build and explicit TLS configuration.');process.exitCode=1;});}
