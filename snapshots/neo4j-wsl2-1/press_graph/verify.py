"""Verify exported and stored graph counts and run a collaboration query."""
import csv,json,os
from collections import Counter
from pathlib import Path
from neo4j import GraphDatabase
root=Path(__file__).resolve().parent
with (root/'nodes.csv').open() as f:nodes={r['id']:r for r in csv.DictReader(f)}
with (root/'edges.csv').open() as f:edges=list(csv.DictReader(f))
assert all(r['src'] in nodes and r['dst'] in nodes and r['url'].startswith(('https://','http://')) and r['evidence'] for r in edges)
keys={(r['src'],r['relation'],r['dst'],r['film']) for r in edges}
assert len(keys)==len(edges)
expected=Counter(r['relation'] for r in edges)
with GraphDatabase.driver(os.environ['NEO4J_URI'],auth=(os.environ['NEO4J_USER'],os.environ['NEO4J_PASSWORD'])) as driver:
    with driver.session(database=os.environ.get('NEO4J_DATABASE','neo4j')) as s:
        stored_nodes=s.run('MATCH (n:PressEntity) RETURN count(n) AS c').single()['c']
        counts={r['type']:r['c'] for r in s.run("MATCH (:PressEntity)-[r {layer:'press'}]->(:PressEntity) RETURN type(r) AS type,count(*) AS c")}
        assert stored_nodes==len(nodes) and counts==expected
        top=s.run("MATCH (n:PressEntity)-[r:DIRECTED_ACTOR {layer:'press'}]->(a) RETURN n.name AS director,count(distinct a) AS actors ORDER BY actors DESC,director LIMIT 10").data()
summary={'nodes':stored_nodes,'edges':len(edges),'relations':counts,'kinds':Counter(n['kind'] for n in nodes.values()),'directors':top}
(root/'verified.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(stored_nodes,len(edges),len(counts))
