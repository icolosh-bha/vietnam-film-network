"""Discover recent articles directly from public cinema sections on Vietnamese news sites."""
from crawl import DATA,get,batch
from urllib.parse import urljoin,urlsplit
import json,re
sections=['https://vnexpress.net/giai-tri/phim','https://tuoitre.vn/van-hoa/dien-anh.htm','https://thanhnien.vn/van-hoa/dien-anh.htm','https://vietnamnet.vn/giai-tri/phim','https://vtv.vn/phim-vtv.htm']
urls=set()
for section,d in batch(get,sections):
    for href in d.xpath('//h2//a/@href|//h3//a/@href'):
        url=urljoin(section,href).split('?')[0]
        if urlsplit(url).hostname==urlsplit(section).hostname and re.search(r'\d{5,}.*\.html?$',url):
            urls.add(url)
print(len(urls),'article links')
articles=DATA/'newsroom.jsonl'
with articles.open('w') as f:
    for url,d in batch(get,urls):
        title=' '.join(d.xpath('//h1[1]//text()')).strip()
        paras=list(dict.fromkeys(' '.join(p.text_content().split()) for p in d.xpath('//article//p | //div[contains(@class,"detail-content") or contains(@class,"fck_detail") or contains(@class,"detail-cmain")]//p')))
        if title and sum(map(len,paras))>250:print(json.dumps([url,title,[],paras],ensure_ascii=False),file=f)
