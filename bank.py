"""Strict PRD-schema validator. It never invents questions, keys or weights."""
import copy
import re
import unicodedata
from collections import Counter, defaultdict


def normal(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def normalize_source(raw):
    """Map the observed original JSON schema, preserving exact texts/weights."""
    if not isinstance(raw, list):
        raise ValueError('Bank sumber harus array.')
    result = []
    for q in raw:
        if not isinstance(q, dict):
            raise ValueError('Butir harus objek.')
        if 'section' not in q:
            result.append(copy.deepcopy(q)); continue
        options, weights = q.get('options'), q.get('weights')
        if not isinstance(options, list) or not isinstance(weights, list) or len(options) != len(weights):
            raise ValueError(f'{q.get("id")}: opsi dan bobot sumber tidak sesuai.')
        result.append(dict(id=q.get('id'), category=q.get('section'), topic=q.get('topic','Tanpa topik'),
            family_id=q.get('family',q.get('id')), question=q.get('stem'),
            options=[dict(id=chr(97+i),text=t,points=weights[i]) for i,t in enumerate(options)],
            explanation=q.get('explanation'), source=dict(file='Bank_Latihan_SKD_450.pdf',
                provenance=q.get('source_type'), references=q.get('references',[])),
            active=True, shuffle_options=True))
    return result


def audit_bank(raw):
    if isinstance(raw, dict):
        raw = raw.get('questions')
    if not isinstance(raw, list):
        raise ValueError('JSON harus berupa array atau objek dengan questions berupa array. Tidak ada konversi kunci otomatis.')
    ids = Counter(q.get('id') for q in raw if isinstance(q, dict) and isinstance(q.get('id'), str))
    valid, findings = [], []
    texts = defaultdict(list)
    for index, item in enumerate(raw):
        qid = item.get('id', f'row-{index}') if isinstance(item, dict) else f'row-{index}'
        def finding(kind, detail, severity='error'):
            findings.append(dict(id=qid, type=kind, detail=detail, severity=severity,
                status='needs_review', page=item.get('source', {}).get('page') if isinstance(item, dict) and isinstance(item.get('source'), dict) else None))
        if not isinstance(item, dict):
            finding('schema', 'Butir bukan objek.'); continue
        q = copy.deepcopy(item)
        before = len(findings)
        if not isinstance(qid, str) or not qid.strip() or len(qid) > 120:
            finding('id', 'ID harus berupa teks unik, maksimal 120 karakter.')
        if ids.get(qid, 0) > 1: finding('duplicate_id', 'Semua salinan ID dikarantina.')
        if q.get('category') not in ('TWK', 'TIU', 'TKP'): finding('category', 'Kategori tidak dikenali.')
        for key in ('question', 'explanation'):
            if not isinstance(q.get(key), str) or not q[key].strip(): finding('text', f'{key} kosong/tidak valid.')
        for key in ('topic', 'family_id', 'difficulty'):
            if key in q and not isinstance(q[key], str): finding('schema', f'{key} harus teks.')
        if not isinstance(q.get('source', {}), dict): finding('source', 'source harus objek.')
        if any(key in q and type(q[key]) is not bool for key in ('active', 'shuffle_options')):
            finding('schema', 'active dan shuffle_options harus boolean.')
        options = q.get('options')
        if not isinstance(options, list) or len(options) != 5 or not all(isinstance(o, dict) for o in options):
            finding('options', 'Butuh tepat lima objek opsi.')
        else:
            option_ids, option_texts, points = [], [], []
            for o in options:
                if not isinstance(o.get('id'), str) or not o['id'].strip(): finding('option_id', 'ID opsi harus teks.')
                else: option_ids.append(o['id'])
                if not isinstance(o.get('text'), str) or not o['text'].strip(): finding('option_text', 'Teks opsi kosong.')
                # Case is meaningful in Indonesian orthography questions.
                else: option_texts.append(' '.join(unicodedata.normalize('NFKC',o['text']).split()))
                if type(o.get('points')) is not int: finding('points', 'Bobot harus bilangan bulat.')
                else: points.append(o['points'])
            if len(set(option_ids)) != 5 or len(set(option_texts)) != 5: finding('duplicate_option', 'ID/teks opsi tidak unik.')
            if q.get('category') == 'TKP':
                if len(points) != 5 or any(p < 1 or p > 5 for p in points) or points.count(5) != 1:
                    finding('points', 'TKP butuh lima bobot 1–5 dan tepat satu nilai 5.')
            elif sorted(points) != [0, 0, 0, 0, 5]: finding('points', 'TIU/TWK butuh satu nilai 5 dan empat nilai 0.')
            reference = r'\b(?:pilihan|opsi|jawaban|option)\s+[A-E]\b|\b[A-E]\s+(?:dan|atau)\s+[A-E]\b|\bsemua\s+(?:(?:jawaban|pilihan|opsi)\s+)?(?:di\s+)?(?:atas|bawah)\b'
            if any(re.search(reference,str(o.get('text','')),re.I) for o in options):
                q['shuffle_options'] = False
                finding('referential_options', 'Pengacakan opsi dimatikan; periksa rujukan sumber.', 'warning')
        if q.get('shuffle_options', True) and re.search(r'\b(?:jawaban|kunci|pilihan|opsi)(?:\s+(?:benar|adalah|yang|tepat|:))*\s+[A-E]\b', str(q.get('explanation', '')), re.I):
            finding('stale_answer_label', 'Pembahasan merujuk huruf sumber; perlu koreksi terverifikasi atau shuffle_options=false.')
        if not any(f['severity'] == 'error' for f in findings[before:]):
            q.setdefault('topic', 'Tanpa topik'); q.setdefault('family_id', qid)
            q.setdefault('active', True); q.setdefault('shuffle_options', True); q.setdefault('source', {})
            valid.append(q)
            texts[normal(q['question'])].append(qid)
    for group in texts.values():
        if len(group) > 1:
            findings.append(dict(id=group, type='duplicate_question', severity='warning',
                detail='Teks soal sama; cek opsi dan family secara manual.', status='needs_review', page=None))
    counts = Counter(q['category'] for q in valid if q['active'])
    if counts != Counter({'TWK':150, 'TIU':150, 'TKP':150}):
        findings.append(dict(id=None, type='counts', severity='warning', detail=dict(counts), status='reported', page=None))
    return valid, findings
