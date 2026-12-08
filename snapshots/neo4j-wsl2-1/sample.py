"""Produce a reproducible source-side worksheet, including both original credit cells."""
from crawl import *
import csv,random,re
nodes={r['id']:r['name'] for r in csv.DictReader((DATA/'nodes.csv').open())}
rows=list(csv.DictReader((DATA/'edges.csv').open()))
sample=random.Random(20261207).sample(rows,80)
def excerpt(s,n):
    i=s.casefold().find(n.casefold())
    return s[max(0,i-12):max(0,i)+max(35,len(n)+15)]
with (DATA/'review.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['i','s','r','d','film','source','original','judgment'])
    for i,r in enumerate(sample):
        d=get(r['url']);src=nodes[r['src']];dst=nodes[r['dst']]
        fields={re.sub(r'\s+',' ',t.find('th').text_content()).strip():' '.join(' '.join(t.find('td').xpath('.//text()[not(ancestor::style or ancestor::sup)]')).split()) for t in d.xpath('(//table[contains(@class,"infobox")])[1]//tr[th and td]')}
        labels=r['evidence'].split(' | ')[0]
        q=excerpt(fields.get(labels,''),src) if r['relation']!='DIRECTED_ACTOR' else fields['Đạo diễn']+' / '+excerpt(fields['Diễn viên'],dst)
        print(i,src,r['relation'],dst,'>',q)
        w.writerow([i,src,r['relation'],dst,r['film'],r['url'],q,''])
