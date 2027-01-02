import {describe,expect,it} from 'vitest';
import {prepareAffineOperator} from '../experiments/semantic-intent/device/affine-operator-probe.js';
import {planOriginalAffineProjection,createAffineProjectionAssembly,type OriginalAffineProjectionLayout,type ProjectionRowTile} from '../experiments/semantic-intent/device/affine-projection-row-tiles.js';

const layout=(rows:number,columns:number,extra=false):OriginalAffineProjectionLayout=>{
 const packed={offset:123,length:rows*columns/2};
 const scales={offset:packed.offset+packed.length+19,length:rows*columns/64*2};
 const biases={offset:scales.offset+scales.length+11,length:scales.length};
 const outputBias={offset:biases.offset+biases.length+17,length:rows*2};
 const rank=2,a={offset:7,length:columns*rank*4},b={offset:7+columns*rank*4+9,length:rank*rows*4};
 return {format:'original-affine/1',rows,columns,coefficientType:'f16',fileBytes:outputBias.offset+outputBias.length+5,packed,scales,biases,
  ...(extra?{outputBias,adapter:{rank,coefficientType:'f32',fileBytes:b.offset+b.length+17,a,b}}:{})};
};
const values=(length:number,fn:(i:number)=>number)=>Float32Array.from({length},(_,i)=>fn(i));

