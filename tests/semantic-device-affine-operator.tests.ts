import { describe, expect, it } from "vitest";
import {
  AFFINE_OPERATOR_TOLERANCE, AFFINE_OPERATOR_WGSL, assessAffineOperatorParity,
  prepareAffineOperator,
} from "../experiments/semantic-intent/device/affine-operator-probe.js";
import type { AffineMatrix, AffineOperatorInput } from "../experiments/semantic-intent/device/affine-operator-probe.js";
const matrix = (): AffineMatrix => ({
  columns:128,rows:2,
  packed:new Uint32Array(32).map((_,i)=>i%2===0?0x76543210:0xfedcba98),
  scales:new Float32Array([.25,.125,.5,.25]),biases:new Float32Array([-1,2,-3,4]),
});
describe("separate bounded packed affine probe",()=>{
  it("keeps raw nibble words and original block scales/bias, carries complete projection geometry",()=>{
    const m=matrix(),x=new Float32Array(128).fill(-.25);
    const p=prepareAffineOperator(m,{kind:"projection",count:1,values:x});
    expect([...p.dimensions]).toEqual([128,2,1,0]);
    expect(p.packed).toEqual(m.packed);expect(p.scales).toEqual(m.scales);expect(p.biases).toEqual(m.biases);
    expect(p.values).toEqual(x);expect(p.indices).toEqual(new Uint32Array(1));
    expect(p.outputLength).toBe(2);expect(p.workgroups).toBe(1);
    expect(p.packed).not.toBe(m.packed);expect(p.scales).not.toBe(m.scales);expect(p.biases).not.toBe(m.biases);
    x.fill(0);m.packed.fill(0);expect(p.values[0]).toBe(-.25);expect(p.packed[0]).toBe(0x76543210);
    expect(AFFINE_OPERATOR_WGSL).toContain("column % 8u");
    expect(AFFINE_OPERATOR_WGSL).toContain("column / 64u");
  });
  it("retains repeated/out-of-order embedding indices and all columns",()=>{
    const m=matrix(),indices=new Uint32Array([1,0,1]);
    const p=prepareAffineOperator(m,{kind:"embedding",indices});
    expect([...p.dimensions]).toEqual([128,2,3,1]);
    expect(p.indices).toEqual(indices);expect(p.values).toEqual(new Float32Array(1));
    expect(p.outputLength).toBe(384);expect(p.workgroups).toBe(6);
    indices.fill(0);expect(p.indices[0]).toBe(1);
  });
  it("rejects invalid matrix geometry, nonfinite or malformed storage before GPU work",()=>{
    const m=matrix(),input={kind:"embedding",indices:new Uint32Array([0])} as const;
    for(const patch of [{rows:0},{columns:0},{columns:65},{rows:NaN},{rows:1e6},
      {packed:new Uint32Array(31)},{packed:[]},{scales:new Float32Array(3)},{scales:[]},
      {biases:new Float32Array(3)},{biases:[]},{scales:new Float32Array([1,2,NaN,4])},
      {biases:new Float32Array([1,2,Infinity,4])}]){
      expect(()=>prepareAffineOperator({...m,...patch} as AffineMatrix,input)).toThrow("matrix");
    }
  });
  it("rejects missing, nonfinite, out-of-bounds and oversized input without truncation",()=>{
    const m=matrix(),inputs:unknown[]=[
      {kind:"projection",count:0,values:new Float32Array(0)},
      {kind:"projection",count:129,values:new Float32Array(129*128)},
      {kind:"projection",count:1,values:new Float32Array(127)},
      {kind:"projection",count:1,values:[]},
      {kind:"projection",count:1,values:new Float32Array(128).fill(NaN)},
      {kind:"embedding",indices:new Uint32Array(0)},
      {kind:"embedding",indices:new Uint32Array(129)},
      {kind:"embedding",indices:new Uint32Array([2])},
      {kind:"embedding",indices:[0]},{kind:"unknown"},
    ];
    for(const input of inputs)expect(()=>prepareAffineOperator(m,input as AffineOperatorInput)).toThrow();
  });
  it("caps actual projection operations and individual GPU buffer sizes",()=>{
    const large=(rows:number,columns:number):AffineMatrix=>({rows,columns,packed:new Uint32Array(rows*columns/8),scales:new Float32Array(rows*columns/64),biases:new Float32Array(rows*columns/64)});
    expect(()=>prepareAffineOperator(large(1024,1024),{kind:"projection",count:128,values:new Float32Array(0)})).toThrow("projection");
    expect(()=>prepareAffineOperator(large(1,1_048_576),{kind:"projection",count:2,values:new Float32Array(0)})).toThrow("projection");
    expect(()=>prepareAffineOperator(large(16_384,64),{kind:"projection",count:65,values:new Float32Array(0)})).toThrow("projection");
    expect(()=>prepareAffineOperator(large(1,1_048_576),{kind:"embedding",indices:new Uint32Array([0,0])})).toThrow("embedding");
  });
  it("keeps the fixed tolerance and never claims qualification; rejects incomplete numeric output",()=>{
    expect(AFFINE_OPERATOR_TOLERANCE).toBe(1e-4);
    expect(assessAffineOperatorParity(new Float32Array([1,2]),[1,2])).toEqual({maxAbsoluteDifference:0,parity:true,qualified:false});
    expect(assessAffineOperatorParity(new Float32Array([1]),[1.0002]).parity).toBe(false);
    for(const [a,b] of [[new Float32Array(0),[]],[new Float32Array(1),[]],[new Float32Array([NaN]),[1]],[new Float32Array([1]),[Infinity]]]){
      expect(()=>assessAffineOperatorParity(a as Float32Array,b as number[])).toThrow();
    }
    expect(()=>assessAffineOperatorParity([] as unknown as Float32Array,[])).toThrow();
  });
});

