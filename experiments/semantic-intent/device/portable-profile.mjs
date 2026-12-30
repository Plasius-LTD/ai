/** Frozen portable graph contract; no model, network or geometry generation at import. */
export const PORTABLE_RUNTIME=Object.freeze({id:'onnxruntime-web',version:'1.31.1',protocol:'semantic-query-scorer.v3'});
export const PORTABLE_INPUTS=Object.freeze(['tokens','query_positions','token_positions','rope_cos','rope_sin']);
// Exact Python float representations of the ORIGINAL NumPy F32 table:
// np.asarray(1e6**(-np.arange(0,64,2,dtype=np.float32)/64),dtype='<f4').
// SHA256 of its 128 little-endian F32 bytes:
// 027258b73dd83e39d59a8b0f6c40cda47f6fbd677ec63a8a21c92fa843010a04.
// Do not rederive with JavaScript powers or introduce a comparison tolerance.
export const PORTABLE_ROPE_FREQUENCIES=Object.freeze([
 1.0,0.6493816375732422,0.4216965138912201,0.2738419771194458,
 0.17782793939113617,0.11547819525003433,0.0749894231557846,0.04869675263762474,
 0.03162277489900589,0.02053525112569332,0.013335213996469975,0.00865964312106371,
 0.005623413249850273,0.0036517411936074495,0.0023713738191872835,0.0015399265103042126,
 0.0010000000474974513,0.0006493816035799682,0.0004216965171508491,0.00027384195709601045,
 0.00017782794020604342,0.00011547820031410083,0.00007498942431993783,0.000048696751036914065,
 0.00003162277789670043,0.000020535249859676696,0.00001333521413471317,0.00000865964284457732,
 0.00000562341347176698,0.000003651741280918941,0.0000023713737391517498,0.0000015399265294036013,
]);
export function isPortableGeometry(profile){
 return Boolean(profile&&profile.headDimension===64&&profile.ropeTheta===1000000&&profile.scoreLayout==='queries-column'&&Array.isArray(profile.ropeInverseFrequencies)&&profile.ropeInverseFrequencies.length===32&&PORTABLE_ROPE_FREQUENCIES.every((value,index)=>profile.ropeInverseFrequencies[index]===value));
}