describe('bounded original affine projection output-row tiles',()=>{
 it.each([[4864,896],[896,4864]])('covers all original %i×%i rows at128 samples without splitting input dots',(rows,columns)=>{
  const source=layout(rows,columns),p=planOriginalAffineProjection(source,128);
  expect(p.tiles.length).toBeGreaterThan(1);expect(p.rows).toBe(rows);expect(p.columns).toBe(columns);expect(p.count).toBe(128);
  let cursor=0;
  for(const [index,t] of p.tiles.entries()){
   expect(t.index).toBe(index);expect(t.rowStart).toBe(cursor);expect(t.rows).toBeGreaterThan(0);
   expect(t.rows*columns).toBeLessThanOrEqual(1_048_576);expect(t.rows*columns*128).toBeLessThanOrEqual(110_000_000);
   expect(t.rows*128).toBeLessThanOrEqual(1_048_576);expect(128*columns).toBeLessThanOrEqual(1_048_576);
   expect(t.packed).toEqual({offset:source.packed.offset+cursor*columns/2,length:t.rows*columns/2});
   expect(t.scales).toEqual({offset:source.scales.offset+cursor*columns/64*2,length:t.rows*columns/64*2});
   expect(t.biases).toEqual({offset:source.biases.offset+cursor*columns/64*2,length:t.rows*columns/64*2});
   cursor+=t.rows;
  }
  expect(cursor).toBe(rows);expect(p.tiles.at(-1)!.packed.offset+p.tiles.at(-1)!.packed.length).toBe(source.packed.offset+source.packed.length);
  // Actual existing direct operator admission for both boundaries, no forward.
  for(const t of [p.tiles[0]!,p.tiles.at(-1)!]){
   const matrix={rows:t.rows,columns,packed:new Uint32Array(t.rows*columns/8),scales:new Float32Array(t.rows*columns/64),biases:new Float32Array(t.rows*columns/64)};
   const prepared=prepareAffineOperator(matrix,{kind:'projection',count:128,values:new Float32Array(128*columns)});
   expect(prepared.dimensions).toEqual(new Uint32Array([columns,t.rows,128,0]));
  }
 });
 it('keeps original adapter A and noncontiguous B row strides separate from affine and normal bias',()=>{
  const source=layout(5,64,true),p=planOriginalAffineProjection(source,2,2);
  expect(p.adapterA).toEqual(source.adapter!.a);expect(p.adapterRank).toBe(2);
  const t=p.tiles[1]!;
  expect(t.outputBias).toEqual({offset:source.outputBias!.offset+4,length:4});
  expect(t.adapterB).toEqual([{offset:source.adapter!.b.offset+8,length:8},{offset:source.adapter!.b.offset+28,length:8}]);
  expect(t.scales.length).toBe(4);expect(t.biases.length).toBe(4);
  expect(p.tiles.at(-1)!.adapterB?.[1]).toEqual({offset:source.adapter!.b.offset+2*5*4-4,length:4});
  expect(Object.isFrozen(p)).toBe(true);expect(Object.isFrozen(p.tiles)).toBe(true);expect(Object.isFrozen(t.adapterB)).toBe(true);
 });
 it('matches an independently authored packed-affine rank2 composition, ordinary bias once, with deterministic sample-major row scatter',()=>{
  const p=planOriginalAffineProjection(layout(5,64,true),2,2);
  const x=values(128,i=>((i%7)-3)/16),a=values(128,i=>((i%5)-2)/32),b=values(10,i=>((i%3)-1)/16),normal=values(5,i=>(i-2)/8);
  const packed=Uint32Array.from({length:40},(_,i)=>(0x12345678+i*0x11111111)>>>0);
  const scales=values(5,i=>(i+1)/64),affine=values(5,i=>-(i+1)/32);
  const assembly=createAffineProjectionAssembly(p),expected:number[]=[];
  const dot=(sample:number,row:number)=>{
   let total=0;
   for(let c=0;c<64;c++)total+=x[sample*64+c]!*(((packed[row*8+Math.floor(c/8)]!>>>(c%8*4))&15)*scales[row]!+affine[row]!);
   return total;
  };
  const lora=(sample:number,row:number)=>{
   let sum=0;
   for(let k=0;k<2;k++){
    let mid=0;for(let c=0;c<64;c++)mid+=x[sample*64+c]!*a[c*2+k]!;
    sum+=mid*b[k*5+row]!;
   }
   return sum;
  };
  for(let sample=0;sample<2;sample++)for(let row=0;row<5;row++)expected.push(dot(sample,row)+20*lora(sample,row)+normal[row]!);
  for(const t of p.tiles){
   assembly.append(t,{base:values(2*t.rows,i=>dot(Math.floor(i/t.rows),t.rowStart+i%t.rows)),adapter:values(2*t.rows,i=>lora(Math.floor(i/t.rows),t.rowStart+i%t.rows)),outputBias:normal.slice(t.rowStart,t.rowStart+t.rows)});
  }
  const result=assembly.finish();
  expect(result.qualified).toBe(false);
  expect(result.values).toEqual(Float32Array.from(expected));
 });
 it('validates exact bounds, raw format, dtypes, coefficient layout and both adapter ranks before planning',()=>{
  const x=layout(5,64,true),a=x.adapter!;
  for(const malformed of [{...x,format:'onnx-correction'},{...x,rows:0},{...x,columns:65},{...x,coefficientType:'u8'},
   {...x,packed:{...x.packed,length:x.packed.length-1}},{...x,biases:{...x.biases,offset:x.scales.offset}},
   {...x,fileBytes:1},{...x,outputBias:{...x.outputBias!,offset:x.biases.offset}},
   {...x,adapter:{...a,rank:9}},{...x,adapter:{...a,b:{...a.b,offset:a.a.offset}}},
   {...x,adapter:{...a,a:{...a.a,length:a.a.length-1}}},{...x,adapter:{...a,coefficientType:'u8'}},
   {...x,adapter:{...a,fileBytes:2}},{...x,adapter:{...a,rank:0}},{...x,rows:999999999999}]) {
    expect(()=>planOriginalAffineProjection(malformed as OriginalAffineProjectionLayout,2)).toThrow();
  }
  for(const malformed of [null,{}, {...x,packed:null},{...x,packed:{...x.packed,offset:-1}},{...x,packed:{...x.packed,offset:Number.MAX_SAFE_INTEGER}},
    {...x,adapter:null},{...x,adapter:{...a,fileBytes:0}},{...x,adapter:{...a,b:null}}])expect(()=>planOriginalAffineProjection(malformed as OriginalAffineProjectionLayout,2)).toThrow();
  for(const count of [0,129,-1,NaN,2.5])expect(()=>planOriginalAffineProjection(x,count)).toThrow();
  for(const rows of [0,-1,NaN,2.5,100000000])expect(()=>planOriginalAffineProjection(x,2,rows)).toThrow();
  expect(()=>planOriginalAffineProjection(layout(4864,896),128,4864)).toThrow();
  expect(()=>planOriginalAffineProjection(layout(896,4864),128,896)).toThrow();
  expect(()=>planOriginalAffineProjection(layout(8193,64),128)).toThrow();
 });
 it('fails closed on incomplete, repeated, forged, missing/extra terms, nonfinite and overflow tiles',()=>{
  const p=planOriginalAffineProjection(layout(5,64,true),2,2),first=p.tiles[0]!,second=p.tiles[1]!;
  const zero={base:new Float32Array(4),adapter:new Float32Array(4),outputBias:new Float32Array(2)};
  const reject=(tile:ProjectionRowTile,result:Parameters<ReturnType<typeof createAffineProjectionAssembly>['append']>[1])=>{
   const s=createAffineProjectionAssembly(p);expect(()=>s.append(tile,result)).toThrow();expect(()=>s.finish()).toThrow();
  };
  reject(second,zero);reject({...first},zero);reject(null as unknown as ProjectionRowTile,zero);reject(first,null as unknown as typeof zero);reject(first,{...zero,adapter:undefined});reject(first,{...zero,outputBias:undefined});
  reject(first,{...zero,base:new Float32Array(3)});reject(first,{...zero,base:values(4,()=>NaN)});
  reject(first,{...zero,adapter:values(4,()=>Infinity)});reject(first,{...zero,outputBias:values(2,()=>NaN)});
  reject(first,{...zero,adapter:values(4,()=>3e38)});
  const repeated=createAffineProjectionAssembly(p);repeated.append(first,zero);expect(()=>repeated.append(first,zero)).toThrow();expect(()=>repeated.finish()).toThrow();
  const completed=createAffineProjectionAssembly(p);for(const t of p.tiles)completed.append(t,{base:new Float32Array(2*t.rows),adapter:new Float32Array(2*t.rows),outputBias:new Float32Array(t.rows)});expect(()=>completed.append(first,zero)).toThrow();expect(()=>completed.finish()).toThrow();
  const missing=createAffineProjectionAssembly(p);expect(()=>missing.finish()).toThrow();expect(()=>missing.append(first,zero)).toThrow();
  expect(()=>createAffineProjectionAssembly({...p})).toThrow();
  const noOptional=planOriginalAffineProjection(layout(2,64),1),s=createAffineProjectionAssembly(noOptional);
  expect(()=>s.append(noOptional.tiles[0]!,{base:new Float32Array(2),adapter:new Float32Array(2)})).toThrow();
  const plain=createAffineProjectionAssembly(noOptional);plain.append(noOptional.tiles[0]!,{base:new Float32Array([10,-2])});
  expect(plain.finish()).toEqual({values:new Float32Array([10,-2]),qualified:false});expect(()=>plain.finish()).toThrow();
 });
});

