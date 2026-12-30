import {describe,expect,it} from 'vitest';
import {createHash} from 'node:crypto';
import {PORTABLE_RUNTIME,PORTABLE_INPUTS,PORTABLE_ROPE_FREQUENCIES,isPortableGeometry} from '../experiments/semantic-intent/device/portable-profile.mjs';
const geometry=()=>({headDimension:64,ropeTheta:1000000,scoreLayout:'queries-column',ropeInverseFrequencies:[...PORTABLE_ROPE_FREQUENCIES]});
describe('frozen portable graph profile',()=>{
 it('pins the independently derived original NumPy F32 bytes',()=>{const bytes=new Uint8Array(128);const view=new DataView(bytes.buffer);PORTABLE_ROPE_FREQUENCIES.forEach((value,index)=>view.setFloat32(index*4,value,true));expect(createHash('sha256').update(bytes).digest('hex')).toBe('027258b73dd83e39d59a8b0f6c40cda47f6fbd677ec63a8a21c92fa843010a04');expect(isPortableGeometry(geometry())).toBe(true);});
 it('rejects every missing/wrong geometry dimension, table shape, hole and one-ULP variation',()=>{
  for(const invalid of [null,undefined,{},[],{...geometry(),headDimension:32},{...geometry(),ropeTheta:10000},{...geometry(),scoreLayout:'queries-flat'},{...geometry(),ropeInverseFrequencies:[]},{...geometry(),ropeInverseFrequencies:new Float32Array(PORTABLE_ROPE_FREQUENCIES)},{...geometry(),ropeInverseFrequencies:Array(32)}])expect(isPortableGeometry(invalid)).toBe(false);
  for(let i=0;i<32;i++){const changed=geometry();const bits=new DataView(new ArrayBuffer(4));bits.setFloat32(0,changed.ropeInverseFrequencies[i]!,true);bits.setUint32(0,bits.getUint32(0,true)+1,true);changed.ropeInverseFrequencies[i]=bits.getFloat32(0,true);expect(isPortableGeometry(changed)).toBe(false);}
 });
 it('keeps runtime, input order and frequency constants immutable',()=>{expect(PORTABLE_RUNTIME).toEqual({id:'onnxruntime-web',version:'1.31.1',protocol:'semantic-query-scorer.v2'});expect(PORTABLE_INPUTS).toEqual(['tokens','query_positions','token_positions','rope_cos','rope_sin']);for(const value of [PORTABLE_RUNTIME,PORTABLE_INPUTS,PORTABLE_ROPE_FREQUENCIES])expect(Object.isFrozen(value)).toBe(true);expect(Reflect.set(PORTABLE_RUNTIME,'protocol','semantic-query-scorer.v1')).toBe(false);expect(Reflect.set(PORTABLE_ROPE_FREQUENCIES,'1',1)).toBe(false);});
});
