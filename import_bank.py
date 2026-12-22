"""Compare every original PDF question to JSON once, then import valid items."""
import hashlib
import json
import re
import shutil
from collections import Counter
from pathlib import Path
from pypdf import PdfReader
from bank import audit_bank, normalize_source, normal
from exam import install_bank

def compact(text):
    return re.sub(r'\s+','',normal(text))

def compare_pdf(path,questions,check_count=True):
    pages=PdfReader(path).pages
    pieces=[]; source_pages={}
    for number,page in enumerate(pages,1):
        text=page.extract_text() or ''
        for qid in re.findall(r'(?m)^((?:TIU|TWK|TKP)-\d{3})\s*\|',text): source_pages[qid]=number
        lines=text.splitlines()
        if lines and lines[0].startswith('SKD CPNS / Bank latihan'): lines=lines[2:]
        pieces.append('\n'.join(lines))
    text='\n'.join(pieces)
    markers=list(re.finditer(r'(?m)^((?:TIU|TWK|TKP)-\d{3})\s*\|',text))
    chunks={m.group(1):text[m.start():markers[i+1].start() if i+1<len(markers) else len(text)] for i,m in enumerate(markers)}
    findings=[]
    for q in questions:
        chunk=chunks.get(q['id'],''); flattened=compact(chunk)
        expected=[('question',q['question']),('topic',q['topic']),('family',q['family_id']),('explanation',q['explanation'])]
        for i,o in enumerate(q['options']):
            text=f'{chr(65+i)}. {o["text"]}'
            if q['category']=='TKP': text+=f' ({o["points"]} poin)'
            expected.append((f'option_{i}',text))
        for field,value in expected:
            if compact(value) not in flattened: findings.append(dict(id=q['id'],field=field,page=source_pages.get(q['id']),problem='PDF/JSON text mismatch'))
        key=re.search(r'Kunci:\s*([A-E])',chunk)
        best=max(range(5),key=lambda i:q['options'][i]['points'])
        if not key or key.group(1)!=chr(65+best): findings.append(dict(id=q['id'],field='key',page=source_pages.get(q['id']),problem='PDF/JSON key mismatch'))
    if check_count and len(markers)!=len(questions): findings.append(dict(id=None,field='count',problem=f'PDF markers={len(markers)}, JSON={len(questions)}'))
    return findings,source_pages

def import_original(private,json_path,pdf_path,version):
    private=Path(private); private.mkdir(parents=True,exist_ok=True)
    json_path=Path(json_path); pdf_path=Path(pdf_path)
    raw=json.loads(json_path.read_text(encoding='utf-8-sig')); normalized=normalize_source(raw)
    valid,findings=audit_bank(normalized)
    mismatches,pages=compare_pdf(pdf_path,valid,check_count=False)
    for q in valid: q['source']['page']=pages.get(q['id'])
    for finding in findings:
        if isinstance(finding.get('id'),str): finding['page']=pages.get(finding['id'])
    mismatch_ids={m['id'] for m in mismatches}
    valid=[q for q in valid if q['id'] not in mismatch_ids]
    if None in mismatch_ids: valid=[]
    hashes={p.name:dict(size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (json_path,pdf_path)}
    report=dict(version=version,source_files=hashes,source_counts=dict(Counter(q['category'] for q in normalized)),
        active_counts=dict(Counter(q['category'] for q in valid)),active_count=len(valid),
        family_counts={c:len({q['family_id'] for q in normalized if q['category']==c}) for c in ('TWK','TIU','TKP')},
        pdf_comparison=dict(items=len(pages),mismatches=mismatches,method='All IDs, question, topic, family, five options, key, TKP weights, explanation; whitespace-normalized text'),
        findings=findings,academic_audit='Belum lengkap; validasi struktur dan kesesuaian PDF bukan audit akademis.',
        summary=f'{len(valid)} soal aktif; {len(normalized)-len(valid)} dikarantina. PDF/JSON diperiksa; audit akademis belum lengkap.')
    audit_path=private/'audits'; audit_path.mkdir(exist_ok=True)
    safe_version=re.sub(r'[^a-zA-Z0-9_.-]','_',version)
    target=audit_path/f'{safe_version}.json'
    if target.exists(): raise ValueError('Laporan versi sudah ada; gunakan versi baru.')
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    if not valid: raise ValueError(f'Tidak ada soal valid. Periksa {target}')
    archive=private/'sources'/safe_version; archive.mkdir(parents=True,exist_ok=True)
    for src in (json_path,pdf_path):
        dst=archive/src.name
        if dst.exists(): raise ValueError('Arsip sumber versi sudah ada.')
        shutil.copy2(src,dst)
    install_bank(private/'skd.sqlite3',version,valid,report)
    return report
