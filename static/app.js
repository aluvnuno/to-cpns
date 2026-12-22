'use strict';
const $=id=>document.getElementById(id);
const make=(tag,text,className)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(className)e.className=className;return e;};
const apiOrigin=document.querySelector('meta[name="skd-api-origin"]')?.content||'';
const profileStorageKey='to-cpns-browser-token';
let browserToken=apiOrigin?localRead(profileStorageKey,''):'';
let csrf='',config=null,exam=null,queue=null,index=0,review=[],activeId=null,clockBase=null,view='home',retryDelay=2000,nextRetry=0,timeoutBusy=false;
function notice(message){$('notice').textContent=message||'';$('notice').hidden=!message;}
function show(name){view=name;for(const v of ['login','home','exam','result'])$(v+'-view').hidden=v!==name;}
async function api(path,method='GET',data){
  const headers={};
  if(apiOrigin){
    if(browserToken)headers.Authorization='Bearer '+browserToken;
  }else if(method!=='GET')headers['X-CSRF-Token']=csrf;
  if(data!==undefined)headers['Content-Type']='application/json';
  let response;try{response=await fetch(apiOrigin+path,{method,headers,credentials:apiOrigin?'omit':'same-origin',body:data===undefined?undefined:JSON.stringify(data)});}catch{throw new Error('Koneksi terputus. Perubahan masih menunggu penyimpanan.');}
  const value=await response.json();if(!response.ok)throw Object.assign(new Error(value.error||'Permintaan gagal.'),{status:response.status});return value;
}
async function attempt(action){try{await action();}catch(error){notice(error.message);if(error.status===401&&!apiOrigin){show('login');}else if(error.status===410){queue?.clear();await home();}}}
function localRead(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback;}catch{return fallback;}}
function localWrite(key,value){try{localStorage.setItem(key,JSON.stringify(value));}catch{notice('Penyimpanan browser tidak tersedia. Tetap buka tab sampai server mengonfirmasi penyimpanan.');}}
function pendingKey(sid){return 'skd-pending-'+sid;}
function setClock(s){clockBase={now:s.server_now,at:performance.now()};}
function dates(epoch){return new Date(epoch*1000).toLocaleString('id-ID',{dateStyle:'medium',timeStyle:'short'});}
function modeLabel(mode){return config?.modes[mode]?.label||mode;}

