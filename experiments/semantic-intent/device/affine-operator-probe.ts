/** Bounded operator-only diagnostic. Not imported by the scorer or worker. */
export const AFFINE_OPERATOR_TOLERANCE = 1e-4;
const MAX_MATRIX = 1_048_576;
const MAX_ROWS = 128;
const MAX_OPERATIONS = 110_000_000;
const GROUP = 64;
export interface AffineMatrix {
  readonly columns: number;
  readonly rows: number;
  readonly packed: Uint32Array;
  readonly scales: Float32Array;
  readonly biases: Float32Array;
}
export type AffineOperatorInput =
  | { readonly kind: "projection"; readonly count: number; readonly values: Float32Array }
  | { readonly kind: "embedding"; readonly indices: Uint32Array };
export interface AffineOperatorPlan {
  readonly dimensions: Uint32Array;
  readonly packed: Uint32Array;
  readonly scales: Float32Array;
  readonly biases: Float32Array;
  readonly values: Float32Array;
  readonly indices: Uint32Array;
  readonly outputLength: number;
  readonly workgroups: number;
}
function positiveInteger(value: number): boolean {
  return Number.isSafeInteger(value) && value > 0;
}
function finite(values: Float32Array): boolean {
  return values.every(Number.isFinite);
}
/** Pack format is the original MLX row-major u32, nibble0 least significant.
 * Each contiguous 64 columns independently has scale and affine bias. */
export function prepareAffineOperator(
  matrix: AffineMatrix,
  input: AffineOperatorInput,
): AffineOperatorPlan {
  const { rows, columns, packed, scales, biases } = matrix;
  if (!positiveInteger(rows) || !positiveInteger(columns) || columns % GROUP !== 0 ||
      rows * columns > MAX_MATRIX ||
      !(packed instanceof Uint32Array) || packed.length !== rows * columns / 8 ||
      !(scales instanceof Float32Array) || scales.length !== rows * columns / GROUP ||
      !(biases instanceof Float32Array) || biases.length !== scales.length ||
      !finite(scales) || !finite(biases))
    throw new RangeError("Invalid bounded packed affine matrix");
  let count: number;
  let values: Float32Array;
  let indices: Uint32Array;
  if (input.kind === "projection") {
    count = input.count;
    if (!positiveInteger(count) || count > MAX_ROWS ||
        count * rows * columns > MAX_OPERATIONS || count * columns > MAX_MATRIX || count * rows > MAX_MATRIX ||
        !(input.values instanceof Float32Array) || input.values.length !== count * columns ||
        !finite(input.values))
      throw new RangeError("Invalid bounded projection input");
    values = new Float32Array(input.values);
    indices = new Uint32Array(1);
  } else if (input.kind === "embedding") {
    if (!(input.indices instanceof Uint32Array) || !positiveInteger(input.indices.length) ||
        input.indices.length > MAX_ROWS || input.indices.length * columns > MAX_MATRIX || input.indices.some((index) => index >= rows))
      throw new RangeError("Invalid bounded embedding input");
    count = input.indices.length;
    indices = new Uint32Array(input.indices);
    values = new Float32Array(1);
  } else {
    throw new TypeError("Unknown affine operator");
  }
  const outputLength = count * (input.kind === "embedding" ? columns : rows);
  return {
    dimensions: new Uint32Array([columns, rows, count, input.kind === "embedding" ? 1 : 0]),
    packed: new Uint32Array(packed), scales: new Float32Array(scales), biases: new Float32Array(biases),
    values, indices, outputLength, workgroups: Math.ceil(outputLength / GROUP),
  };
}
/** The same kernel reads packed words directly; no dense weight or hidden CPU path. */
export const AFFINE_OPERATOR_WGSL = `
struct Dimensions { columns:u32, rows:u32, count:u32, mode:u32 };
@group(0) @binding(0) var<uniform> dims: Dimensions;
@group(0) @binding(1) var<storage, read> packed: array<u32>;
@group(0) @binding(2) var<storage, read> scales: array<f32>;
@group(0) @binding(3) var<storage, read> biases: array<f32>;
@group(0) @binding(4) var<storage, read> values: array<f32>;
@group(0) @binding(5) var<storage, read> indices: array<u32>;
@group(0) @binding(6) var<storage, read_write> result: array<f32>;
fn affine(row:u32, column:u32) -> f32 {
  let word = packed[row * (dims.columns / 8u) + column / 8u];
  let nibble = (word >> ((column % 8u) * 4u)) & 15u;
  let block = row * (dims.columns / 64u) + column / 64u;
  return f32(nibble) * scales[block] + biases[block];
}
@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) id: vec3<u32>) {
  let index = id.x;
  if (dims.mode == 1u) {
    if (index >= dims.count * dims.columns) { return; }
    result[index] = affine(indices[index / dims.columns], index % dims.columns);
    return;
  }
  if (index >= dims.count * dims.rows) { return; }
  let row = index % dims.rows;
  let sample = index / dims.rows;
  var sum: f32 = 0.0;
  for (var column: u32 = 0u; column < dims.columns; column++) {
    sum += values[sample * dims.columns + column] * affine(row, column);
  }
  result[index] = sum;
}
`;
/** Unchanged absolute diagnostic tolerance; neither a model confidence claim nor a route admission. */
export function assessAffineOperatorParity(actual: Float32Array, expected: readonly number[]): {
  readonly maxAbsoluteDifference: number;
  readonly parity: boolean;
  readonly qualified: false;
} {
  if (!(actual instanceof Float32Array) || actual.length === 0 || actual.length !== expected.length ||
      !finite(actual) || !expected.every(Number.isFinite))
    throw new TypeError("Incomplete affine operator values");
  let maxAbsoluteDifference = 0;
  actual.forEach((value, index) => {
    maxAbsoluteDifference = Math.max(maxAbsoluteDifference, Math.abs(value - expected[index]));
  });
  return { maxAbsoluteDifference, parity: maxAbsoluteDifference <= AFFINE_OPERATOR_TOLERANCE, qualified: false };
}

