"""GraphRAG cho đồ thị tri thức phim (press_graph).

Luồng:  câu hỏi -> liên kết thực thể -> lấy đồ thị con (đường nối + láng giềng 1-2 bước)
        -> thêm câu bằng chứng từ báo chí -> mô hình nhỏ (Ollama) trả lời có trích dẫn.

Ba chế độ để so sánh trong báo cáo:
  none  : chỉ mô hình, không truy hồi            (đối chứng 1)
  text  : RAG văn bản thuần, không dùng đồ thị     (đối chứng 2)
  graph : GraphRAG                                 (phương pháp chính)
"""
import itertools
import math
import re
import time
import unicodedata
from collections import Counter, defaultdict

import networkx as nx

ENTITY = {"Person", "Film", "Organization"}

# Từ phổ biến không được coi là tên thực thể (mở rộng thêm nếu thấy nhận nhầm)
STOP_KEYS = {"phim", "dien vien", "dao dien", "nguoi", "ai", "gi", "nao", "cua", "va", "la", "anh",
             "em", "chi", "ong", "ba", "me", "cha", "con", "co", "mot", "nhung", "cac", "nam",
             "that", "khong", "viet", "viet nam", "truyen hinh", "dien anh", "hang", "hang phim"}
TOK_STOP = {"la", "va", "cua", "co", "nhung", "cac", "mot", "nao", "gi", "ai", "khong", "cho",
            "duoc", "trong", "voi", "the", "nhu", "de", "phim", "nhung", "nao"}

# Từ khoá trong câu hỏi -> quan hệ cần ưu tiên khi lấy đồ thị con
REL_HINTS = {
    "dao dien": {"DIRECTED", "DIRECTED_ACTOR", "DIRECTOR_WRITER", "DIRECTOR_PRODUCER",
                 "DIRECTOR_CINEMATOGRAPHER"},
    "dien vien": {"ACTED_IN", "CO_CAST", "DIRECTED_ACTOR"},
    "dong": {"ACTED_IN", "CO_CAST"},
    "san xuat": {"PRODUCED", "PRODUCTION_COMPANY", "DIRECTOR_PRODUCER"},
    "hang": {"PRODUCTION_COMPANY"},
    "bien kich": {"WROTE", "DIRECTOR_WRITER"}, "viet": {"WROTE", "DIRECTOR_WRITER"},
    "phat song": {"BROADCAST"}, "dai": {"BROADCAST"}, "kenh": {"BROADCAST"},
    "nhac": {"COMPOSED"}, "quay": {"SHOT", "DIRECTOR_CINEMATOGRAPHER"}, "dung": {"EDITED"},
}

GLOSS = ("Ý nghĩa quan hệ: ACTED_IN = diễn viên đóng phim; DIRECTED = đạo diễn của phim; "
         "WROTE = biên kịch; PRODUCED = nhà sản xuất; PRODUCTION_COMPANY = hãng sản xuất phim; "
         "BROADCAST = đài/kênh phát sóng; SHOT = quay phim; COMPOSED = soạn nhạc; EDITED = dựng phim; "
         "CO_CAST = hai diễn viên cùng đóng một phim; DIRECTED_ACTOR = đạo diễn từng làm việc với "
         "diễn viên. Tên ghép như DIRECTOR_WRITER là đạo diễn kiêm biên kịch.")

SYSTEM_GRAPH = ("Bạn là trợ lý hỏi đáp về điện ảnh Việt Nam. CHỈ dùng thông tin trong phần dữ kiện "
                "được cung cấp, không dùng kiến thức bên ngoài. Trả lời ngắn gọn bằng tiếng Việt và "
                "ghi số trích dẫn như [1] cho các ý lấy từ trích đoạn báo chí. Nếu dữ kiện không đủ, "
                "trả lời đúng một câu: \"Không có trong đồ thị.\"\n" + GLOSS)
SYSTEM_NONE = ("Bạn là trợ lý hỏi đáp về điện ảnh Việt Nam. Trả lời ngắn gọn bằng tiếng Việt. "
               "Nếu không biết, hãy nói không biết.")