async function bootstrap(){
  const auth=await api('/api/auth');
  if(apiOrigin){browserToken=auth.browser_token;localWrite(profileStorageKey,browserToken);}
  csrf=auth.csrf;$('logout').hidden=!auth.password_required;
  if(!auth.authenticated){show('login');return;}await home();
}
async function home(){
  if(queue?.length){await flush();if(queue.length){notice('Masih ada perubahan menunggu simpan. Selesaikan penyimpanan atau konflik terlebih dahulu.');return;}}
  let participant;
  [config,review,participant]=await Promise.all([api('/api/config'),api('/api/sessions'),api('/api/participant')]);
  $('participant-form').hidden=!!participant.name;
  $('participant-display').textContent=participant.name?'Peserta: '+participant.name:'';
  $('start-form').hidden=!participant.name;
  $('bank-counts').replaceChildren(...Object.entries(config.counts).map(([cat,count])=>{const pill=make('div',cat,'bank-pill');pill.append(make('strong',count+' aktif'));return pill;}));
  $('audit-status').textContent=config.audit_status;
  const active=review.find(s=>s.status==='active');activeId=active?.id||null;
  $('resume-button').hidden=!active;
  $('start-button').textContent=active?'Reset & mulai sesi baru':'Mulai ujian sekarang →';
  renderAnalysis(review);
  $('start-button').disabled=!config.bank_version;
  const history=$('history');history.replaceChildren();
  if(!review.length)history.append(make('p','Belum ada sesi. Mulai latihan pertama Anda; progres dan hasil akan tersimpan di sini.','empty-history'));
  for(const s of review){
    const row=make('div',undefined,'history-item'),info=make('div');
    info.append(make('strong',modeLabel(s.mode)),make('small',dates(s.started_at)),make('small',`${s.status==='active'?'Sedang dikerjakan':s.status==='expired'?'Waktu habis':'Selesai'} · ${Math.floor(s.elapsed_seconds/60)} menit · ${s.bank_version}`));
    const button=make('button',s.result?`${s.result.total}/${s.result.maximum} →`:'Lanjutkan →');button.addEventListener('click',()=>attempt(()=>openExam(s.id)));
    row.append(info,button);history.append(row);
  }
  exam=null;queue=null;$('catalog').hidden=false;$('setup').hidden=true;show('home');
  await loadLeaderboard();
}
let leaderboardRequest=0;
async function loadLeaderboard(){
  const request=++leaderboardRequest,mode=$('leaderboard-mode').value;
  const status=$('leaderboard-status'),table=$('leaderboard-table'),rows=$('leaderboard-rows');
  table.hidden=true;status.textContent='Memuat peringkat…';
  let entries;
  try{entries=await api('/api/leaderboard?mode='+mode);}
  catch{
    if(request===leaderboardRequest)status.textContent='Peringkat gagal dimuat. Tekan Perbarui untuk mencoba lagi.';
    return;
  }
  if(request!==leaderboardRequest)return;
  const maximum=Object.values(config.modes[mode].quotas).reduce((total,count)=>total+count*5,0);
  rows.replaceChildren(...entries.map(entry=>{
    const row=make('tr');
    row.append(make('td',String(entry.rank)),make('td',entry.name),make('td',entry.score+'/'+maximum));
    return row;
  }));
  table.hidden=!entries.length;
  status.textContent=entries.length?'':'Belum ada hasil untuk paket ini.';
}
function renderAnalysis(history){
  const completed=history.filter(session=>session.result);
  const scores=completed.map(({result})=>100*result.total/result.maximum);
  const average=values=>values.reduce((sum,value)=>sum+value,0)/values.length;
  const percent=value=>value.toLocaleString('id-ID',{maximumFractionDigits:1})+'%';
  const overall=$('overall-stats'), subtests=$('subtest-stats');
  overall.replaceChildren(make('p',completed.length+' tryout selesai'));
  subtests.replaceChildren();
  if(!completed.length)return;
  overall.append(make('p',`Rata-rata ${percent(average(scores))} · Terbaik ${percent(Math.max(...scores))} · Terakhir ${percent(scores[0])}`),
    make('p',`${completed.filter(session=>session.result.meets_target).length} sesi memenuhi target paket`));
  const grid=make('dl',undefined,'analysis-grid');
  for(const category of ['TWK','TIU','TKP']){
    const values=completed.map(({result})=>result.categories[category]);
    grid.append(make('dt','Rata-rata '+category),make('dd',percent(average(values.map(value=>100*value.score/value.maximum)))));
  }
  subtests.append(grid);
}
async function openExam(sid){
  exam=await api('/api/sessions/'+sid);setClock(exam);notice('');
  if(exam.status!=='active'){await results(exam);return;}
  const stored=localRead(pendingKey(sid),[]);
  const pending=Array.isArray(stored)?stored.filter(e=>Number.isInteger(e.ordinal)&&exam.questions[e.ordinal]&&typeof e.mutation_id==='string'):[];
  queue=new SaveQueue(pending,edits=>localWrite(pendingKey(sid),edits),edit=>api(`/api/sessions/${sid}/answers/${edit.ordinal}`,'PATCH',edit),
    (edit,ack)=>{exam.questions[edit.ordinal].revision=ack.revision;});
  for(const edit of pending){exam.questions[edit.ordinal].selected_option_id=edit.selected_option_id;exam.questions[edit.ordinal].flagged=edit.flagged;}
  const last=localRead('skd-position-'+sid,exam.current_index);index=Math.min(exam.questions.length-1,Math.max(0,Number.isInteger(last)?last:0));
  $('navigator').open=matchMedia('(min-width: 760px)').matches;
  show('exam');renderQuestion();await flush();tick();
}
function questionFigure(figure){
  const image=make('img',undefined,'question-figure');
  image.src=figure.src;
  image.alt=figure.alt;
  return image;
}
function renderQuestion(focus=false){
  const q=exam.questions[index];$('exam-mode').textContent=modeLabel(exam.mode);$('exam-title').textContent='Simulasi CAT SKD';$('subtest').textContent=categoryNames[q.category];
  $('question-number').textContent=`SOAL ${index+1} DARI ${exam.questions.length}`;$('question').textContent=q.question;
  const figure=$('question-figure');
  figure.replaceChildren();
  if(q.figure)figure.append(questionFigure(q.figure));
  const options=$('options');options.replaceChildren();
  q.options.forEach((o,i)=>{const label=make('label',undefined,'answer-option'),radio=make('input');radio.type='radio';radio.name='answer';radio.value=o.id;radio.checked=q.selected_option_id===o.id;
    const text=make('span'),letter=make('b',String.fromCharCode(65+i));text.textContent=o.text;label.append(radio,letter,text);
    radio.addEventListener('change',()=>editQuestion(o.id,q.flagged));options.append(label);});
  $('category-nav').replaceChildren(...['TWK','TIU','TKP'].map(cat=>{const button=make('button',cat);button.addEventListener('click',()=>navigate(exam.questions.findIndex(q=>q.category===cat)));return button;}));
  updateMeta();if(focus)$('question').focus();
}
function updateMeta(){
  if(!exam||view!=='exam')return;
  $('next').disabled=exam.questions[index].selected_option_id===null;
  const answered=exam.questions.filter(q=>q.selected_option_id!==null).length;
  $('progress-text').textContent=`${answered}/${exam.questions.length} terjawab`;$('progress').max=exam.questions.length;$('progress').value=answered;
  $('question-grid').replaceChildren(...exam.questions.map((q,i)=>{const suffix=q.selected_option_id!==null?' ✓':' ○';const b=make('button',String(i+1)+suffix);
    b.className=[q.selected_option_id!==null?'answered':'',index===i?'current':''].join(' ');b.setAttribute('aria-label',`Soal ${i+1}, ${q.selected_option_id!==null?'terjawab':'kosong'}`);
    if(i===index)b.setAttribute('aria-current','true');b.addEventListener('click',()=>navigate(i));return b;}));
  const status=queue?.conflict?'Konflik · belum tersimpan':queue?.error?'Gagal · menunggu coba ulang':queue?.length?'Menyimpan…':'Tersimpan ✓';
  $('save-status').textContent=status;$('conflict-box').hidden=!(queue?.error||queue?.conflict);
  $('keep-mine').hidden=!queue?.conflict;
}
function editQuestion(answer,flag){
  const q=exam.questions[index];q.selected_option_id=answer;q.flagged=flag;
  queue.add(index,answer,flag,q.revision,index);updateMeta();attempt(flush);
}
function stepQuestion(direction){
  const count=exam.questions.length;
  navigate((index+direction+count)%count);
}
function navigate(next){
  if(next<0||next>=exam.questions.length)return;
  index=next;localWrite('skd-position-'+exam.id,index);
  const q=exam.questions[index];queue.add(index,q.selected_option_id,q.flagged,q.revision,index);
  renderQuestion(true);attempt(flush);
}
async function flush(){
  if(!queue)return;updateMeta();await queue.flush();
  if(queue.error?.status===410)throw queue.error;
  if(queue.error){nextRetry=performance.now()+retryDelay;retryDelay=Math.min(retryDelay*2,30000);}else retryDelay=2000;
  updateMeta();
}
async function resolveConflict(keep){
  if(!queue||queue.running)return;
  const desired=new Map(queue.edits.map(e=>[e.ordinal,{answer:e.selected_option_id,flagged:e.flagged}]));
  if(!confirm(keep?'Gunakan perubahan lokal Anda setelah memuat versi server terbaru?':'Buang perubahan yang belum dikonfirmasi dan gunakan jawaban dari server?'))return;
  const fresh=await api('/api/sessions/'+exam.id);
  queue.clear();exam=fresh;setClock(fresh);
  if(fresh.status!=='active'){notice('Sesi sudah berakhir. Perubahan setelah batas waktu tidak diterima.');await results(fresh);return;}
  if(keep)for(const [ordinal,want] of desired){const q=exam.questions[ordinal];q.selected_option_id=want.answer;q.flagged=want.flagged;queue.add(ordinal,want.answer,want.flagged,q.revision,index);}
  renderQuestion();await flush();
}
async function syncClock(){
  if(view!=='exam'||timeoutBusy)return;
  const fresh=await api('/api/sessions/'+exam.id);setClock(fresh);
  if(fresh.status!=='active'){const lost=queue?.length;queue?.clear();if(lost)notice('Ujian berakhir dengan jawaban terakhir yang dikonfirmasi server. Perubahan tertunda tidak dihitung.');await results(fresh);}
}
function tick(){
  if(view!=='exam'||!exam)return;
  if(exam.deadline_at===null){$('timer').textContent='Tanpa timer';$('timer-warning').textContent='';return;}
  const now=clockBase.now+(performance.now()-clockBase.at)/1000,remaining=Math.max(0,Math.ceil(exam.deadline_at-now));
  $('timer').textContent=`${String(Math.floor(remaining/60)).padStart(2,'0')}:${String(remaining%60).padStart(2,'0')}`;
  $('timer-warning').textContent=remaining<=300?'Sisa waktu ≤5 menit':remaining<=600?'Sisa waktu ≤10 menit':'';
  if(!remaining&&!timeoutBusy){timeoutBusy=true;attempt(async()=>{try{const s=await api('/api/sessions/'+exam.id);if(s.status!=='active'){const lost=queue?.length;queue?.clear();if(lost)notice('Waktu habis. Jawaban yang belum dikonfirmasi tidak dihitung.');await results(s);}else setClock(s);}finally{timeoutBusy=false;}});}
}
function reviewRender(){
  const category=$('review-category').value,filter=$('review-filter').value;const list=$('review-list');list.replaceChildren();
  const visible=review.filter(q=>(category==='all'||q.category===category)&&(filter==='all'||filter==='blank'&&q.selected_option_id===null||filter==='optimal'&&q.earned===5||filter==='suboptimal'&&q.selected_option_id!==null&&q.earned<5));
  for(const q of visible){
    const detail=make('details',undefined,'review-question');const state=q.selected_option_id===null?'Kosong':q.earned===5?(q.category==='TKP'?'Optimal':'Benar'):(q.category==='TKP'?'Belum optimal':'Salah');
    detail.append(make('summary',`${q.ordinal+1}. ${q.category} · ${q.topic} · ${state} · ${q.earned}/5`),make('h3',q.question));
    if(q.figure)detail.append(questionFigure(q.figure));
    q.options.forEach((o,i)=>{let label=`${String.fromCharCode(65+i)}. ${o.text}`;
      if(q.category==='TKP')label+=` · ${o.points} poin`;
      if(o.id===q.selected_option_id)label+=' · Jawaban Anda';if(o.id===q.best_option_id)label+=' · '+(q.category==='TKP'?'Pilihan optimal':'Kunci');
      if(o.reason)label+='\n'+o.reason;
      detail.append(make('p',label,'review-option'+(o.id===q.best_option_id?' best':'')+(o.id===q.selected_option_id?' chosen':'')));});
    detail.append(make('div',q.explanation,'explanation'));
    const source=q.source||{};detail.append(make('p',`${source.file||'Bank sumber'}${source.page?' · halaman '+source.page:''} · ${source.provenance||'Asal belum terverifikasi'}`,'small muted'));
    list.append(detail);
  }
  if(!visible.length)list.append(make('p','Tidak ada jawaban pada filter ini.','muted'));
}
async function results(s){
  exam=s;review=await api('/api/sessions/'+s.id+'/review');show('result');
  const result=s.result,summary=$('result-summary');summary.replaceChildren();
  const score=make('p',undefined,'score');score.append(document.createTextNode(String(result.total)),make('small',' / '+result.maximum));
  const details=$('result-details');details.replaceChildren();
  for(const [label,value] of [['Paket',modeLabel(s.mode)],['Mulai',dates(s.started_at)],['Selesai',dates(s.finalized_at)],['Durasi',Math.floor((s.finalized_at-s.started_at)/60)+' menit']]){
    details.append(make('dt',label),make('dd',value));
  }
  summary.append(make('strong','Skor Anda'),score,
    make('p',(result.meets_target?'Memenuhi ':'Belum memenuhi ')+result.target_label.toLowerCase()),make('p','Status simulasi, bukan keputusan kelulusan resmi CPNS.','small muted'));
  const grid=make('div',undefined,'scores-grid');for(const [cat,stats] of Object.entries(result.categories)){const card=make('div',undefined,'score-card');card.append(make('span',cat),make('strong',`${stats.score}/${stats.maximum}`),make('small','Target '+result.targets[cat]),make('small',`${stats.optimal} ${cat==='TKP'?'optimal':'benar'} · ${stats.suboptimal} ${cat==='TKP'?'belum optimal':'salah'} · ${stats.blank} kosong`));grid.append(card);}summary.append(grid);
  const topics=$('topic-results');topics.replaceChildren();for(const t of result.topics){const row=make('div',`${t.category} · ${t.topic}: ${t.score}/${t.maximum} (${t.percentage}%)`,'topic-row');row.append(make('small',`${t.count} soal${t.small_sample?' · Sampel kecil; belum cukup untuk kesimpulan kuat.':''}`));topics.append(row);}
  $('weak-topics').replaceChildren(...result.weak_topics.map(t=>make('p',`Ulangi materi ${t.topic} (${t.category}). Pelajari ${t.count} pembahasan pada paket ini; skor ${t.percentage}%.`)));
  if(!result.weak_topics.length)$('weak-topics').append(make('p','Belum cukup soal per topik untuk menentukan prioritas.'));
  $('review-category').value='all';$('review-filter').value='all';reviewRender();
}
$('login-form').addEventListener('submit',e=>{e.preventDefault();attempt(async()=>{const auth=await api('/api/login','POST',{password:$('password').value});csrf=auth.csrf;$('password').value='';notice('');await home();});});
$('home-button').addEventListener('click',()=>attempt(home));
$('logout').addEventListener('click',()=>attempt(async()=>{if(queue?.length){await flush();if(queue.length)throw new Error('Simpan perubahan sebelum keluar.');}await api('/api/logout','POST',{});exam=null;queue=null;await bootstrap();}));
$('participant-form').addEventListener('submit',e=>{
  e.preventDefault();
  const button=e.currentTarget.querySelector('button[type=submit]');
  button.disabled=true;
  attempt(async()=>{
    try{
      await api('/api/participant','POST',{name:$('participant-name').value});
      notice('');
      await home();
    }finally{button.disabled=false;}
  });
});
$('leaderboard-mode').addEventListener('change',loadLeaderboard);
$('refresh-leaderboard').addEventListener('click',loadLeaderboard);
$('start-form').addEventListener('submit',e=>{
  e.preventDefault();
  const button=$('start-button'),mode=$('setup').dataset.mode,replaceId=activeId;
  if(button.disabled||!mode)return;
  if(replaceId&&!confirm('Reset sesi aktif dan mulai sesi baru? Jawaban pada sesi aktif akan dilepas. Riwayat tryout yang selesai tetap tersimpan.'))return;
  button.disabled=true;
  attempt(async()=>{
    try{
      const next=await api('/api/sessions','POST',{mode,timer_enabled:$('timer-enabled').checked,
        accessible:mode==='standard'&&$('accessible').checked,replace_id:replaceId});
      if(replaceId){
        localWrite(pendingKey(replaceId),[]);
        localWrite('skd-position-'+replaceId,null);
      }
      await openExam(next.id);
    }finally{button.disabled=!config.bank_version;}
  });
});
const categoryNames={TWK:'Tes Wawasan Kebangsaan',TIU:'Tes Intelegensia Umum',TKP:'Tes Karakteristik Pribadi'};
document.querySelectorAll('[data-mode]').forEach(button=>button.addEventListener('click',()=>{
  const mode=button.dataset.mode, standard=mode==='standard';
  $('setup').dataset.mode=mode;
  $('package-title').textContent=modeLabel(mode);
  $('materials').replaceChildren();
  for(const [cat,n] of Object.entries(config.modes[mode].quotas)){
    $('materials').append(make('dt',categoryNames[cat]+' ('+cat+')'),make('dd',n+' soal'));
  }
  $('accessible-row').hidden=!standard;
  $('catalog').hidden=true;$('setup').hidden=false;$('package-title').focus();
}));
$('back-catalog').addEventListener('click',()=>{
  $('setup').hidden=true;$('catalog').hidden=false;
  document.querySelector('#catalog [data-mode="'+$('setup').dataset.mode+'"]').focus();
});
$('resume-button').addEventListener('click',()=>attempt(()=>openExam(activeId)));
$('previous').addEventListener('click',()=>stepQuestion(-1));$('next').addEventListener('click',()=>stepQuestion(1));
$('find-blank').addEventListener('click',()=>{const order=[...exam.questions.keys()].map(n=>(index+1+n)%exam.questions.length);const next=order.find(i=>exam.questions[i].selected_option_id===null);if(next!==undefined)navigate(next);else notice('Seluruh soal sudah terjawab.');});
$('skip-question').addEventListener('click',()=>stepQuestion(1));
$('retry-save').addEventListener('click',()=>attempt(flush));$('reload-server').addEventListener('click',()=>attempt(()=>resolveConflict(false)));$('keep-mine').addEventListener('click',()=>attempt(()=>resolveConflict(true)));
$('finish-button').addEventListener('click',()=>{const blanks=exam.questions.filter(q=>q.selected_option_id===null).length;$('submit-summary').textContent=`${exam.questions.length-blanks} terjawab · ${blanks} kosong.`;$('blank-confirm-row').hidden=!blanks;$('blank-confirm').checked=false;$('submit-dialog').showModal();});
$('cancel-submit').addEventListener('click',()=>$('submit-dialog').close());
$('confirm-submit').addEventListener('click',()=>attempt(async()=>{const blank=exam.questions.some(q=>q.selected_option_id===null);if(blank&&!$('blank-confirm').checked)throw new Error('Centang konfirmasi untuk mengakhiri sesi dengan soal kosong.');$('confirm-submit').disabled=true;try{await flush();if(queue.length)throw new Error('Perubahan belum tersimpan. Selesaikan penyimpanan atau konflik terlebih dahulu.');const s=await api('/api/sessions/'+exam.id+'/submit','POST',{allow_blank:blank});$('submit-dialog').close();queue.clear();await results(s);}finally{$('confirm-submit').disabled=false;}}));
$('review-category').addEventListener('change',reviewRender);$('review-filter').addEventListener('change',reviewRender);
setInterval(()=>{tick();if(view==='exam'&&queue?.length&&!queue.conflict&&!queue.running&&performance.now()>=nextRetry)attempt(flush);},1000);
setInterval(()=>{if(view==='exam')attempt(syncClock);},30000);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'&&view==='exam')attempt(syncClock);});
window.addEventListener('online',()=>{if(view==='exam')attempt(flush);});
window.addEventListener('beforeunload',e=>{if(queue?.length){e.preventDefault();e.returnValue='';}});
attempt(bootstrap);
