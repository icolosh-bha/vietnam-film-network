"""Load the reviewed CSV snapshot into a designated Neo4j 5 database."""
import csv, os, itertools
from pathlib import Path
from neo4j import GraphDatabase

import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--layer', choices=('press','wiki'),default='press')
args=parser.parse_args()
root=Path(__file__).resolve().parent
data=root/('press_graph' if args.layer=='press' else 'data')
label='PressEntity' if args.layer=='press' else 'WikiEntity'
source=args.layer
with GraphDatabase.driver(os.environ['NEO4J_URI'],auth=(os.environ['NEO4J_USER'],os.environ['NEO4J_PASSWORD'])) as driver:
    with driver.session(database=os.environ.get('NEO4J_DATABASE','neo4j')) as session:
        session.run('CREATE CONSTRAINT filmgraph_id IF NOT EXISTS FOR (n:FilmEntity) REQUIRE n.id IS UNIQUE').consume()
        def load(rows,query):
            it=iter(rows)
            while batch:=list(itertools.islice(it,1000)):
                session.execute_write(lambda tx: tx.run('UNWIND $rows AS row '+query,rows=batch).consume())
        with (data/'nodes.csv').open() as f:
            load(csv.DictReader(f),'MERGE (n:FilmEntity {id:row.id}) SET n:'+label+', n.kind=row.kind,n.name=row.name')
        with (data/'edges.csv').open() as f:
            for role,rows in itertools.groupby(sorted(csv.DictReader(f),key=lambda r:r['relation']),key=lambda r:r['relation']):
                if not role.replace('_','').isascii() or not role.replace('_','').isalpha(): raise ValueError(role)
                load(rows,'MATCH (a:FilmEntity {id:row.src}),(b:FilmEntity {id:row.dst}) '+f'MERGE (a)-[r:{role} {{film:row.film,layer:\'{source}\'}}]->(b) SET r.url=row.url,r.evidence=row.evidence,r.press=row.press,r.layer=\'{source}\'')