it('supports exact raw F32 ranges and independent optional terms without silently assuming a correction',()=>{
 const raw:OriginalAffineProjectionLayout={format:'original-affine/1',rows:2,columns:64,coefficientType:'f32',fileBytes:300,
  packed:{offset:0,length:64},scales:{offset:100,length:8},biases:{offset:120,length:8},outputBias:{offset:140,length:8}};
 const p=planOriginalAffineProjection(raw,1,1);
 expect(p.tiles[1]).toMatchObject({scales:{offset:104,length:4},biases:{offset:124,length:4},outputBias:{offset:144,length:4}});
 const ordinary=createAffineProjectionAssembly(p);
 ordinary.append(p.tiles[0]!,{base:new Float32Array([2]),outputBias:new Float32Array([.25])});
 ordinary.append(p.tiles[1]!,{base:new Float32Array([-1]),outputBias:new Float32Array([-.5])});
 expect(ordinary.finish().values).toEqual(new Float32Array([2.25,-1.5]));
 const bad=createAffineProjectionAssembly(p);
 expect(()=>bad.append(p.tiles[0]!,{base:new Float32Array([3e38]),outputBias:new Float32Array([3e38])})).toThrow();
 const {outputBias:_ignore,...base}=raw;
 const loraOnly=planOriginalAffineProjection({...base,adapter:{rank:1,coefficientType:'f16',a:{offset:0,length:128},b:{offset:150,length:4},fileBytes:154}},1);
 expect(loraOnly.tiles[0]?.adapterB).toEqual([{offset:150,length:4}]);
 const lora=createAffineProjectionAssembly(loraOnly);
 lora.append(loraOnly.tiles[0]!,{base:new Float32Array([1,2]),adapter:new Float32Array([.5,-.25])});
 expect(lora.finish().values).toEqual(new Float32Array([11,-3]));
 const none=planOriginalAffineProjection(base,1),invalid=createAffineProjectionAssembly(none);
 expect(()=>invalid.append(none.tiles[0]!,{base:new Float32Array([1,2]),outputBias:new Float32Array([1,2])})).toThrow();
});
