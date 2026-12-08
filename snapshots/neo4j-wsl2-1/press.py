from crawl import *
from urllib.parse import urlparse
from collections import defaultdict
import re

refs=defaultdict(set)
for url in json.loads((DATA/'pages.json').read_text()):
    if not (CACHE/(hashlib.sha256(url.encode()).hexdigest()+'.gz')).exists(): continue
    d=get(url)
    for a in d.xpath('//a[@href]/@href'):
        host=urlparse(a).hostname or ''
        if host in {'vtv.vn','vnexpress.net','thanhnien.vn','tuoitre.vn','vietnamnet.vn'} and len(a.split('/')[-1])>22:
            refs[a].add(url)
def article(url):
    d=get(url)
    return ' '.join(' '.join(p.itertext()).strip() for p in d.xpath('//article//p | //div[contains(@class,"content") or contains(@class,"detail")]//p'))
with (DATA/'press.jsonl').open('w') as f:
    for a,t in batch(article, sorted(refs)[:240]):
        if len(t)>200: print(json.dumps([a,sorted(refs[a]),t],ensure_ascii=False),file=f,flush=True)
