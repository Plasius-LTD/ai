import{describe,it,expect}from'vitest';
import{prepareDevicePacket,packDevicePacket,selectDeviceFields,literalMentionContext,DEVICE_FIELD_MENUS,createDeviceExamplePacket}from'../experiments/semantic-intent/device/protocol.js';
export function packet(){const resources=['heat','cold'];const body={vocabulary:{resources,targetPolicies:{Mira:{kind:'name',value:'Mira'},Soren:{kind:'name',value:'Soren'}}},characterContext:{facts:{privateWorldFact:'unchanged'}},originalRequest:'old'};return{version:'semantic-factors.v1',requestId:'synthetic',context:'Unchanged prefix\n'+JSON.stringify(body),groups:Object.entries(DEVICE_FIELD_MENUS).map(([id,choices])=>({id,choices:id==='resource'?resources:id==='forbidden'?['none',...resources]:[...choices]})),maxTokens:4096,budgetMs:250};}
it('provides a synthetic usable default packet without gold or hidden world facts',()=>{const p=createDeviceExamplePacket();expect(()=>prepareDevicePacket(p,'Create heat near Mira.',250)).not.toThrow();expect(p.context).toContain('synthetic');expect(p).not.toHaveProperty('gold');});
describe('exact best packet segments without model execution',()=>{
 it('changes only request string while preserving full context, groups and limits',()=>{const p=packet(),before=structuredClone(p);const result=prepareDevicePacket(p,'Use heat on Mira.',100);expect(p).toEqual(before);expect(result.context).toContain('"privateWorldFact":"unchanged"');expect(result.groups).toEqual(p.groups);expect(result.budgetMs).toBe(100);expect(result.context).toContain('"originalRequest":"Use heat on Mira."');});
 it('matches neutral literal metadata and codepoint offsets including Pythoncase exceptions',()=>{const p=prepareDevicePacket(packet(),'😀 MİRA heat heatſ İ ı',250);const context=literalMentionContext(p.context);expect(context).toContain('"identity":"Mira","start":2,"text":"MİRA"');expect(context).toContain('"identity":"heat","start":7,"text":"heat"');expect(context).not.toContain('"text":"heatſ"');});
 it('encodes complete context then unchanged querystrings and never truncates',async()=>{const p=prepareDevicePacket(packet(),'synthetic',250),segments:string[]=[];const packed=await packDevicePacket(p,async text=>{segments.push(text);return[1,2];});expect(segments[1]).toBe('\nField mode: act. Correct?');expect(packed.queryPositions.at(-1)).toBe(packed.tokens.length-1);expect(packed.ranges).toHaveLength(11);await expect(packDevicePacket({...p,maxTokens:2},async()=>[1,2])).rejects.toThrow();});
 it('retains permuted field and choiceorder exactly as Pythonprotocol',async()=>{const p=packet();p.groups.reverse();for(const g of p.groups)g.choices.reverse();const prepared=prepareDevicePacket(p,'new',250),segments:string[]=[];await packDevicePacket(prepared,async s=>{segments.push(s);return[1];});expect(prepared.groups).toEqual(p.groups);expect(segments[1]).toBe('\nField unresolved: unknown. Correct?');const scores=p.groups.flatMap(g=>g.choices.map((_,i)=>-i));expect(selectDeviceFields(p,scores).unresolved).toBe('unknown');});
 it('validates all11 exactmenus, bounds, scalaridentity and exact ties',()=>{for(const bad of[{...packet(),gold:'hidden'},{...packet(),groups:packet().groups.slice(1)},{...packet(),maxTokens:4097}])expect(()=>prepareDevicePacket(bad,'x',250)).toThrow();const p=prepareDevicePacket(packet(),'x',250);expect(()=>selectDeviceFields(p,Array(p.groups.reduce((n,g)=>n+g.choices.length,0)).fill(1))).toThrow('unresolved');const scores=p.groups.flatMap(g=>g.choices.map((_,i)=>-i));expect(selectDeviceFields(p,scores).mode).toBe('act');expect(()=>prepareDevicePacket(p,'\ud800',250)).toThrow();});
});

