"""Fetch film reporting referenced by Vietnamese film pages; retain paragraph boundaries."""
from crawl import BASE,CACHE,DATA,get,batch
import csv,hashlib,json,re,sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import random
from collections import defaultdict
from urllib.parse import urlsplit,unquote
hosts={'vtv.vn','vnexpress.net','thanhnien.vn','tuoitre.vn','vietnamnet.vn','tienphong.vn','dantri.com.vn','nld.com.vn','znews.vn','thethaovanhoa.vn','vov.vn','laodong.vn','plo.vn'}
refs=defaultdict(set)
for row in csv.DictReader((DATA/'edges.csv').open()):
    refs[row['url']].add(row['film'])
jobs=defaultdict(set)
for url,films in refs.items():
    d=get(url)
    for raw in d.xpath('//a[@href]/@href'):
        a=urlsplit(raw)
        if a.scheme in ('https','http') and a.hostname in hosts and len(a.path.split('/')[-1])>20:
            jobs[a._replace(fragment='',query='').geturl()].update(films)
def extract(url):
    d=get(url)
    title=' '.join(d.xpath('//h1[1]//text()')).strip()
    blocks=d.xpath('//article//p | //div[contains(@class,"detail-content") or contains(@class,"detail-cmain") or contains(@class,"fck_detail") or contains(@class,"content-detail") or contains(@class,"detail__content") or @id="main-detail-body"]//p')
    paragraphs=list(dict.fromkeys(' '.join(p.text_content().split()) for p in blocks if not p.xpath('ancestor::aside|ancestor::footer|ancestor::nav')))
    if title and sum(map(len,paragraphs))>250: return [url,title,sorted(jobs[url]),paragraphs]
out=DATA/'news.jsonl'
seen={json.loads(l)[0] for l in out.open()} if out.exists() else set()
print(len(jobs),'urls',flush=True)
pending=sorted(jobs.keys()-seen)
random.Random(2026).shuffle(pending)
with out.open('a') as f, ThreadPoolExecutor(max_workers=24) as pool:
    tasks={pool.submit(extract,u):u for u in pending}
    for task in as_completed(tasks):
        try: row=task.result()
        except Exception as exc:
            with (DATA/'errors.log').open('a') as log:print(tasks[task],exc,file=log)
            continue
        if row:print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
