"""Build an evidence graph from paragraphs of Vietnamese film reporting."""
import csv
import json
from itertools import chain
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

OUT=Path(__file__).resolve().parent
BASE=OUT.parent/'data'
def read(name):
    with (BASE/name).open() as f: return list(csv.DictReader(f))
def normalize(s):
    return ' '.join(unicodedata.normalize('NFC',s).split())
def phrases(text):
    return [normalize(s) for s in re.split(r'(?<=[.!?])\s+',text) if s.strip()]
def pattern(name):
    return r'(?<!\w)'+re.escape(name)+r'(?!\w)'
entities={r['id']:r for r in read('nodes.csv')}
film_names=defaultdict(lambda:defaultdict(set))
credits=defaultdict(set)
for e in read('edges.csv'):
    if e['dst']!=e['film']:continue
    credits[e['film'],e['src']].add(e['relation'])
    person=entities[e['src']]
    for name in [person['name'],person['id'].split('|',1)[1].split(' (')[0]]:
        if len(name)>=4 and (len(name.split())>=2 or name.isupper()):
            film_names[e['film']][name].add(e['src'])
roles={'DIRECTED':r'đạo diễn','WROTE':r'(?:biên kịch|nhà biên kịch)','PRODUCED':r'nhà sản xuất','ACTED_IN':r'(?:nam |nữ )?diễn viên','SHOT':r'(?:nhà quay phim|đạo diễn hình ảnh)','COMPOSED':r'nhạc sĩ','EDITED':r'(?:người dựng phim|nhà dựng phim)'}
nodes={};edges={}
def add(src,rel,dst,film,url,quote):
    edges.setdefault((src,rel,dst,film),(url,quote))
