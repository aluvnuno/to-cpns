/* Pending edits only: no questions, keys, weights or explanations are stored. */
class SaveQueue {
  constructor(edits,persist,send,acknowledge) {
    this.edits=edits; this.persist=persist; this.send=send; this.acknowledge=acknowledge;
    this.running=null; this.error=null; this.conflict=false;
  }
  get length(){return this.edits.length;}
  add(ordinal,selected_option_id,flagged,revision,current_index){
    const prior=this.edits.filter(e=>e.ordinal===ordinal).at(-1);
    this.edits.push({ordinal,selected_option_id,flagged,
      expected_revision:prior ? prior.expected_revision+1 : revision,
      mutation_id:Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join(''),current_index});
    this.persist(this.edits);
  }
  clear(){this.edits=[];this.error=null;this.conflict=false;this.persist(this.edits);}
  flush(){
    if(this.running)return this.running;
    if(this.conflict)return Promise.resolve();
    this.running=this.drain().finally(()=>{this.running=null;});
    return this.running;
  }
  async drain(){
    this.error=null;
    while(this.edits.length){
      const edit=this.edits[0];
      try{
        const ack=await this.send(edit);
        this.acknowledge(edit,ack);
        this.edits.shift();this.persist(this.edits);
      }catch(error){
        this.error=error;this.conflict=error.status===409;return;
      }
    }
  }
}
if(typeof module!=='undefined')module.exports={SaveQueue};
