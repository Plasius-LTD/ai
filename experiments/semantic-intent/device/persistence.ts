/** Origin-private encrypted journal. IndexedDB transactions fence every writer against clear/key rotation. */
import { createDeviceJournal, type JournalRecord } from './journal.js';
interface KeyContext {epoch:string;key:CryptoKey}
interface KeyState {epoch:string;key?:CryptoKey}
export async function createBrowserJournal(factory: IDBFactory, options:{now?:()=>number;pendingLeaseMs?:number;retentionMs?:number;maxRecords?:number}={}) {
  const db=await new Promise<IDBDatabase>((resolve,reject)=>{
    const request=factory.open('device-analyst-private-v1',2);
    request.onupgradeneeded=()=>{for(const[name,config]of [['records',{keyPath:'id'}],['keys',undefined]] as const)if(!request.result.objectStoreNames.contains(name))request.result.createObjectStore(name,config);};
    request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(Error('JOURNAL_UNAVAILABLE'));request.onblocked=()=>reject(Error('JOURNAL_BLOCKED'));
  });
  db.onversionchange=()=>db.close();
  function transaction<T>(names:string[],mode:IDBTransactionMode,work:(tx:IDBTransaction,set:(value:T)=>void,deny:(code:string)=>void)=>void):Promise<T> {
    return new Promise((resolve,reject)=>{
      let value:T;let tx:IDBTransaction;let failure='JOURNAL_UNAVAILABLE';
      const deny=(code:string)=>{failure=code;tx.abort();};
      try {tx=db.transaction(names,mode);tx.oncomplete=()=>resolve(value);tx.onabort=tx.onerror=()=>reject(Error(failure));work(tx,next=>{value=next;},deny);} catch {reject(Error('JOURNAL_UNAVAILABLE'));}
    });
  }
  const readKey=()=>transaction<KeyState|CryptoKey|undefined>(['keys'],'readonly',(tx,set)=>{const request=tx.objectStore('keys').get('journal');request.onsuccess=()=>set(request.result);});
  async function keyContext():Promise<KeyContext>{
    const state=await transaction<KeyState>(['keys'],'readwrite',(tx,set)=>{const store=tx.objectStore('keys');const request=store.get('journal');request.onsuccess=()=>{const current=request.result as KeyState|CryptoKey|undefined;if(current&&'epoch' in current){set(current);return;}const initial={epoch:crypto.randomUUID(),...(current?{key:current}:{})};store.put(initial,'journal');set(initial);};});
    if(state.key)return {epoch:state.epoch,key:state.key};
    // Persist the epoch before generating a key. Clear rotates even an empty key state.
    const candidate=await crypto.subtle.generateKey({name:'AES-GCM',length:256},false,['encrypt','decrypt']);
    return transaction<KeyContext>(['keys'],'readwrite',(tx,set,deny)=>{const store=tx.objectStore('keys');const request=store.get('journal');request.onsuccess=()=>{const current=request.result as KeyState|undefined;if(!current||current.epoch!==state.epoch){deny('JOURNAL_STALE_EPOCH');return;}const context={epoch:current.epoch,key:current.key??candidate};store.put(context,'journal');set(context);};});
  }
  const keyForEpoch=async(epoch:string)=>{const context=await readKey();if(!context||!('epoch' in context)||context.epoch!==epoch||!context.key)throw Error('JOURNAL_STALE_EPOCH');return context.key;};
  return createDeviceJournal({...options,key:async()=>(await keyContext()).key,keyContext,keyForEpoch,storage:{
    list:()=>transaction<JournalRecord[]>(['records'],'readonly',(tx,set)=>{const r=tx.objectStore('records').getAll();r.onsuccess=()=>set(r.result as JournalRecord[]);}),
    put:(record,condition)=>transaction<void>(['records','keys'],'readwrite',(tx,_set,deny)=>{
      const keys=tx.objectStore('keys');const records=tx.objectStore('records');const context=keys.get('journal');
      context.onsuccess=()=>{if(!context.result||context.result.epoch!==record.epoch){deny('JOURNAL_STALE_EPOCH');return;}const previous=records.get(record.id);previous.onsuccess=()=>{
        if(condition.kind==='replace'){if(!previous.result||previous.result.revision!==condition.revision){deny('JOURNAL_CONFLICT');return;}records.put(record);}
        else{if(previous.result){deny('DUPLICATE_REQUEST');return;}const count=records.count();count.onsuccess=()=>{if(count.result>=condition.maximum){deny('JOURNAL_CAPACITY');return;}records.add(record);};}
      };};
    }),
    delete:(id,revision,epoch)=>transaction<void>(['records','keys'],'readwrite',(tx,_set,deny)=>{const keys=tx.objectStore('keys');const context=keys.get('journal');context.onsuccess=()=>{if(epoch&&context.result?.epoch!==epoch){deny('JOURNAL_STALE_EPOCH');return;}const records=tx.objectStore('records');const previous=records.get(id);previous.onsuccess=()=>{if(previous.result&&previous.result.revision===revision)records.delete(id);};};}),
    clear:()=>transaction<void>(['records','keys'],'readwrite',tx=>{tx.objectStore('records').clear();const keys=tx.objectStore('keys');keys.clear();keys.put({epoch:crypto.randomUUID()},'journal');}),
  }});
}
