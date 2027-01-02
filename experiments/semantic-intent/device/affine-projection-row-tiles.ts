/** Unpublished original-affine projection research. No scorer or GPU defaults. */
const MATRIX_LIMIT=1_048_576,OPERATIONS_LIMIT=110_000_000,SAMPLE_LIMIT=128,MLP_MATRIX_LIMIT=896*4864,GROUP=64;
type CoefficientType='f16'|'f32';
interface Section {readonly offset:number;readonly length:number}
interface OriginalAdapterLayout {
 readonly rank:number;readonly coefficientType:CoefficientType;readonly fileBytes:number;
 /** Original A[input,rank] and B[rank,output], row-major. */
 readonly a:Section;readonly b:Section;
}
/** Caller independently admits exact immutable artifacts, dtype, geometry and source
 * digests. In particular biases are ORIGINAL per64 quantization biases, never the
 * exported transposed MatMulNBits correction or an ordinary linear bias. */
export interface OriginalAffineProjectionLayout {
 readonly format:'original-affine/1';readonly rows:number;readonly columns:number;
 readonly coefficientType:CoefficientType;readonly fileBytes:number;
 readonly packed:Section;readonly scales:Section;readonly biases:Section;
 readonly outputBias?:Section;readonly adapter?:OriginalAdapterLayout;
}
export interface ProjectionRowTile {
 readonly index:number;readonly rowStart:number;readonly rows:number;
 readonly packed:Section;readonly scales:Section;readonly biases:Section;
 readonly outputBias?:Section;readonly adapterB?:readonly Section[];
}
export interface AffineProjectionTilePlan {
 readonly rows:number;readonly columns:number;readonly count:number;
 readonly coefficientType:CoefficientType;
 readonly tiles:readonly ProjectionRowTile[];
 readonly adapterA?:Section;readonly adapterRank?:number;readonly adapterCoefficientType?:CoefficientType;
}
const knownPlans=new WeakSet<AffineProjectionTilePlan>();
const positive=(n:number)=>Number.isSafeInteger(n)&&n>0;
const invalidLayout=()=>new RangeError('Invalid original affine projection source or bounded tile');
const invalidAssembly=()=>new TypeError('Invalid or incomplete affine projection assembly');
function coefficientBytes(type:CoefficientType){
 if(type==='f16')return 2;if(type==='f32')return 4;throw invalidLayout();
}
function section(raw:Section,length:number,fileBytes:number):Section{
 if(!raw||typeof raw!=='object')throw invalidLayout();
 const {offset,length:given}=raw;
 if(!Number.isSafeInteger(offset)||offset<0||!positive(given)||given!==length||!Number.isSafeInteger(offset+given)||offset+given>fileBytes)throw invalidLayout();
 return Object.freeze({offset,length:given});
}
function noOverlap(sections:readonly Section[]){
 const ordered=[...sections].sort((a,b)=>a.offset-b.offset);
 if(ordered.some((r,i)=>i>0&&ordered[i-1]!.offset+ordered[i-1]!.length>r.offset))throw invalidLayout();
}
const slice=(full:Section,start:number,rows:number,stride:number):Section=>Object.freeze({offset:full.offset+start*stride,length:rows*stride});
/** Partition only output rows. Every tile sees the complete original input
 * vector, preserving its base dot-product order. No operator cap is weakened.
 * Optional smaller tile limit can constrain memory; cannot enlarge any cap. */