seen=set()
sources=[BASE/'news.jsonl']
if (BASE/'newsroom.jsonl').exists():sources.append(BASE/'newsroom.jsonl')
for line in chain.from_iterable(path.open() for path in sources):
    url,title,films,paras=json.loads(line)
    if not films:
        opening=' '.join([title,*paras[:2]])
        films=[film for film in film_names if len(entities[film]['name'].split(' (')[0].split())>=3 and re.search(pattern(entities[film]['name'].split(' (')[0]),opening)]
    fingerprint=normalize(title).casefold(),normalize(paras[0]).casefold()
    if fingerprint in seen:continue
    seen.add(fingerprint)
    article='Article|'+url
    publisher=urlsplit(url).hostname
    outlet='Outlet|'+publisher
    matches=[]
    for film in films:
        name=entities[film]['name'].split(' (')[0]
        if len(name)<3:continue
        # Use exact title casing. Short titles require a film cue or quotation marks.
        title_re=pattern(name)
        if len(name.split())<=2:
            title_re=r'(?:(?i:phim)\s+[\"“‘\']?|[\"“‘\'])'+title_re
        sentences=[s for para in [title,*paras] for s in phrases(para)]
        proof=next((s for s in sentences if re.search(title_re,s)),None)
        if not proof:continue
        matches.append(film)
        nodes[film]=entities[film]
        add(article,'MENTIONS_FILM',film,film,url,proof)
        aliases=film_names[film]
        for alias,ids in aliases.items():
            if len(ids)!=1:continue
            key=next(iter(ids));kind=entities[key]['kind']
            rx=re.compile(pattern(alias))
            hits=[s for s in sentences if rx.search(s)]
            if not hits:continue
            nodes[key]=entities[key]
            # One article-entity mention regardless of how many works are cited.
            add(article,'MENTIONS_'+kind.upper(),key,'',url,hits[0])
            for relation,cue in roles.items():
                role_re=r'(?i:'+cue+r')\s+'+pattern(alias)
                s=next((s for s in hits if re.search(role_re,s)),None)
                if s and kind=='Person':
                    rel={'DIRECTED':'DIRECTOR','WROTE':'SCREENWRITER','PRODUCED':'PRODUCER','ACTED_IN':'ACTOR','SHOT':'CINEMATOGRAPHER','COMPOSED':'MUSICIAN','EDITED':'EDITOR'}[relation]
                    add(article,'IDENTIFIES_'+rel,key,'',url,s)
            cues={'DIRECTED':r'đạo diễn|cầm trịch|chỉ đạo diễn xuất','ACTED_IN':r'vào vai|đảm (?:nhận|nhiệm) vai|thủ vai|hóa thân|dàn diễn viên|đóng vai|diễn xuất|diễn viên chính','WROTE':r'biên kịch|viết kịch bản|chấp bút','PRODUCED':r'nhà sản xuất|chịu trách nhiệm sản xuất','DISTRIBUTED':r'nhà phát hành|đơn vị phát hành','SHOT':r'quay phim|đạo diễn hình ảnh','COMPOSED':r'soạn nhạc|sáng tác nhạc','EDITED':r'dựng phim'}
            for rel in credits[film,key] & cues.keys():
                for sentence in hits:
                    # Keep a journalist's assertion of role and a film-specific credit.
                    local=sentence[max(0,rx.search(sentence).start()-50):rx.search(sentence).end()+50]
                    if not re.search(cues[rel],local,re.I):continue
                    if not (re.search(title_re,sentence) or re.search(title_re,title)):continue
                    add(key,rel,film,film,url,sentence)
                    break
            # Explicit linguistic predicates for person -> film; keep attribution per report.
            full=pattern(name)
            for relation,templates in {
                'DIRECTED':[full+r'\s+(?i:do)\s+'+pattern(alias)+r'\s+(?i:(?:làm )?đạo diễn)',full+r'\s+(?i:của đạo diễn)\s+'+pattern(alias)],
                'ACTED_IN':[pattern(alias)+r'\s+(?i:(?:đóng vai chính|góp mặt|tham gia diễn xuất) trong (?:bộ )?phim)\s+'+full],
                'PRODUCED':[full+r'\s+(?i:do)\s+'+pattern(alias)+r'\s+(?i:sản xuất)'],
                'WROTE':[full+r'\s+(?i:do)\s+'+pattern(alias)+r'\s+(?i:(?:chấp bút|viết kịch bản))']}.items():
                s=next((s for s in hits if any(re.search(t,s) for t in templates)),None)
                if s:add(key,relation,film,film,url,s)
        # Casting must have an explicit selector, selected actor and role predicate.
        for sentence in sentences:
            if not re.search(r'\b(?:chọn|mời)\b',sentence,re.I):continue
            if not (re.search(title_re,sentence) or re.search(title_re,title)):continue
            named=[(alias,next(iter(ids))) for alias,ids in aliases.items() if len(ids)==1 and re.search(pattern(alias),sentence)]
            for director,did in named:
                if 'DIRECTED' not in credits[film,did]:continue
                for actor,aid in named:
                    if aid==did or 'ACTED_IN' not in credits[film,aid]:continue
                    if re.search(pattern(director)+r'\s+(?i:(?:đã )?(?:chọn|mời))\s+'+pattern(actor)+r'\s+(?i:(?:vào|đóng|đảm nhận) vai)',sentence):
                        add(did,'CAST_FOR_ROLE',aid,film,url,sentence)
        for sentence in sentences:
            if not re.search(r'đóng cặp|chê|chỉ trích',sentence,re.I):continue
            named=[(alias,next(iter(ids))) for alias,ids in aliases.items() if len(ids)==1 and re.search(pattern(alias),sentence)]
            for alias,key in named:
                if entities[key]['kind']!='Person':continue
                if re.search(pattern(alias)+r'\s+(?i:(?:công khai )?(?:chê|chỉ trích) (?:bộ )?phim)\s+[\"“‘\x27]?'+pattern(name),sentence):
                    add(key,'CRITICIZED_WORK',film,film,url,sentence)
                if 'ACTED_IN' not in credits[film,key] or not (re.search(title_re,title) or re.search(title_re,sentence)):continue
                for partner,pid in named:
                    if pid==key or 'ACTED_IN' not in credits[film,pid]:continue
                    if re.search(pattern(alias)+r'\s+(?i:đóng cặp (?:với|cùng))\s+'+pattern(partner),sentence):
                        add(min(key,pid),'SCREEN_PARTNER',max(key,pid),film,url,sentence)
    if matches:
        nodes[article]={'id':article,'kind':'Article','name':title}
        nodes[outlet]={'id':outlet,'kind':'Outlet','name':publisher}
        add(outlet,'PUBLISHED',article,'',url,title)

# Project only film credits whose press passages are present in this snapshot.
by_film=defaultdict(lambda:defaultdict(list))
for (src,rel,dst,film),(url,proof) in edges.items():
    if dst==film and rel in {'DIRECTED','ACTED_IN','PRODUCED','WROTE','SHOT'}:
        by_film[film][rel].append((src,url,proof))
for film,groups in by_film.items():
    cast=sorted(groups['ACTED_IN'])
    for i,(a,url1,q1) in enumerate(cast):
        for b,url2,q2 in cast[i+1:]:
            add(a,'CO_CAST',b,film,url1,' '.join((q1,' | ',url2,q2)))
    for rel,left,right in [('DIRECTED_ACTOR','DIRECTED','ACTED_IN'),('DIRECTOR_PRODUCER','DIRECTED','PRODUCED'),('DIRECTOR_WRITER','DIRECTED','WROTE'),('DIRECTOR_CINEMATOGRAPHER','DIRECTED','SHOT')]:
        for a,url1,q1 in groups[left]:
            for b,url2,q2 in groups[right]:
                if a!=b:
                    add(a,rel,b,film,url1,' '.join((q1,' | ',url2,q2)))
with (OUT/'nodes.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['id','kind','name']);w.writeheader();w.writerows(nodes[k] for k in sorted(nodes))
with (OUT/'edges.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['src','relation','dst','film','url','evidence','press'])
    for k,(url,s) in sorted(edges.items()):w.writerow([*k,url,s,url])
print('Nodes',Counter(n['kind'] for n in nodes.values()),'edges',Counter(k[1] for k in edges))
