import {describe,expect,it,vi} from 'vitest';
import {prepareAffineOperator} from '../experiments/semantic-intent/device/affine-operator-probe.js';
import {sliceExternalAffineEmbeddingRows,type ExternalAffineEmbeddingLayout} from '../experiments/semantic-intent/device/affine-embedding-row-slice.js';
const rows=4,columns=128;
const layout:ExternalAffineEmbeddingLayout={rows,columns,fileBytes:600,packed:{offset:128,length:rows*columns/2},scales:{offset:20,length:rows*columns/64*4},biases:{offset:480,length:rows*columns/64*4}};
function source(){const original=new Uint8Array(layout.fileBytes),view=new DataView(original.buffer);for(let row=0;row<rows;row++){
 for(let i=0;i<columns/2;i++)original[layout.packed.offset+row*columns/2+i]=(row*31+i*7)%256;
 for(let i=0;i<columns/64;i++){const k=row*columns/64+i;view.setFloat32(layout.scales.offset+k*4,(row+1)*.125+i*.0625,true);view.setFloat32(layout.biases.offset+k*4,(-row-1)*.25-i*.125,true);}
}return original;}
const read=(bytes:Uint8Array)=>vi.fn(async (offset:number,length:number)=>bytes.slice(offset,offset+length));
const bad=(patch:Partial<ExternalAffineEmbeddingLayout>)=>({...layout,...patch});
describe('bounded external affine embedding source row slice',()=>{
 it('reads only unique original rows in first occurrence order from three exact nonordered source ranges',async()=>{
  const bytes=source(),fetch=read(bytes),indices=new Uint32Array([3,0,3,2]);const result=await sliceExternalAffineEmbeddingRows(layout,indices,fetch);
  expect([...result.originalRows]).toEqual([3,0,2]);expect([...result.input.indices]).toEqual([0,1,0,2]);expect(result.matrix.rows).toBe(3);expect(result.matrix.columns).toBe(128);
  expect(fetch.mock.calls).toEqual([3,0,2].flatMap(row=>[[layout.packed.offset+row*64,64],[layout.scales.offset+row*8,8],[layout.biases.offset+row*8,8]]));expect(result.reads).toBe(9);expect(result.bytesRead).toBe(240);
  const packedBytes=new Uint8Array(result.matrix.packed.buffer);expect([...packedBytes]).toEqual([3,0,2].flatMap(row=>Array.from(bytes.slice(layout.packed.offset+row*64,layout.packed.offset+(row+1)*64))));
  const plan=prepareAffineOperator(result.matrix,result.input);expect(plan.outputLength).toBe(4*columns);
  const view=new DataView(bytes.buffer);const oracle=Array.from(indices).flatMap(row=>Array.from({length:columns},(_,col)=>{
   const byte=bytes[layout.packed.offset+row*64+Math.floor(col/2)]!;const digit=col%2?Math.floor(byte/16):byte%16;const k=row*2+Math.floor(col/64);return digit*view.getFloat32(layout.scales.offset+k*4,true)+view.getFloat32(layout.biases.offset+k*4,true);
  }));
  // Test-side scalar evaluation of the selected u32 plan against an independent byte-wise source oracle.
  const actual=Array.from(result.input.indices).flatMap(row=>Array.from({length:columns},(_,col)=>((plan.packed[row*(columns/8)+Math.floor(col/8)]!>>>((col%8)*4))&15)*plan.scales[row*2+Math.floor(col/64)]!+plan.biases[row*2+Math.floor(col/64)]!));expect(actual).toEqual(oracle);
 });
 it('snapshots caller indices and layout before awaited range reads; preserves duplicate mapping and little-endian coefficients',async()=>{
  const mutable={...layout,packed:{...layout.packed},scales:{...layout.scales},biases:{...layout.biases}};const bytes=source();const indices=new Uint32Array([0,0,3]);let first=true;
  const result=await sliceExternalAffineEmbeddingRows(mutable,indices,async(offset,length)=>{if(first){first=false;indices.fill(1);mutable.packed.offset=0;mutable.scales.offset=0;mutable.biases.offset=0;}return bytes.slice(offset,offset+length);});
  expect([...result.originalRows]).toEqual([0,3]);expect([...result.input.indices]).toEqual([0,0,1]);expect(result.matrix.scales).toEqual(new Float32Array([.125,.1875,.5,.5625]));expect(result.matrix.biases).toEqual(new Float32Array([-.25,-.375,-1,-1.125]));
 });
 it('rejects invalid source geometry/ranges/caps and token requests before reading any bytes',async()=>{
  const fetch=read(source());for(const candidate of [null as never,bad({packed:null as never}),bad({rows:0}),bad({rows:2**32+1}),bad({columns:127}),bad({columns:0}),bad({fileBytes:-1}),bad({fileBytes:500}),bad({rows:Number.MAX_SAFE_INTEGER}),bad({columns:2**40}),bad({packed:{offset:-1,length:256}}),bad({packed:{offset:128,length:255}}),bad({scales:{offset:128,length:32}}),bad({biases:{offset:480,length:31}}),bad({biases:{offset:Number.MAX_SAFE_INTEGER,length:32}}),bad({packed:{offset:100.5,length:256}})])await expect(sliceExternalAffineEmbeddingRows(candidate,new Uint32Array([0]),fetch)).rejects.toThrow('Invalid external affine embedding layout');
  for(const input of [new Uint32Array(),new Uint32Array([4]),new Uint32Array(129),new Int32Array([1]) as never])await expect(sliceExternalAffineEmbeddingRows(layout,input,fetch)).rejects.toThrow('Invalid bounded embedding row selection');
  const huge:ExternalAffineEmbeddingLayout={rows:2,columns:1_048_576,fileBytes:1_310_720,packed:{offset:0,length:1_048_576},scales:{offset:1_048_576,length:131072},biases:{offset:1_179_648,length:131072}};await expect(sliceExternalAffineEmbeddingRows(huge,new Uint32Array([0,1]),fetch)).rejects.toThrow('Invalid bounded embedding row selection');expect(fetch).not.toHaveBeenCalled();
 });
 it('rejects unreadable, incomplete, wrong-type, shared and non-finite external row bytes',async()=>{
  const idx=new Uint32Array([0]);for(const fetch of [async()=>{throw Error('private source');},async()=>new Uint8Array(0),async()=>new Float32Array(64) as never,async(_o:number,n:number)=>new Uint8Array(new SharedArrayBuffer(n))])await expect(sliceExternalAffineEmbeddingRows(layout,idx,fetch)).rejects.toThrow('Invalid external affine row read');
  const broken=source();new DataView(broken.buffer).setFloat32(layout.scales.offset,NaN,true);await expect(sliceExternalAffineEmbeddingRows(layout,idx,read(broken))).rejects.toThrow('Invalid external affine row read');const bias=source();new DataView(bias.buffer).setFloat32(layout.biases.offset,Infinity,true);await expect(sliceExternalAffineEmbeddingRows(layout,idx,read(bias))).rejects.toThrow('Invalid external affine row read');
 });
});
