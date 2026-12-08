"""Draw a deterministic audit sample; never overwrite an existing scored sample."""
from pathlib import Path
import csv,random
d=Path(__file__).resolve().parent
with (d/'edges.csv').open() as f: rows=list(csv.DictReader(f))
with (d/'nodes.csv').open() as f:names={r['id']:r['name'] for r in csv.DictReader(f)}
out=d/'audit_news.csv'
with out.open('x',newline='') as f:
    w=csv.writer(f);w.writerow(['index','src','relation','dst','film','url','evidence','pass','note'])
    for i,r in enumerate(random.Random(217).sample(rows,min(100,len(rows)))):
        w.writerow([i,r['src'],r['relation'],r['dst'],r['film'],r['url'],r['evidence'],'',''])
        src=names[r['src']];dst=names[r['dst']]
        quote=r['evidence']
        where=quote.casefold().find(dst.casefold())
        if where<0:where=quote.casefold().find(src.casefold())
        print(i,r['relation'],src[:32],dst[:36],quote[max(0,where-28):max(0,where)+95])