describe('malformed packet, Unicode and complete-segment guards',()=>{
 const changeBody=(mutate:(b:Record<string,unknown>)=>void)=>{const p=packet(),b=JSON.parse(p.context.slice(p.context.indexOf('{')));mutate(b);p.context='Prefix\n'+JSON.stringify(b);return p;};
 it('rejects nonobjects, missing structured contexts and invalid visible vocabularies',()=>{
  const bad:unknown[]=[null,[],{...packet(),context:'no structured body'},{...packet(),context:'prefix {bad'},changeBody(b=>{b.originalRequest=3;}),changeBody(b=>{delete b.characterContext;}),changeBody(b=>{b.vocabulary=null;}),changeBody(b=>{(b.vocabulary as Record<string,unknown>).resources=[];}),changeBody(b=>{(b.vocabulary as Record<string,unknown>).resources=['heat','heat'];}),changeBody(b=>{(b.vocabulary as Record<string,unknown>).targetPolicies=null;})];
  for(const input of bad)expect(()=>prepareDevicePacket(input,'x',250)).toThrow();
 });
 it('rejects unknown, duplicate or malformed field menus and choice budgets',()=>{
  for(const mutate of[(p:ReturnType<typeof packet>)=>{p.groups[0]!.id='unknown';},(p:ReturnType<typeof packet>)=>{p.groups[0]!.id=p.groups[1]!.id;},(p:ReturnType<typeof packet>)=>{p.groups[0]!.choices=['act','act'];},(p:ReturnType<typeof packet>)=>{p.groups[0]!.choices=['act','invalid'];}]){const p=packet();mutate(p);expect(()=>prepareDevicePacket(p,'x',250)).toThrow();}
  const resources=Array.from({length:150},(_,i)=>'r'+i),p=changeBody(b=>{(b.vocabulary as Record<string,unknown>).resources=resources;});p.groups.find(g=>g.id==='resource')!.choices=resources;p.groups.find(g=>g.id==='forbidden')!.choices=['none',...resources];expect(()=>prepareDevicePacket(p,'x',250)).toThrow('choice-cap');
  const long=changeBody(b=>{(b.vocabulary as Record<string,unknown>).resources=['x'.repeat(1025),'cold'];});expect(()=>prepareDevicePacket(long,'x',250)).toThrow();
 });
 it('preserves escaped strings and whitespace, rejects duplicate original requests and both malformed surrogate forms',()=>{
  const p=packet(),b=JSON.parse(p.context.slice(p.context.indexOf('{')));b.originalRequest='quoted "old"';p.context='Prefix\n'+JSON.stringify(b,null,2);const result=prepareDevicePacket(p,'new "quoted" 😀',250);expect(JSON.parse(result.context.slice(result.context.indexOf('{'))).originalRequest).toBe('new "quoted" 😀');
  expect(prepareDevicePacket(p,b.originalRequest,250).context).toBe(p.context);
  const duplicate=packet();duplicate.context=duplicate.context.replace('"originalRequest":"old"','"originalRequest":"first","originalRequest":"old"');expect(()=>prepareDevicePacket(duplicate,'new',250)).toThrow();
  for(const text of['\udc00','\ud800x'])expect(()=>prepareDevicePacket(packet(),text,250)).toThrow('unicode');
  for(const budget of[0,251,NaN])expect(()=>prepareDevicePacket(packet(),'x',budget)).toThrow();expect(()=>prepareDevicePacket(packet(),'',250)).toThrow();
 });
 it('preserves all overlapping and case-distinct mentions without semantic roles',()=>{
  const p=changeBody(b=>{(b.vocabulary as Record<string,unknown>).resources=['HEAT','heat','heat-mist','k','s'];b.originalRequest='heat-mist K ſ';});const result=literalMentionContext(p.context);const metadata=JSON.parse(result.split('\n')[1]!);expect(metadata.knownLiteralMentions).toEqual(expect.arrayContaining([{end:4,identity:'HEAT',start:0,text:'heat'},{end:4,identity:'heat',start:0,text:'heat'},{end:9,identity:'heat-mist',start:0,text:'heat-mist'},{end:11,identity:'k',start:10,text:'K'},{end:13,identity:'s',start:12,text:'ſ'}]));
 });
 it('rejects empty, invalid and oversized segment encodings and incomplete score vectors',async()=>{
  for(const ids of[[],[-1],[NaN],Array(4097).fill(1)])await expect(packDevicePacket(packet(),async()=>ids)).rejects.toThrow('encoding');
  await expect(packDevicePacket(packet(),async()=>[1],()=>{throw Error('deadline');})).rejects.toThrow('deadline');
  for(const scores of[[],[NaN],[Infinity]])expect(()=>selectDeviceFields(packet(),scores)).toThrow('scores');
 });
});
