from pathlib import Path
import csv, tempfile, os
import kuzu

data=Path(__file__).resolve().parent/'data'
with tempfile.TemporaryDirectory(dir=data) as tmp:
    path=Path(tmp)/'graph'
    db=kuzu.Database(str(path),buffer_pool_size=256*1024**2,max_num_threads=2)
    conn=kuzu.Connection(db)
    conn.execute('CREATE NODE TABLE Entity(id STRING, kind STRING, name STRING, PRIMARY KEY(id))')
    conn.execute(f"COPY Entity FROM '{data}/nodes.csv' (HEADER=true)")
    groups={}
    with (data/'edges.csv').open() as f:
        for src,role,dst,film,url,quote,press in list(csv.reader(f))[1:]:
            groups.setdefault(role,[]).append((src,dst,film,url,quote,press))
    for role,rows in groups.items():
        assert role.replace('_','').isalpha()
        conn.execute(f'CREATE REL TABLE {role}(FROM Entity TO Entity, film STRING, url STRING, evidence STRING, press STRING)')
        part=Path(tmp)/'part.csv'
        with part.open('w',newline='') as f: csv.writer(f).writerows(rows)
        conn.execute(f"COPY {role} FROM '{part}' (HEADER=false)")
    for pattern in ['(n:Entity)','()-[r]->()','(:Entity)-[:DIRECTED]->(:Entity)<-[:ACTED_IN]-(:Entity)']:
        print(pattern,conn.execute('MATCH '+pattern+' RETURN count(*)').get_next())
    conn.close()
    db.close()
    os.replace(path,data/'phim.kuzu')
