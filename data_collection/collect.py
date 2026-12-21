"""Revisit the film and newspaper URLs in Du-an-tich-hop.zip."""
import argparse
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from urllib.parse import quote, urlsplit, urljoin
from urllib.request import Request, urlopen

from lxml import html

from dataset import export, read_archive, summarize


def clean(value):
    return " ".join(value.split())


def download(url):
    try:
        request = Request(quote(url, safe=":/?%&=+(),@;-_"), headers={
            "User-Agent": "FilmNetworkResearch/2.0 (+https://github.com/lxndc/vietnam-film-network)"
        })
        with urlopen(request, timeout=15) as response:
            body = response.read(6_000_001)
        if len(body) > 6_000_000:
            raise ValueError("Trang vượt giới hạn 6 MB")
        return html.fromstring(body.decode("utf-8", errors="replace")), None
    except (OSError, ValueError, html.etree.LxmlError) as exc:
        return None, str(exc)


def fetch(urls, workers, errors):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for url, (page, error) in zip(urls, pool.map(download, urls)):
            if error:
                errors[url] = error
            else:
                yield url, page


def article(page):
    title = clean(page.xpath("string((//h1)[1])") or page.xpath("string(//title)"))
    for element in page.xpath("//nav|//footer|//aside|//script|//style|//figure"):
        element.drop_tree()
    candidates = page.xpath(
        '//article | //*[@itemprop="articleBody"] | //*[contains(@class,"detail-content") '
        'or contains(@class,"fck_detail") or contains(@class,"detail-cmain") '
        'or contains(@class,"content-detail") or contains(@class,"detail__content") '
        'or @id="main-detail-body"]'
    )
    sections = []
    for container in candidates:
        lines = [clean(p.text_content()) for p in container.iter("p")]
        sections.append(list(dict.fromkeys(line for line in lines if line)))
    paragraphs = max(sections, key=lambda lines: sum(map(len, lines)), default=[])
    if title and sum(map(len, paragraphs)) >= 250:
        return title, paragraphs
    return None


def credits(page, fields):
    for row in page.xpath('//table[contains(@class,"infobox")]//tr[th and td]'):
        label = clean(row.find("th").text_content()).rstrip(":")
        if label not in fields:
            continue
        cell = row.find("td")
        for item in cell.xpath(".//sup|.//style|.//script"):
            item.drop_tree()
        for item in cell.xpath(".//br|.//li"):
            item.tail = "\n" + (item.tail or "")
        for value in re.split(r"[\n,;•]", cell.text_content()):
            name = clean(value)
            if 1 < len(name) <= 90 and name[0].isupper():
                yield fields[label], name, label + " | " + name


def refresh(tables, workers, limit):
    nodes, edges, news, newsroom = tables
    names = {n["id"]: n["name"] for n in nodes}
    fields = {}
    aliases = defaultdict(set)
    films = {}
    for edge in edges:
        source = edge["src"]
        films[edge["url"]] = edge["film"]
        label, sep, _ = edge["evidence"].partition(" | ")
        if sep and edge["dst"] == edge["film"]:
            fields[label] = edge["relation"]
            aliases[edge["relation"], names[source]].add(source)

    errors = {}
    output = {}
    references = defaultdict(set)
    domains = {urlsplit(row[0]).hostname for row in news + newsroom}
    urls = sorted(url for url in films if urlsplit(url).hostname == "vi.wikipedia.org")
    for url, page in fetch(urls[:limit], workers, errors):
        film = films[url]
        cast = defaultdict(set)
        for relation, name, evidence in credits(page, fields):
            matches = aliases[relation, name]
            if len(matches) == 1:
                person = next(iter(matches))
                cast[relation].add(person)
                output[person, relation, film, film] = (url, evidence)
        if not cast:
            errors[url] = "Không tìm thấy tên khớp duy nhất trong danh mục"
            continue
        for director, actor in product(cast["DIRECTED"], cast["ACTED_IN"]):
            if director != actor:
                proof = f"Đạo diễn: {names[director]} | Diễn viên: {names[actor]}"
                output[director, "DIRECTED_ACTOR", actor, film] = (url, proof)
        for href in page.xpath('//cite//a[@href]/@href'):
            link = urlsplit(urljoin(url, href))
            if link.scheme in ("http", "https") and link.hostname in domains:
                references[link._replace(fragment="").geturl()].add(film)

    if not output:
        raise RuntimeError(f"Không lấy được dữ liệu phim. Lỗi mẫu: {list(errors.items())[:2]}")
    active = {key[i] for key in output for i in (0, 2)}
    for url, _, refs, _ in news:
        if active.intersection(refs):
            references[url].update(active.intersection(refs))
    selected = sorted(references)[:limit]
    direct = sorted({row[0] for row in newsroom} - references.keys())[:limit]
    linked, independent = [], []
    for url, page in fetch(selected + direct, workers, errors):
        parsed = article(page)
        if parsed:
            title, paragraphs = parsed
            destination = linked if url in references else independent
            destination.append([url, title, sorted(references.get(url, [])), paragraphs])
        else:
            errors[url] = "Thiếu tiêu đề hoặc nội dung quá ngắn"
    rows = [dict(src=a, relation=r, dst=b, film=f, url=url, evidence=proof, press="")
            for (a, r, b, f), (url, proof) in sorted(output.items())]
    return ([n for n in nodes if n["id"] in active], rows, linked, independent), errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--refresh", action="store_true", help="Tải lại từ web")
    parser.add_argument("--limit", type=int, help="Số URL tối đa mỗi nhóm khi tải lại")
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=4)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Chọn thư mục đầu ra mới")
    if args.limit is not None and (not args.refresh or args.limit < 1):
        parser.error("--limit cần --refresh và số dương")
    tables = read_archive(args.archive)
    errors = {}
    if args.refresh:
        summarize(*tables)
        tables, errors = refresh(tables, args.workers, args.limit)
    export(args.out, tables, errors)


if __name__ == "__main__":
    main()
