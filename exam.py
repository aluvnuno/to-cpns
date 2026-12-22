"""Per-browser profiles, short SQLite transactions, immutable question snapshots."""
import json
import random
import secrets
import sqlite3
import time
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

MODES = {
    'standard': dict(label='SKD standar', quotas={'TWK':30,'TIU':35,'TKP':45}, seconds=6000, targets={'TWK':65,'TIU':80,'TKP':166}),
    'short': dict(label='Latihan singkat', quotas={'TWK':20,'TIU':20,'TKP':20}, seconds=3300, targets={'TWK':45,'TIU':50,'TKP':74}),
}
RULES_VERSION = 'SKD-2026'

class DomainError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message); self.status = status

@contextmanager
def connect(path):
    db = sqlite3.connect(path,timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        yield db
        db.commit()
    except BaseException:
        db.rollback(); raise
    finally:
        db.close()

def initialize(path,*,wal=True):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    with connect(path) as db:
        db.execute('PRAGMA journal_mode=WAL' if wal else 'PRAGMA journal_mode=DELETE')
        db.executescript('''
        CREATE TABLE IF NOT EXISTS banks(version TEXT PRIMARY KEY, installed REAL NOT NULL, metadata TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS questions(version TEXT NOT NULL REFERENCES banks(version), id TEXT NOT NULL,
          category TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY(version,id));
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, mode TEXT NOT NULL, bank_version TEXT NOT NULL,
          rules TEXT NOT NULL, started REAL NOT NULL, deadline REAL, duration INTEGER NOT NULL,
          status TEXT NOT NULL, finalized REAL, result TEXT, current_index INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS items(session_id TEXT NOT NULL REFERENCES sessions(id), ordinal INTEGER NOT NULL,
          question_id TEXT NOT NULL, snapshot TEXT NOT NULL, option_order TEXT NOT NULL,
          answer TEXT, flagged INTEGER NOT NULL DEFAULT 0, revision INTEGER NOT NULL DEFAULT 0,
          mutation_id TEXT, saved_at REAL, PRIMARY KEY(session_id,ordinal), UNIQUE(session_id,question_id));
        CREATE INDEX IF NOT EXISTS exposure ON items(question_id,session_id);
        CREATE TABLE IF NOT EXISTS participants(profile TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS login_attempts(address TEXT PRIMARY KEY, count INTEGER NOT NULL, reset_at REAL NOT NULL);
        ''')
        db.execute('BEGIN IMMEDIATE')
        if 'profile' not in {row['name'] for row in db.execute('PRAGMA table_info(sessions)')}:
            db.execute("ALTER TABLE sessions ADD COLUMN profile TEXT NOT NULL DEFAULT ''")
        db.execute('DROP INDEX IF EXISTS one_active')
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS active_per_profile ON sessions(profile) WHERE status='active'")
        db.execute('CREATE INDEX IF NOT EXISTS history_per_profile ON sessions(profile, started)')

def install_bank(path, version, questions, metadata):
    from bank import audit_bank
    valid, findings = audit_bank(questions)
    if any(f['severity']=='error' for f in findings) or len(valid)!=len(questions):
        raise ValueError('Bank belum valid; periksa audit sebelum impor.')
    if not version or len(version)>120: raise ValueError('Versi bank tidak valid.')
    initialize(path)
    with connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM banks WHERE version=?',(version,)).fetchone():
            raise ValueError('Versi bank immutable; gunakan versi baru.')
        db.execute('INSERT INTO banks VALUES(?,?,?)',(version,time.time(),json.dumps(metadata,ensure_ascii=False)))
        db.executemany('INSERT INTO questions VALUES(?,?,?,?)',
            [(version,q['id'],q['category'],json.dumps(q,ensure_ascii=False)) for q in valid])
        db.execute("INSERT OR REPLACE INTO settings VALUES('active_bank',?)",(version,))

class Engine:
    def __init__(self,path,clock=time.time,rng=None,*,wal=True):
        self.path=Path(path); self.clock=clock; self.rng=rng or random.SystemRandom()
        initialize(self.path,wal=wal)

    def config(self):
        with connect(self.path) as db:
            row=db.execute("SELECT value FROM settings WHERE key='active_bank'").fetchone()
            version=row[0] if row else None
            counts=Counter(json.loads(r['body'])['category'] for r in db.execute('SELECT body FROM questions WHERE version=?',(version,)) if json.loads(r['body']).get('active',True))
            metadata=db.execute('SELECT metadata FROM banks WHERE version=?',(version,)).fetchone()
        return dict(modes=MODES,bank_version=version,counts={c:counts[c] for c in ('TWK','TIU','TKP')},
            rules_version=RULES_VERSION,bank_audit=json.loads(metadata[0]) if metadata else None)

    def participant_name(self,profile):
        with connect(self.path) as db:
            row=db.execute('SELECT name FROM participants WHERE profile=?',(profile,)).fetchone()
        return row['name'] if row else None

    def register_participant(self,profile,value):
        name=' '.join(value.split()) if isinstance(value,str) else ''
        if not 2<=len(name)<=60 or not name.isprintable():
            raise DomainError('Nama peserta harus berisi 2 sampai 60 karakter.')
        with connect(self.path) as db:
            db.execute('INSERT OR IGNORE INTO participants(profile,name) VALUES(?,?)',(profile,name))
            return db.execute('SELECT name FROM participants WHERE profile=?',(profile,)).fetchone()['name']

    def leaderboard(self,mode):
        if mode not in MODES: raise DomainError('Paket ujian tidak valid.')
        with connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            overdue=db.execute("""SELECT s.id,s.profile FROM sessions s JOIN participants p ON p.profile=s.profile
                WHERE s.mode=? AND s.status='active' AND s.deadline<=?""",(mode,self.clock())).fetchall()
            for row in overdue: self._session(db,row['id'],row['profile'])
            rows=db.execute("""WITH best AS (
                SELECT p.name,s.profile,MAX(CAST(json_extract(s.result,'$.total') AS INTEGER)) AS score
                FROM sessions s JOIN participants p ON p.profile=s.profile
                WHERE s.mode=? AND s.status IN ('submitted','expired') AND s.result IS NOT NULL
                GROUP BY s.profile,p.name
            )
            SELECT name,score,RANK() OVER (ORDER BY score DESC) AS rank FROM best
            ORDER BY score DESC,name COLLATE NOCASE,profile""",(mode,)).fetchall()
        return [dict(row) for row in rows]

    def claim_legacy(self,profile):
        with connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            has_history=db.execute('SELECT 1 FROM sessions WHERE profile=? LIMIT 1',(profile,)).fetchone()
            if not has_history:
                db.execute("UPDATE sessions SET profile=? WHERE profile=''",(profile,))

    def _session(self,db,sid,profile):
        s=db.execute('SELECT * FROM sessions WHERE id=? AND profile=?',(sid,profile)).fetchone()
        if not s: raise DomainError('Sesi tidak ditemukan.',404)
        if s['status']=='discarded': raise DomainError('Sesi ini telah direset. Buka sesi terbaru dari dasbor.',410)
        if s['status']=='active' and s['deadline'] is not None and self.clock()>=s['deadline']:
            self._finalize(db,s,'expired')
            s=db.execute('SELECT * FROM sessions WHERE id=?',(sid,)).fetchone()
        return s

    def _items(self,db,sid):
        return db.execute('SELECT * FROM items WHERE session_id=? ORDER BY ordinal',(sid,)).fetchall()

    def _view(self,db,s):
        questions=[]
        for r in self._items(db,s['id']):
            q=json.loads(r['snapshot']); opts={o['id']:o for o in q['options']}
            questions.append(dict(id=q['id'],category=q['category'],question=q['question'],
                options=[dict(id=oid,text=opts[oid]['text']) for oid in json.loads(r['option_order'])],
                selected_option_id=r['answer'],flagged=bool(r['flagged']),revision=r['revision']))
            if 'figure' in q: questions[-1]['figure']=q['figure']
        return dict(id=s['id'],mode=s['mode'],bank_version=s['bank_version'],rules_version=json.loads(s['rules'])['version'],
            started_at=s['started'],deadline_at=s['deadline'],duration_seconds=s['duration'],status=s['status'],
            finalized_at=s['finalized'],current_index=s['current_index'],server_now=self.clock(),questions=questions,
            result=json.loads(s['result']) if s['result'] else None)

    def get(self,sid,*,profile=""):
        with connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            return self._view(db,self._session(db,sid,profile))

    def create(self,mode,timer_enabled,accessible=False,*,profile="",replace_id=None):
        if not isinstance(mode,str) or mode not in MODES or type(timer_enabled) is not bool or type(accessible) is not bool:
            raise DomainError('Mode/timer tidak valid.')
        if accessible and mode!='standard': raise DomainError('Durasi aksesibilitas hanya untuk mode standar.')
        with connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            current=db.execute("SELECT id FROM sessions WHERE profile=? AND status='active'",(profile,)).fetchone()
            if current:
                previous=self._session(db,current['id'],profile)
                if previous['status']=='active':
                    if previous['id']!=replace_id:
                        raise DomainError('Sesi aktif telah berubah. Muat ulang dasbor sebelum memulai sesi baru.',409)
                    db.execute("UPDATE sessions SET status='discarded',finalized=? WHERE id=?",(self.clock(),replace_id))
            active=db.execute("SELECT value FROM settings WHERE key='active_bank'").fetchone()
            if not active: raise DomainError('Bank asli belum diimpor. Impor PDF dan JSON terlebih dahulu.',409)
            version=active[0]
            allq=[json.loads(r[0]) for r in db.execute('SELECT body FROM questions WHERE version=?',(version,))]
            exposure={r['question_id']:(r['n'],r['last']) for r in db.execute('''SELECT i.question_id,COUNT(*) n,MAX(s.started) last
                FROM items i JOIN sessions s ON i.session_id=s.id WHERE s.profile=? GROUP BY i.question_id''',(profile,))}
            selected=[]
            for cat,k in MODES[mode]['quotas'].items():
                pool=[q for q in allq if q['category']==cat and q.get('active',True)]
                if len(pool)<k: raise DomainError(f'Bank aktif {cat} hanya {len(pool)}; butuh {k}.',409)
                topics=Counter(); families=Counter(); chosen=[]
                for _ in range(k):
                    unseen=[q for q in pool if exposure.get(q['id'],(0,0))[0]==0]
                    candidates=unseen or pool
                    def rank(q):
                        count,last=exposure.get(q['id'],(0,0))
                        return (count,last,families[q.get('family_id',q['id'])],topics[q.get('topic','')],self.rng.random())
                    q=min(candidates,key=rank); pool.remove(q); chosen.append(q)
                    families[q.get('family_id',q['id'])]+=1; topics[q.get('topic','')]+=1
                self.rng.shuffle(chosen)
                # Bounded greedy arrangement spreads repeated families when alternatives exist.
                arranged=[]
                while chosen:
                    idx=next((i for i,q in enumerate(chosen) if not arranged or q.get('family_id')!=arranged[-1].get('family_id')),0)
                    arranged.append(chosen.pop(idx))
                selected.extend(arranged)
            now=self.clock(); duration=7800 if accessible else MODES[mode]['seconds']
            sid=secrets.token_urlsafe(24)
            rules=dict(version=RULES_VERSION,targets=MODES[mode]['targets'])
            db.execute('INSERT INTO sessions(id,mode,bank_version,rules,started,deadline,duration,status,profile) VALUES(?,?,?,?,?,?,?,?,?)',
                (sid,mode,version,json.dumps(rules),now,now+duration if timer_enabled else None,duration,'active',profile))
            for i,q in enumerate(selected):
                order=[o['id'] for o in q['options']]
                if q.get('shuffle_options',True): self.rng.shuffle(order)
                db.execute('INSERT INTO items(session_id,ordinal,question_id,snapshot,option_order) VALUES(?,?,?,?,?)',
                    (sid,i,q['id'],json.dumps(q,ensure_ascii=False),json.dumps(order)))
            return self._view(db,self._session(db,sid,profile))

    def save(self,sid,ordinal,answer,flagged,expected_revision,mutation_id,current_index=None,*,profile=""):
        if type(ordinal) is not int or ordinal<0 or type(expected_revision) is not int or expected_revision<0 or type(flagged) is not bool:
            raise DomainError('Ordinal, revisi atau flag tidak valid.')
        if answer is not None and not isinstance(answer,str): raise DomainError('ID opsi tidak valid.')
        if not isinstance(mutation_id,str) or not 1<=len(mutation_id)<=120: raise DomainError('ID perubahan tidak valid.')
        error=None; result=None
        with connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE'); s=self._session(db,sid,profile)
            if s['status']!='active': error=DomainError('Sesi terkunci; perubahan tidak disimpan.',409)
            else:
                r=db.execute('SELECT * FROM items WHERE session_id=? AND ordinal=?',(sid,ordinal)).fetchone()
                if not r: raise DomainError('Nomor soal tidak ditemukan.',404)
                opts=json.loads(r['option_order'])
                if answer is not None and answer not in opts: raise DomainError('Opsi bukan anggota soal.')
                if current_index is not None and (type(current_index) is not int or not 0<=current_index<len(self._items(db,sid))):
                    raise DomainError('Posisi tidak valid.')
                if r['mutation_id']==mutation_id:
                    if r['answer']!=answer or bool(r['flagged'])!=flagged: raise DomainError('ID perubahan dipakai dengan isi berbeda.',409)
                    result=dict(revision=r['revision'],server_now=self.clock())
                elif r['revision']!=expected_revision: error=DomainError('Konflik perubahan. Muat jawaban server sebelum mencoba lagi.',409)
                else:
                    db.execute('UPDATE items SET answer=?,flagged=?,revision=revision+1,mutation_id=?,saved_at=? WHERE session_id=? AND ordinal=?',
                        (answer,int(flagged),mutation_id,self.clock(),sid,ordinal))
                    if current_index is not None: db.execute('UPDATE sessions SET current_index=? WHERE id=?',(current_index,sid))
                    result=dict(revision=r['revision']+1,server_now=self.clock())
        # Expiry must commit even when the caller receives a rejected-save response.
        if error: raise error
        return result

    def _finalize(self,db,s,status):
        categories={c:dict(score=0,maximum=0,optimal=0,suboptimal=0,blank=0) for c in ('TWK','TIU','TKP')}
        topics=defaultdict(lambda:dict(score=0,maximum=0,count=0))
        for r in self._items(db,s['id']):
            q=json.loads(r['snapshot']); cat=q['category']; selected=r['answer']
            points=next((o['points'] for o in q['options'] if o['id']==selected),0)
            stats=categories[cat]; stats['score']+=points; stats['maximum']+=5
            stats['blank' if selected is None else 'optimal' if points==5 else 'suboptimal']+=1
            topic=topics[(cat,q.get('topic','Tanpa topik'))]; topic['score']+=points; topic['maximum']+=5; topic['count']+=1
        target=json.loads(s['rules'])['targets']
        result=dict(total=sum(v['score'] for v in categories.values()),maximum=sum(v['maximum'] for v in categories.values()),
            categories=categories,targets=target,meets_target=all(categories[c]['score']>=target[c] for c in categories),
            target_label='Ambang kebutuhan umum (simulasi)' if s['mode']=='standard' else 'Target latihan singkat',
            topics=[dict(category=c,topic=t,**v,percentage=round(v['score']/v['maximum']*100,1),small_sample=v['count']<3) for (c,t),v in topics.items()])
        result['weak_topics']=sorted([t for t in result['topics'] if t['count']>=3],key=lambda t:t['percentage'])[:3]
        final_time=s['deadline'] if status=='expired' else self.clock()
        db.execute('UPDATE sessions SET status=?,finalized=?,result=? WHERE id=?',(status,final_time,json.dumps(result,ensure_ascii=False),s['id']))

    def submit(self,sid,allow_blank=False,*,profile=""):
        if type(allow_blank) is not bool: raise DomainError('Konfirmasi kosong tidak valid.')
        with connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE'); s=self._session(db,sid,profile)
            if s['status']=='active':
                if not allow_blank and any(r['answer'] is None for r in self._items(db,sid)):
                    raise DomainError('Masih ada soal kosong. Konfirmasi akhiri dengan kosong diperlukan.',409)
                self._finalize(db,s,'submitted'); s=self._session(db,sid,profile)
            return self._view(db,s)

    def review(self,sid,*,profile=""):
        with connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE'); s=self._session(db,sid,profile)
            if s['status']=='active': raise DomainError('Pembahasan tersedia setelah ujian berakhir.',409)
            result=[]
            for r in self._items(db,sid):
                q=json.loads(r['snapshot']); opts={o['id']:o for o in q['options']}
                q['options']=[opts[oid] for oid in json.loads(r['option_order'])]
                q.update(ordinal=r['ordinal'],selected_option_id=r['answer'],flagged=bool(r['flagged']),
                    earned=opts[r['answer']]['points'] if r['answer'] else 0,best_option_id=max(q['options'],key=lambda o:o['points'])['id'])
                result.append(q)
            return result

    def history(self,*,profile=""):
        with connect(self.path) as db:
            db.execute('BEGIN IMMEDIATE')
            for r in db.execute("SELECT id FROM sessions WHERE profile=? AND status='active'",(profile,)).fetchall(): self._session(db,r['id'],profile)
            return [dict(id=r['id'],mode=r['mode'],status=r['status'],started_at=r['started'],finalized_at=r['finalized'],
                bank_version=r['bank_version'],elapsed_seconds=(r['finalized'] or self.clock())-r['started'],
                result=json.loads(r['result']) if r['result'] else None) for r in db.execute("SELECT * FROM sessions WHERE profile=? AND status!='discarded' ORDER BY started DESC,id DESC",(profile,))]

    def backup(self,destination):
        dest=Path(destination)
        if dest.resolve()==self.path.resolve() or dest.exists(): raise ValueError('Backup harus berupa file baru yang berbeda dari database aktif.')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with connect(self.path) as src, connect(dest) as out: src.backup(out)
