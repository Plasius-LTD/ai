/** Research-only bounded source-row admission; never import from the scorer. */
import type {AffineMatrix} from './affine-operator-probe.js';
const MAX_SELECTED_MATRIX=1_048_576,MAX_TOKEN_ROWS=128,GROUP=64;
interface Section {readonly offset:number;readonly length:number}
/** The caller must independently admit the exact external artifact and metadata
 * for an original-affine packed-u32 row-major embedding. Sections are byte offsets
 * in the SAME pinned external file, not offsets guessed from client/model output. */
export interface ExternalAffineEmbeddingLayout {
 readonly rows:number;readonly columns:number;readonly fileBytes:number;
 readonly packed:Section;readonly scales:Section;readonly biases:Section;
}
export type ExternalAffineReadRange=(offset:number,length:number)=>Promise<Uint8Array>;
export interface ExternalAffineEmbeddingSlice {
 readonly matrix:AffineMatrix;readonly input:{readonly kind:'embedding';readonly indices:Uint32Array};
 readonly originalRows:Uint32Array;readonly reads:number;readonly bytesRead:number;
}
const positive=(v:number)=>Number.isSafeInteger(v)&&v>0;
const layoutError=()=>new RangeError('Invalid external affine embedding layout');
const inputError=()=>new RangeError('Invalid bounded embedding row selection');
const readError=()=>new TypeError('Invalid external affine row read');
function capture(source:ExternalAffineEmbeddingLayout){
 if(!source||typeof source!=='object')throw layoutError();
 const {rows,columns,fileBytes}=source,total=rows*columns;
 if(!positive(rows)||rows>2**32||!positive(columns)||columns%GROUP!==0||!positive(total)||!positive(fileBytes))throw layoutError();
 const section=(raw:Section,length:number)=>{
  if(!raw||typeof raw!=='object')throw layoutError();
  const {offset,length:actual}=raw;if(!Number.isSafeInteger(offset)||offset<0||actual!==length||!positive(actual)||!Number.isSafeInteger(offset+actual)||offset+actual>fileBytes)throw layoutError();
  return Object.freeze({offset,length:actual});
 };
 const packed=section(source.packed,total/2),scales=section(source.scales,total/GROUP*4),biases=section(source.biases,total/GROUP*4);
 const ordered=[packed,scales,biases].sort((a,b)=>a.offset-b.offset);
 if(ordered.some((value,i)=>i>0&&ordered[i-1]!.offset+ordered[i-1]!.length>value.offset))throw layoutError();
 return {rows,columns,packed,scales,biases};
}
/** Only bounded requested rows, no whole-file materialization, no inferred
 * normalization, no requantization. The direct operator's existing matrix,
 * token-count and output caps continue to apply to the selected subset. */
export async function sliceExternalAffineEmbeddingRows(source:ExternalAffineEmbeddingLayout,requested:Uint32Array,readRange:ExternalAffineReadRange):Promise<ExternalAffineEmbeddingSlice>{
 const {rows,columns,packed:packedRange,scales:scaleRange,biases:biasRange}=capture(source);
 if(!(requested instanceof Uint32Array)||!(requested.buffer instanceof ArrayBuffer)||!positive(requested.length)||requested.length>MAX_TOKEN_ROWS||requested.length*columns>MAX_SELECTED_MATRIX||requested.some(index=>index>=rows)||typeof readRange!=='function')throw inputError();
 const selected=new Map<number,number>(),indices=new Uint32Array(requested.length);
 for(let i=0;i<requested.length;i++){const index=requested[i]!;let local=selected.get(index);if(local===undefined){local=selected.size;selected.set(index,local);}indices[i]=local;}
 const originalRows=Uint32Array.from(selected.keys()),wordsPerRow=columns/8,blocksPerRow=columns/GROUP;
 const packed=new Uint32Array(originalRows.length*wordsPerRow),scales=new Float32Array(originalRows.length*blocksPerRow),biases=new Float32Array(scales.length);
 let reads=0,bytesRead=0;
 async function read(section:Section,index:number,length:number):Promise<DataView>{
  try{const offset=section.offset+index*length,value=await readRange(offset,length);
   if(!(value instanceof Uint8Array)||!(value.buffer instanceof ArrayBuffer)||value.byteLength!==length)throw readError();
   const view=new DataView(value.buffer,value.byteOffset,value.byteLength);reads++;bytesRead+=length;return view;
  }catch{throw readError();}
 }
 for(let local=0;local<originalRows.length;local++){
  const original=originalRows[local]!,wordView=await read(packedRange,original,wordsPerRow*4);
  for(let i=0;i<wordsPerRow;i++)packed[local*wordsPerRow+i]=wordView.getUint32(i*4,true);
  const scaleView=await read(scaleRange,original,blocksPerRow*4);
  for(let i=0;i<blocksPerRow;i++){const value=scaleView.getFloat32(i*4,true);if(!Number.isFinite(value))throw readError();scales[local*blocksPerRow+i]=value;}
  const biasView=await read(biasRange,original,blocksPerRow*4);
  for(let i=0;i<blocksPerRow;i++){const value=biasView.getFloat32(i*4,true);if(!Number.isFinite(value))throw readError();biases[local*blocksPerRow+i]=value;}
 }
 return {matrix:{rows:originalRows.length,columns,packed,scales,biases},input:{kind:'embedding',indices},originalRows,reads,bytesRead};
}
