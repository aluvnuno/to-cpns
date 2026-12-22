const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {SaveQueue}=require('../static/queue.js');
const original=JSON.parse(fs.readFileSync(path.join(__dirname,'../private/sources/Bank_Latihan_SKD_450.json'),'utf8'));
const optionIds=original[0].options.map((_,i)=>String.fromCharCode(97+i));

test('HTTP LAN can queue edits without secure-context randomUUID',()=>{
  const vm=require('node:vm');
  const context=vm.createContext({module:{exports:{}},crypto:{getRandomValues:globalThis.crypto.getRandomValues.bind(globalThis.crypto)},Uint8Array});
  vm.runInContext(fs.readFileSync(path.join(__dirname,'../static/queue.js'),'utf8'),context);
  const Queue=context.module.exports.SaveQueue;
  const queue=new Queue([],()=>{},async()=>({revision:1}),()=>{});
  queue.add(0,optionIds[0],false,0,0);
  assert.equal(queue.length,1);assert.ok(queue.edits[0].mutation_id.length>=32);
});

test('lost ACK retains original mutation and retries before later edit',async()=>{
  let offline=true; let stored=[]; const revisions=[];
  const queue=new SaveQueue([],x=>{stored=JSON.parse(JSON.stringify(x));},async edit=>{
    if(offline)throw new Error('network unavailable');
    return {revision:edit.expected_revision+1};
  },(_,ack)=>revisions.push(ack.revision));
  queue.add(0,optionIds[0],false,0,0);
  const id=stored[0].mutation_id;
  queue.add(0,optionIds[1],true,0,0);
  await queue.flush();
  assert.equal(stored.length,2); assert.equal(stored[0].mutation_id,id);
  offline=false;
  const resumed=new SaveQueue(stored,x=>stored=JSON.parse(JSON.stringify(x)),async edit=>({revision:edit.expected_revision+1}),(_,ack)=>revisions.push(ack.revision));
  await resumed.flush(); assert.equal(stored.length,0); assert.deepEqual(revisions,[1,2]);
});

test('revision conflict stops queue without dropping edits',async()=>{
  let stored=[];
  const queue=new SaveQueue([],x=>stored=x,async()=>{throw Object.assign(new Error('conflict'),{status:409});},()=>{});
  queue.add(0,optionIds[0],true,0,0);
  await queue.flush(); assert.equal(queue.conflict,true); assert.equal(stored.length,1);
  queue.clear(); assert.equal(queue.length,0);
});
