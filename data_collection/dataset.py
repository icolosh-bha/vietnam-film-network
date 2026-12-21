"""Read only the four data files from the team's Drive archive."""
import csv
import io
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZipFile

FILES = ("nodes.csv", "edges.csv", "news.jsonl", "newsroom.jsonl")
COLUMNS = ("src", "relation", "dst", "film", "url", "evidence", "press")


def read_archive(path):
    with ZipFile(path) as archive:
        tables = []
        for name in FILES:
            matches = [p for p in archive.namelist() if p.endswith("inputs/data/" + name)]
            if len(matches) != 1:
                raise ValueError(f"Thiếu hoặc trùng tệp inputs/data/{name}")
            with io.TextIOWrapper(archive.open(matches[0]), encoding="utf-8-sig") as stream:
                if name.endswith(".csv"):
                    tables.append(list(csv.DictReader(stream)))
                else:
                    tables.append([json.loads(line) for line in stream if line.strip()])
    return tables


def summarize(nodes, edges, news, newsroom):
    ids = {row["id"] for row in nodes}
    films = {row["id"] for row in nodes if row["kind"] == "Film"}
    if len(ids) != len(nodes):
        raise ValueError("Trùng mã thực thể")
    keys = set()
    for edge in edges:
        key = tuple(edge[col] for col in COLUMNS[:4])
        if key in keys or edge["src"] not in ids or edge["dst"] not in ids or edge["film"] not in films:
            raise ValueError(f"Cạnh trùng hoặc sai định danh: {key}")
        keys.add(key)
    sources = {}
    for url, title, refs, paragraphs in news + newsroom:
        if not title or not paragraphs or not isinstance(paragraphs, list) or not set(refs) <= films:
            raise ValueError(f"Bản ghi bài báo không hợp lệ: {url}")
        sources[url] = urlsplit(url).hostname
    return {
        "nodes": len(ids), "kinds": dict(Counter(n["kind"] for n in nodes)),
        "edges": len(keys), "relations": dict(Counter(e["relation"] for e in edges)),
        "news": len(news), "newsroom": len(newsroom), "unique_urls": len(sources),
        "outlets": dict(Counter(sources.values())),
    }


def export(folder, tables, errors):
    stats = summarize(*tables)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    for name, rows in zip(FILES, tables):
        with (folder / name).open("w", encoding="utf-8", newline="") as stream:
            if name.endswith(".csv"):
                fields = COLUMNS if name == "edges.csv" else ("id", "kind", "name")
                writer = csv.DictWriter(stream, fields)
                writer.writeheader()
                writer.writerows(rows)
            else:
                for row in rows:
                    print(json.dumps(row, ensure_ascii=False), file=stream)
    stats["failed_requests_or_parses"] = len(errors)
    for name, obj in [("summary", stats), ("errors", errors)]:
        (folder / (name + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