export function planOriginalAffineProjection(source:OriginalAffineProjectionLayout,count:number,maximumTileRows?:number):AffineProjectionTilePlan{
 if(!source||typeof source!=='object'||source.format!=='original-affine/1')throw invalidLayout();
 const {rows,columns,fileBytes,coefficientType}=source,total=rows*columns;
 if(!positive(rows)||!positive(columns)||columns%GROUP!==0||!positive(total)||total>MLP_MATRIX_LIMIT||!positive(fileBytes)||
  !positive(count)||count>SAMPLE_LIMIT||count*columns>MATRIX_LIMIT||count*rows>MATRIX_LIMIT)throw invalidLayout();
 const coefficient=coefficientBytes(coefficientType),packedStride=columns/2,coefficientStride=columns/GROUP*coefficient;
 const packed=section(source.packed,rows*packedStride,fileBytes);
 const scales=section(source.scales,rows*coefficientStride,fileBytes);
 const biases=section(source.biases,rows*coefficientStride,fileBytes);
 const outputBias=source.outputBias===undefined?undefined:section(source.outputBias,rows*coefficient,fileBytes);
 noOverlap([packed,scales,biases,...(outputBias?[outputBias]:[])]);
 const adapter=source.adapter;
 let adapterA:Section|undefined,adapterB:Section|undefined,adapterRank:number|undefined,adapterCoefficientType:CoefficientType|undefined,adapterBytes:number|undefined;
 if(adapter!==undefined){
  if(!adapter||typeof adapter!=='object'||!positive(adapter.rank)||adapter.rank>8||!positive(adapter.fileBytes))throw invalidLayout();
  adapterRank=adapter.rank;adapterCoefficientType=adapter.coefficientType;adapterBytes=coefficientBytes(adapterCoefficientType);
  adapterA=section(adapter.a,columns*adapterRank*adapterBytes,adapter.fileBytes);
  adapterB=section(adapter.b,adapterRank*rows*adapterBytes,adapter.fileBytes);
  noOverlap([adapterA,adapterB]);
 }
 const cap=Math.min(Math.floor(MATRIX_LIMIT/columns),Math.floor(OPERATIONS_LIMIT/(count*columns)),Math.floor(MATRIX_LIMIT/count));
 if(!positive(cap)||maximumTileRows!==undefined&&(!positive(maximumTileRows)||maximumTileRows>cap))throw invalidLayout();
 const width=maximumTileRows??cap,tiles:ProjectionRowTile[]=[];
 for(let rowStart=0;rowStart<rows;rowStart+=width){
  const length=Math.min(width,rows-rowStart);
  const b=adapterB,rank=adapterRank,bytes=adapterBytes;
  const bRanges=b&&rank&&bytes?Object.freeze(Array.from({length:rank},(_,i)=>slice(b,i*rows+rowStart,length,bytes))):undefined;
  tiles.push(Object.freeze({index:tiles.length,rowStart,rows:length,
   packed:slice(packed,rowStart,length,packedStride),scales:slice(scales,rowStart,length,coefficientStride),biases:slice(biases,rowStart,length,coefficientStride),
   ...(outputBias?{outputBias:slice(outputBias,rowStart,length,coefficient)}:{}),...(bRanges?{adapterB:bRanges}:{})}));
 }
 const plan:AffineProjectionTilePlan=Object.freeze({rows,columns,count,coefficientType,tiles:Object.freeze(tiles),
  ...(adapterA&&adapterRank&&adapterCoefficientType?{adapterA,adapterRank,adapterCoefficientType}:{})});
 knownPlans.add(plan);return plan;
}
interface TileValues {
 /** Computed original affine projection; dequantization biases are already included. */
 readonly base:Float32Array;
 /** Optional computed UNSCALED x@A@B for the same tile. */
 readonly adapter?:Float32Array;
 /** Optional original ordinary output-row bias, not an affine-group bias. */
 readonly outputBias?:Float32Array;
}
const finite=(v:unknown,length:number):v is Float32Array=>v instanceof Float32Array&&v.buffer instanceof ArrayBuffer&&v.length===length&&v.every(Number.isFinite);
/** Deterministic row assembly reference, not a native scorer or CPU fallback.
 * Exact successive tile identity enforced; no partial result or partial-column
 * summation. Preserve retained quantized-export stage order and binary32 rounding. */
export function createAffineProjectionAssembly(plan:AffineProjectionTilePlan){
 if(!knownPlans.has(plan))throw invalidAssembly();
 const output=new Float32Array(plan.rows*plan.count);
 let next=0,closed=false;
 const reject=():never=>{closed=true;throw invalidAssembly();};
 return Object.freeze({
  append(tile:ProjectionRowTile,result:TileValues):void{
   if(closed||next>=plan.tiles.length||!tile||plan.tiles[next]!==tile||!result||typeof result!=='object')reject();
   const length=tile.rows*plan.count,{base,adapter,outputBias}=result;
   if(!finite(base,length)||(tile.adapterB?!finite(adapter,length):adapter!==undefined)||
      (tile.outputBias?!finite(outputBias,tile.rows):outputBias!==undefined))reject();
   const combined=new Float32Array(length);
   for(let sample=0;sample<plan.count;sample++)for(let row=0;row<tile.rows;row++){
    const i=sample*tile.rows+row;
    let value=base[i]!;
    if(adapter)value=Math.fround(value+Math.fround(adapter[i]!*20));
    if(outputBias)value=Math.fround(value+outputBias[row]!);
    if(!Number.isFinite(value))reject();
    combined[i]=value;
   }
   for(let sample=0;sample<plan.count;sample++)
    output.set(combined.subarray(sample*tile.rows,(sample+1)*tile.rows),sample*plan.rows+tile.rowStart);
   next++;
  },
  finish():{readonly values:Float32Array;readonly qualified:false}{
   if(closed||next!==plan.tiles.length)reject();
   closed=true;return {values:output,qualified:false};
  },
 });
}