def strip_accents(s):
    s = unicodedata.normalize("NFD", str(s).replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", strip_accents(s).lower()).split())


def clean_name(name):
    """Bỏ phần chú thích cuối tên: 'Mai (phim 2024)' -> 'Mai'."""
    return re.sub(r"\s*\(.*?\)\s*$", "", str(name)).strip()


def tokens(s):
    return [t for t in norm(s).split() if len(t) > 1 and t not in TOK_STOP]


class GraphRAG:
    def __init__(self, nodes, edges):
        self.kind, self.name = {}, {}
        for i, k, n in zip(nodes["id"], nodes["kind"], nodes["name"]):
            self.kind[i], self.name[i] = k, n
        kind_of = lambda i: self.kind.get(i, i.split("|")[0])

        self.G = nx.MultiDiGraph()           # chỉ gồm người, phim, tổ chức
        self.mentions = defaultdict(list)    # thực thể -> [(câu bằng chứng, url)]
        docs = set()
        for e in edges.to_dict("records"):
            s, t, rel = e["src"], e["dst"], e["relation"]
            ev, url = str(e.get("evidence", "")).strip(), str(e.get("url", "")).strip()
            ks, kt = kind_of(s), kind_of(t)
            if ks == "Article" or kt == "Article":
                ent = t if ks == "Article" else s
                if kind_of(ent) in ENTITY and ev:
                    self.mentions[ent].append((ev, url)); docs.add((ev, url))
            elif ks in ENTITY and kt in ENTITY:
                self.G.add_edge(s, t, rel=rel, ev=ev, url=url)
                if ev:
                    self.mentions[s].append((ev, url)); self.mentions[t].append((ev, url))
                    docs.add((ev, url))
        for i in self.kind:
            if self.kind[i] in ENTITY:
                self.G.add_node(i)

        # chỉ mục tên -> id (không dấu, bỏ chú thích "(phim)")
        self.index = defaultdict(list)
        for i, n in self.name.items():
            if self.kind[i] in ENTITY:
                for key in {norm(clean_name(n)), norm(n)}:
                    if len(key) >= 3 and key not in STOP_KEYS and i not in self.index[key]:
                        self.index[key].append(i)
        self.keys = sorted(self.index, key=len, reverse=True)

        # chỉ mục văn bản cho chế độ "text"
        self.docs = sorted(docs)
        self.inv = defaultdict(list)
        for di, (ev, _) in enumerate(self.docs):
            for tok in set(tokens(ev)):
                self.inv[tok].append(di)

    # ---------- 1. liên kết thực thể ----------
    def link(self, question, max_seeds=4):
        qn = f" {norm(question)} "
        found = []
        for key in self.keys:
            pat = f" {key} "
            pos = qn.find(pat)
            if pos >= 0:
                ids = self.index[key]
                best = max(ids, key=lambda i: self.G.degree(i) if i in self.G else 0)
                if best not in [b for _, b in found]:
                    found.append((pos, best))
                qn = qn.replace(pat, " _ ")
                if len(found) >= max_seeds:
                    break
        return [i for _, i in sorted(found)]

    # ---------- 2. lấy đồ thị con ----------
    def _edges_of(self, n):
        for u, v, d in self.G.out_edges(n, data=True):
            yield u, d["rel"], v, d
        for u, v, d in self.G.in_edges(n, data=True):
            yield u, d["rel"], v, d

    def _between(self, x, y):
        for u, v in ((x, y), (y, x)):
            for d in (self.G.get_edge_data(u, v) or {}).values():
                yield u, d["rel"], v, d

    def retrieve(self, question, hops=2, max_facts=40, max_ev=6):
        seeds = self.link(question)
        qn = norm(question)
        prefer = set().union(*[r for k, r in REL_HINTS.items() if k in qn]) if any(
            k in qn for k in REL_HINTS) else set()
        facts, seen = [], set()

        def add(u, rel, v, d):
            if (u, rel, v) not in seen and len(facts) < max_facts:
                seen.add((u, rel, v)); facts.append((u, rel, v, d))

        path_nodes = set()
        U = self.G.to_undirected(as_view=True)
        for a, b in itertools.combinations(seeds, 2):   # đường nối giữa các thực thể trong câu hỏi
            try:
                p = nx.shortest_path(U, a, b)
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                continue
            if len(p) - 1 <= 4:
                for x, y in zip(p, p[1:]):
                    for edge in self._between(x, y):
                        add(*edge)
                path_nodes |= set(p)

        frontier, visited = list(seeds), set(seeds)
        for h in range(hops):                            # mở rộng láng giềng
            nxt, cap = [], (25 if h == 0 else 12)
            for n in frontier:
                es = sorted(self._edges_of(n), key=lambda e: e[1] not in prefer)
                for u, rel, v, d in es[:cap]:
                    add(u, rel, v, d)
                    for m in (u, v):
                        if m not in visited:
                            visited.add(m); nxt.append(m)
            frontier = nxt

        # chọn câu bằng chứng
        focus = list(dict.fromkeys(seeds + list(path_nodes)))
        qtok = set(tokens(question))
        seed_keys = [norm(clean_name(self.name[s])) for s in seeds]
        cands = {}
        for n in focus:
            for ev, url in self.mentions.get(n, []):
                if ev not in cands:
                    en = norm(ev)
                    sc = 3 * sum(f" {k} " in f" {en} " for k in seed_keys) + len(qtok & set(en.split()))
                    cands[ev] = (sc, url)
        evs = sorted(cands.items(), key=lambda x: -x[1][0])[:max_ev]
        evidences = [{"text": ev, "url": url} for ev, (sc, url) in evs if sc > 0]

        lines = ["DỮ KIỆN TỪ ĐỒ THỊ:"] + [
            f"- {self.name[u]} ({self.kind[u]}) --{rel}--> {self.name[v]} ({self.kind[v]})"
            for u, rel, v, _ in facts]
        if evidences:
            lines += ["", "TRÍCH ĐOẠN BÁO CHÍ:"] + [f"[{i}] {e['text'][:400]}"
                                                     for i, e in enumerate(evidences, 1)]
        return {"seeds": seeds, "facts": facts, "evidences": evidences,
                "triples": [(u, rel, v) for u, rel, v, _ in facts], "context": "\n".join(lines)}

    # ---------- 2b. đối chứng: RAG văn bản thuần ----------
    def retrieve_text(self, question, k=6):
        qt, N, score = set(tokens(question)), max(len(self.docs), 1), Counter()
        for t in qt:
            ids = self.inv.get(t, [])
            if ids:
                w = math.log(1 + N / len(ids))
                for d in ids:
                    score[d] += w
        evidences = [{"text": self.docs[d][0], "url": self.docs[d][1]}
                     for d, _ in score.most_common(k)]
        ctx = "TRÍCH ĐOẠN BÁO CHÍ:\n" + "\n".join(
            f"[{i}] {e['text'][:400]}" for i, e in enumerate(evidences, 1))
        return {"seeds": [], "facts": [], "evidences": evidences, "triples": [], "context": ctx}

    # ---------- 3. trả lời ----------
    @staticmethod
    def _llm(system, user, model):
        try:
            import ollama
        except ImportError:
            raise RuntimeError("Chưa cài ollama. Chạy: py -m pip install ollama")
        r = ollama.chat(model=model, messages=[{"role": "system", "content": system},
                                               {"role": "user", "content": user}],
                        options={"temperature": 0, "num_ctx": 4096})
        return r["message"]["content"].strip()

    def answer(self, question, mode="graph", model="qwen2.5:7b", use_llm=True, **kw):
        t0 = time.time()
        if mode == "graph":
            res = self.retrieve(question, **kw)
        elif mode == "text":
            res = self.retrieve_text(question)
        else:
            res = {"seeds": [], "facts": [], "evidences": [], "triples": [], "context": ""}
        res["mode"] = mode
        res["answer"] = ""
        if use_llm:
            if mode == "none":
                res["answer"] = self._llm(SYSTEM_NONE, question, model)
            else:
                res["answer"] = self._llm(SYSTEM_GRAPH, f"{res['context']}\n\nCÂU HỎI: {question}", model)
        res["seconds"] = round(time.time() - t0, 2)
        return res