import { runNativeAffineOperator } from "../experiments/semantic-intent/device/affine-operator-probe.js";
import type { AffineNativeDevice } from "../experiments/semantic-intent/device/affine-operator-probe.js";
import { vi } from "vitest";
function fakeDevice(result:Float32Array) {
  type BufferPort=ReturnType<AffineNativeDevice["createBuffer"]>;
  const owned:BufferPort[]=[];
  const buffers:Map<BufferPort,number>=new Map();
  const pipeline={getBindGroupLayout:vi.fn(()=>({}))};
  const pass={setPipeline:vi.fn(),setBindGroup:vi.fn(),dispatchWorkgroups:vi.fn(),end:vi.fn()};
  const encoder={beginComputePass:vi.fn(()=>pass),copyBufferToBuffer:vi.fn(),finish:vi.fn(()=>({}))};
  const device:AffineNativeDevice={
    queue:{writeBuffer:vi.fn(),submit:vi.fn()},
    createBuffer:vi.fn(({size})=>{
      const b={mapAsync:vi.fn(async()=>{}),getMappedRange:vi.fn(()=>new Float32Array(result).buffer),unmap:vi.fn(),destroy:vi.fn()};
      owned.push(b);buffers.set(b,size);return b;
    }),
    createShaderModule:vi.fn(()=>({})),createComputePipelineAsync:vi.fn(async()=>pipeline),
    createBindGroup:vi.fn(()=>({})),createCommandEncoder:vi.fn(()=>encoder),
  };
  return {device,pipeline,pass,encoder,owned,buffers};
}
describe("owned native operator port lifecycle (CPU doubles only)",()=>{
  const m=matrix(),input={kind:"projection",count:1,values:new Float32Array(128)} as const;
  it("uses only a native queue, reads exact output, includes setup/readback and destroys every buffer",async()=>{
    const f=fakeDevice(new Float32Array([1,2]));let time=0;
    const result=await runNativeAffineOperator(f.device,m,input,()=>++time);
    expect(result).toEqual({values:new Float32Array([1,2]),setupMs:1,elapsedMs:1,totalMs:2,qualified:false});
    expect(f.device.createShaderModule).toHaveBeenCalledWith({code:AFFINE_OPERATOR_WGSL});
    expect(f.device.queue.writeBuffer).toHaveBeenCalledTimes(6);expect(f.device.queue.submit).toHaveBeenCalledOnce();
    expect(f.pass.dispatchWorkgroups).toHaveBeenCalledWith(1);
    expect(f.owned).toHaveLength(8);expect(f.owned[7].unmap).toHaveBeenCalledOnce();
    expect(f.encoder.copyBufferToBuffer).toHaveBeenCalledWith(f.owned[6],0,f.owned[7],0,8);
    for(const buffer of f.owned)expect(buffer.destroy).toHaveBeenCalledOnce();
  });
  it("rejects native creation and readback failure, incomplete output and reversed clocks without fallback",async()=>{
    const f=fakeDevice(new Float32Array([1,2]));
    vi.mocked(f.device.createComputePipelineAsync).mockRejectedValueOnce(new Error("shader validation"));
    await expect(runNativeAffineOperator(f.device,m,input)).rejects.toThrow("shader validation");
    expect(f.owned).toHaveLength(0);
    vi.mocked(f.device.queue.submit).mockImplementationOnce(()=>{throw new Error("queue failure");});
    await expect(runNativeAffineOperator(f.device,m,input)).rejects.toThrow("queue failure");
    for(const b of f.owned)expect(b.destroy).toHaveBeenCalledOnce();
    for(const values of [new Float32Array([1]),new Float32Array([1,NaN])]){
      const bad=fakeDevice(values);
      await expect(runNativeAffineOperator(bad.device,m,input)).rejects.toThrow("Invalid native affine");
      for(const b of bad.owned)expect(b.destroy).toHaveBeenCalledOnce();
    }
    const reversed=fakeDevice(new Float32Array([1,2]));let t=5;
    await expect(runNativeAffineOperator(reversed.device,m,input,()=>--t)).rejects.toThrow("Invalid native affine");
    for(const b of reversed.owned)expect(b.destroy).toHaveBeenCalledOnce();
  });
});
