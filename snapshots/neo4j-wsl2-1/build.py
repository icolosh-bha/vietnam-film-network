from crawl import *
from collections import Counter, defaultdict
import csv, re, random, unicodedata
from lxml import etree
from urllib.parse import urlsplit

roles={'Đạo diễn':'DIRECTED','Diễn viên':'ACTED_IN','Kịch bản':'WROTE','Biên kịch':'WROTE','Quay phim':'SHOT','Dựng phim':'EDITED','Âm nhạc':'COMPOSED','Soạn nhạc':'COMPOSED','Người dẫn chuyện':'NARRATED','Lồng tiếng':'VOICED','Giám chế':'EXEC_PRODUCED','Giám đốc sáng tạo':'CREATIVE_DIRECTED','Cốt truyện':'WROTE_STORY','Công ty sản xuất':'PRODUCTION_COMPANY','Hãng sản xuất':'PRODUCTION_COMPANY','Nhà sản xuất':'PRODUCED','Sản xuất':'PRODUCED','Phát hành':'DISTRIBUTED','Mạng truyền hình':'BROADCAST'}
org={'PRODUCTION_COMPANY','DISTRIBUTED','BROADCAST'}
def clean(s): return ' '.join(unicodedata.normalize('NFC',s).split())
def entries(td):
    links={clean(a.text_content()):unquote(urlsplit(a.get('href','')).path).split('/wiki/')[-1].replace('_',' ') for a in td.xpath('.//a[not(contains(@href,"action=edit"))]') if '/wiki/' in a.get('href','')}
    for el in td.xpath('.//sup|.//style|.//script'): el.drop_tree()
    for el in td.xpath('.//br|.//li'): el.tail='\n'+(el.tail or '')
    for raw in re.split(r'[\n;•]|,\s+|\s+&\s+',td.text_content()):
        name=clean(re.sub(r'^(?:NSND|NSƯT)\s+','',raw.strip()))
        if not (1<len(name)<75 and name[0].isupper()) or re.search(r'[=:/\[\]!?]|\bvai\b',name): continue
        yield name,links.get(name,'')
items=[]; aliases=defaultdict(set)
for url in json.loads((DATA/'pages.json').read_text()):
    if not (CACHE/(hashlib.sha256(url.encode()).hexdigest()+'.gz')).exists(): continue
    d=get(url)
    rows=d.xpath('(//table[contains(@class,"infobox")])[1]//tr[th and td]')
    fields={clean(r.find('th').text_content()):r.find('td') for r in rows}
    if 'Quốc gia' not in fields or 'Việt Nam' not in fields['Quốc gia'].text_content() or 'Đạo diễn' not in fields: continue
    genre=clean(fields['Thể loại'].text_content()).lower() if 'Thể loại' in fields else ''
    if any(term in genre for term in ('trò chơi','gameshow','thực tế')) or 'Giám khảo' in fields: continue
    title=d.xpath('string(//title)').split(' – Wikipedia')[0]
    for label,td in fields.items():
        if label not in roles: continue
        quote_text=clean(' '.join(td.xpath('.//text()[not(ancestor::style or ancestor::sup or ancestor::script)]')))
        for name,target in entries(td):
            role=roles[label]
            kind='Organization' if role in org else 'Person'
            if role=='PRODUCED' and re.search('phim|Film|Studio|Media|Entertainment|Công ty',name,re.I): kind='Organization'
            if target: aliases[kind,name].add(target)
            items.append((title,url,kind,name,target,role,label+' | '+quote_text))
nodes={}; edges={}; credits=defaultdict(lambda:defaultdict(set))
def node(kind,key,name):
    idx=kind+'|'+key
    nodes.setdefault(idx,(idx,kind,name))
    return idx
for title,url,kind,name,target,role,q in items:
    candidates=aliases[kind,name]
    if not target and len(candidates)>1: continue
    src=node(kind,target or next(iter(candidates),name),name)
    film=node('Film',title,title)
    edges[src,role,film,film]=[url,q,'']
    credits[film][role].add(src)
for film,byrole in credits.items():
    for director in byrole['DIRECTED']:
        for actor in byrole['ACTED_IN']-{director}:
            edges[director,'DIRECTED_ACTOR',actor,film]=[edges[director,'DIRECTED',film,film][0],'Đạo diễn: '+nodes[director][2]+' | Diễn viên: '+nodes[actor][2],'']
# Require title and a matching role phrase in the same press sentence.
byurl=defaultdict(list)
for key,v in edges.items():
    if key[1]=='DIRECTED': byurl[v[0]].append(key)
press=DATA/'press.jsonl'
if press.exists():
    for line in press.open():
        news,urls,body=json.loads(line)
        for url in urls:
            for key in byurl[url]:
                person,_,film,_=key
                for s in re.split(r'(?<=[.!?])\s+',body):
                    if nodes[film][2].split(' (')[0].casefold() in s.casefold() and ('đạo diễn '+nodes[person][2]).casefold() in s.casefold():
                        edges[key][2]=news+' | '+clean(s)[:500];break
def write(name,header,rows):
    with (DATA/name).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
write('nodes.csv',['id','kind','name'],sorted(nodes.values()))
records=[(*k,*v) for k,v in sorted(edges.items())]
write('edges.csv',['src','relation','dst','film','url','evidence','press'],records)
write('audit.csv',['src','relation','dst','film','url','evidence','press','correct','note'],[(*r,'','') for r in random.Random(42).sample(records,min(300,len(records)))])
print(len(nodes),len(edges),Counter(k[1] for k in edges), 'press',sum(bool(v[2]) for v in edges.values()))
