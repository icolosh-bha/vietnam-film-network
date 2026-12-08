"""Cache public pages and discover Vietnamese film pages by production year."""
import concurrent.futures as cf
import gzip
import hashlib
import json
import os
import threading
from pathlib import Path
from urllib.parse import urljoin, quote, unquote
from urllib.request import Request, urlopen
from lxml import html

BASE = 'https://vi.wikipedia.org'
DATA = Path(__file__).resolve().parent / 'data'
CACHE = DATA / 'cache'
CACHE.mkdir(exist_ok=True, parents=True)
lock = threading.Lock()

def get(url):
    path = CACHE / (hashlib.sha256(url.encode()).hexdigest()+'.gz')
    if not path.exists():
        req = Request(quote(url, safe=':/%?=&+'), headers={'User-Agent':'VietnamFilmAcademicGraph/1.0'})
        with urlopen(req, timeout=15) as r:
            raw = r.read()
        temp = path.with_suffix('.tmp'+str(threading.get_ident()))
        temp.write_bytes(gzip.compress(raw))
        os.replace(temp,path)
    return html.fromstring(gzip.decompress(path.read_bytes()).decode('utf-8','replace'))

def category(title):
    url = BASE+'/wiki/'+title
    d = get(url)
    links = lambda id: {unquote(urljoin(BASE,a)) for a in d.xpath('//*[@id=$id]//div[contains(@class,"mw-category")]//a/@href',id=id) if a.startswith('/wiki/')}
    return links('mw-subcategories'),links('mw-pages')

def batch(fn, items):
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        jobs={pool.submit(fn,x):x for x in sorted(items)}
        for job in cf.as_completed(jobs):
            try: yield jobs[job],job.result()
            except Exception as e:
                with lock, (DATA/'errors.log').open('a') as f: print(jobs[job],e,file=f)

def discover():
    roots=['Thể_loại:Phim_Việt_Nam_theo_năm','Thể_loại:Phim_truyền_hình_Việt_Nam_theo_năm_phát_sóng','Thể_loại:Phim_của_đạo_diễn_Việt_Nam','Thể_loại:Phim_theo_đơn_vị_sản_xuất_Việt_Nam','Thể_loại:Phim_truyền_hình_Việt_Nam']
    frontier=set(roots)
    seen=set()
    pages=set()
    for depth in range(3):
        seen.update(frontier)
        subs=set()
        for _,(children,members) in batch(category,frontier):
            pages.update(p for p in members if ':' not in p.split('/wiki/')[-1])
            subs.update(c.split('/wiki/')[-1] for c in children)
        frontier=subs-seen
    (DATA/'pages.json').write_text(json.dumps(sorted(pages),ensure_ascii=False))
    print('Pages',len(pages),flush=True)
    return pages

if __name__=='__main__':
    for _,_ in batch(get,discover()): pass
