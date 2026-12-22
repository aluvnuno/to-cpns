"""Recompute answers from the 15 observed TIU families. No new questions."""
import itertools
import json
import math
import re
from fractions import Fraction
from pathlib import Path

def expected(q):
    stem=q['stem']; family=q['family']
    numbers=[int(n.replace('.','')) for n in re.findall(r'\d+(?:\.\d{3})*',stem)]
    if family=='operasi': a,b,c=numbers; return str(a*b+c)
    if family=='deret-kuadrat':
        differences=[b-a for a,b in zip(numbers,numbers[1:])]
        assert all(math.isqrt(d)**2==d for d in differences)
        return str(numbers[-1]+(math.isqrt(differences[-1])+1)**2)
    if family=='deret-geometri':
        ratio=Fraction(numbers[1],numbers[0]); assert all(Fraction(b,a)==ratio for a,b in zip(numbers,numbers[1:]))
        return str(numbers[-1]*ratio)
    if family=='pekerjaan': workers,days,elapsed=numbers; return str(elapsed+2*(days-elapsed))
    if family=='kecepatan':
        assert 'dua jam' in stem.lower(); a,b=numbers
        return str(Fraction(a*2,b-a))
    if family=='diskon': amount,discount,tax=numbers; return str(Fraction(amount*(100-discount)*(100+tax),10000))
    if family=='rasio': a,b,transfer=numbers; return str(Fraction(2*transfer*(a+b),b-a))
    if family=='campuran': volume,percent,removed=numbers; return str(Fraction((volume-removed)*percent+removed*100,volume))
    if family=='aljabar': total,product=numbers; return str(total*total-2*product)
    if family=='kuantitatif':
        a,b,c,d=numbers; p=a*b; other=c*d
        return 'P lebih besar' if p>other else 'Q lebih besar' if p<other else 'P sama dengan Q'
    if family=='silogisme':
        group=re.search(r'kelompok (C\d+)',stem).group(1)
        return f'Sebagian peserta adalah anggota kelompok {group}'
    if family=='urutan':
        left=re.search(r'(\w+) di ujung kiri',stem).group(1);right=re.search(r'(\w+) di ujung kanan',stem).group(1)
        pairs=re.findall(r'(\w+) tepat sebelum (\w+)',stem); before=re.search(r'(\w+) duduk sebelum (\w+)',stem).groups()
        names={left,right,*sum((list(p) for p in pairs),[])}
        valid=[order for order in itertools.permutations(names) if order[0]==left and order[-1]==right and
            all(order.index(a)+1==order.index(b) for a,b in pairs) and order.index(before[0])<order.index(before[1])]
        assert len(valid)==1
        return valid[0][3]
    if family=='rotasi':
        pairs=re.findall(r'(atas|kanan|bawah|kiri) / (putih|hitam)',stem)
        direction,color=pairs[-1]; directions=['atas','kanan','bawah','kiri']
        return directions[(directions.index(direction)+1)%4]+' / '+('hitam' if color=='putih' else 'putih')
    if family=='pecahan': numerator,denominator,value=numbers; return str(Fraction(numerator*value,denominator))
    if family=='rata-rata': n1,avg1,n2,avg2=numbers; return str(n1*avg1+n2*avg2)
    raise ValueError('Family tidak didukung: '+family)

def audit(source):
    raw=json.loads(Path(source).read_text(encoding='utf-8-sig')); rows=[]
    for q in raw:
        if q['section']!='TIU':continue
        actual=q['options'][q['weights'].index(5)]
        try:
            answer=expected(q); rows.append(dict(id=q['id'],family=q['family'],expected=answer,key=actual,matched=answer==actual))
        except (ValueError,AssertionError,AttributeError) as error:
            rows.append(dict(id=q['id'],family=q['family'],matched=False,error=repr(error)))
    return dict(checked=len(rows),matched=sum(r['matched'] for r in rows),items=rows)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');args=p.parse_args()
    report=audit(args.source);Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'TIU: {report["matched"]}/{report["checked"]} kunci sesuai hitung ulang. Tidak menilai kalibrasi kesulitan.')
    for row in report['items']:
        if not row['matched']:print(row)