/** Deliberately narrow native WebGPU port. No runtime selection or CPU implementation. */
interface ProbeBuffer {
  mapAsync(mode:number):Promise<void>;
  getMappedRange():ArrayBuffer;
  unmap():void;
  destroy():void;
}
interface ProbePipeline { getBindGroupLayout(index:number):unknown }
interface ProbePass {
  setPipeline(pipeline:ProbePipeline):void;
  setBindGroup(index:number,group:unknown):void;
  dispatchWorkgroups(count:number):void;
  end():void;
}
interface ProbeEncoder {
  beginComputePass():ProbePass;
  copyBufferToBuffer(source:ProbeBuffer,sourceOffset:number,destination:ProbeBuffer,destinationOffset:number,size:number):void;
  finish():unknown;
}
export interface AffineNativeDevice {
  readonly queue:{
    writeBuffer(buffer:ProbeBuffer,offset:number,data:ArrayBuffer):void;
    submit(commands:readonly unknown[]):void;
  };
  createBuffer(options:{size:number;usage:number}):ProbeBuffer;
  createShaderModule(options:{code:string}):unknown;
  createComputePipelineAsync(options:{layout:"auto";compute:{module:unknown;entryPoint:"main"}}):Promise<ProbePipeline>;
  createBindGroup(options:{layout:unknown;entries:readonly {binding:number;resource:{buffer:ProbeBuffer}}[]}):unknown;
  createCommandEncoder():ProbeEncoder;
}
const USAGE={mapRead:0x1,copySource:0x4,copyDestination:0x8,uniform:0x40,storage:0x80} as const;
/** The caller must supply and independently attest a native physical device.
 * Timings include real pipeline setup, upload, dispatch, copying and readback;
 * these are host elapsed times, not GPU timestamps or a model latency claim. */
export async function runNativeAffineOperator(
  device:AffineNativeDevice,
  matrix:AffineMatrix,
  input:AffineOperatorInput,
  clock:()=>number=()=>performance.now(),
):Promise<{readonly values:Float32Array;readonly setupMs:number;readonly elapsedMs:number;readonly totalMs:number;readonly qualified:false}> {
  const start=clock();
  const plan=prepareAffineOperator(matrix,input);
  const owned:ProbeBuffer[]=[];
  let mapped:ProbeBuffer|undefined;
  function allocate(size:number,usage:number):ProbeBuffer {
    const buffer=device.createBuffer({size,usage});
    owned.push(buffer);
    return buffer;
  }
  try {
    const pipeline=await device.createComputePipelineAsync({
      layout:"auto",compute:{module:device.createShaderModule({code:AFFINE_OPERATOR_WGSL}),entryPoint:"main"},
    });
    const payloads=[plan.dimensions,plan.packed,plan.scales,plan.biases,plan.values,plan.indices];
    const inputs=payloads.map((data,index)=>{
      const buffer=allocate(data.byteLength,(index===0?USAGE.uniform:USAGE.storage)|USAGE.copyDestination);
      device.queue.writeBuffer(buffer,0,new Uint8Array(data.buffer,data.byteOffset,data.byteLength).slice().buffer);
      return buffer;
    });
    const bytes=plan.outputLength*4;
    const output=allocate(bytes,USAGE.storage|USAGE.copySource);
    const readback=allocate(bytes,USAGE.mapRead|USAGE.copyDestination);
    const group=device.createBindGroup({
      layout:pipeline.getBindGroupLayout(0),
      entries:[...inputs,output].map((buffer,binding)=>({binding,resource:{buffer}})),
    });
    const queued=clock();
    const encoder=device.createCommandEncoder();
    const pass=encoder.beginComputePass();
    pass.setPipeline(pipeline);pass.setBindGroup(0,group);pass.dispatchWorkgroups(plan.workgroups);pass.end();
    encoder.copyBufferToBuffer(output,0,readback,0,bytes);
    device.queue.submit([encoder.finish()]);
    await readback.mapAsync(1);
    mapped=readback;
    const values=new Float32Array(readback.getMappedRange()).slice();
    const end=clock();
    if (values.length!==plan.outputLength||!finite(values)||![start,queued,end].every(Number.isFinite)||queued<start||end<queued)
      throw new TypeError("Invalid native affine output or clock");
    return {values,setupMs:queued-start,elapsedMs:end-queued,totalMs:end-start,qualified:false};
  } finally {
    try { mapped?.unmap(); }
    finally { for(const buffer of owned)buffer.destroy(); }
  }
}
