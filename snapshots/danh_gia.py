"""Tạo bộ câu hỏi từ đồ thị và đánh giá 3 cấu hình: none / text / graph.

  py danh_gia.py tao  --so 10                       # sinh questions.csv
  py danh_gia.py chay --model qwen2.5:7b            # chạy mô hình, so sánh 3 chế độ
  py danh_gia.py chay --khong-llm                   # chỉ đo khả năng truy hồi (không cần Ollama)

Cần nodes.csv, edges.csv trong thư mục hiện tại (hoặc dùng --thu-muc).
"""
import argparse
import random
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

from graphrag import GraphRAG, clean_name, norm


def load(folder):
    rd = lambda n: pd.read_csv(Path(folder) / n, dtype=str, encoding="utf-8-sig").fillna("")
    return GraphRAG(rd("nodes.csv"), rd("edges.csv"))


def tao(rag, n, seed):
    rnd = random.Random(seed)
    K, N = rag.kind, rag.name
    unique = lambda i: len(rag.index.get(norm(clean_name(N[i])), [])) == 1 and len(clean_name(N[i])) >= 4
    d_of, f_of, comp_of, f_of_c, cast, f_of_a = (defaultdict(set) for _ in range(6))
    for u, v, d in rag.G.edges(data=True):
        a, b = (u, v) if K[u] != "Film" else (v, u)         # a: không phải phim, b: phim
        if K[b] != "Film":
            continue
        if d["rel"] == "DIRECTED" and K[a] == "Person":
            d_of[b].add(a); f_of[a].add(b)
        elif d["rel"] == "PRODUCTION_COMPANY" and K[a] == "Organization":
            comp_of[b].add(a); f_of_c[a].add(b)
        elif d["rel"] == "ACTED_IN" and K[a] == "Person":
            cast[b].add(a); f_of_a[a].add(b)
    nm = lambda i: clean_name(N[i])
    qs = []

    def pick(cands, k):
        rnd.shuffle(cands); return cands[:k]

    for f in pick([f for f in d_of if len(d_of[f]) == 1 and unique(f)], n):
        qs.append(("1-hop", 1, f"Ai là đạo diễn của phim {nm(f)}?", [nm(next(iter(d_of[f])))]))
    for f in pick([f for f in comp_of if len(comp_of[f]) == 1 and unique(f)], n):
        qs.append(("1-hop", 1, f"Hãng nào sản xuất phim {nm(f)}?", [nm(next(iter(comp_of[f])))]))
    c = []
    for f in d_of:
        if len(d_of[f]) == 1 and unique(f):
            d = next(iter(d_of[f])); others = [g for g in f_of[d] if g != f and unique(g)]
            if 1 <= len(others) <= 5:
                c.append((f, others))
    for f, others in pick(c, n):
        qs.append(("2-hop", 2, f"Đạo diễn của phim {nm(f)} còn đạo diễn những phim nào khác?",
                   [nm(g) for g in others]))
    c = []
    for f in comp_of:
        if len(comp_of[f]) == 1 and unique(f):
            o = next(iter(comp_of[f])); others = [g for g in f_of_c[o] if g != f and unique(g)]
            if 1 <= len(others) <= 5:
                c.append((f, others))
    for f, others in pick(c, n):
        qs.append(("2-hop", 2, f"Hãng sản xuất phim {nm(f)} còn sản xuất những phim nào khác?",
                   [nm(g) for g in others]))
    c = []
    for f in cast:
        if unique(f):
            for p in cast[f]:
                for g in f_of_a[p]:
                    com = [x for x in cast[f] & cast[g] if unique(x)]
                    if g != f and unique(g) and 1 <= len(com) <= 3:
                        c.append((f, g, com))
    seen = set()
    c = [x for x in c if not ((x[0], x[1]) in seen or seen.add((x[0], x[1])))]
    for f, g, com in pick(c, n):
        qs.append(("2-hop", 2, f"Phim {nm(f)} và phim {nm(g)} có diễn viên nào đóng chung?",
                   [nm(x) for x in com]))
    df = pd.DataFrame(qs, columns=["loai", "hop", "cau_hoi", "dap_an"])
    df["dap_an"] = df["dap_an"].map(lambda x: "|".join(x))
    df.insert(0, "id", range(1, len(df) + 1))
    df.to_csv("questions.csv", index=False, encoding="utf-8-sig")
    print(f"Đã tạo questions.csv: {len(df)} câu\n", df.groupby(["loai", "hop"]).size())
    print("Gợi ý: tự viết thêm 10-20 câu 3 bước (hop=3) và câu hỏi dựa trên nội dung bài báo, "
          "vì câu sinh tự động chỉ kiểm tra tính nhất quán với đồ thị.")


def frac(gold, text):
    t = f" {norm(text)} "
    return sum(f" {norm(g)} " in t for g in gold) / len(gold)


def chay(rag, model, modes, use_llm, limit):
    qs = pd.read_csv("questions.csv", dtype=str, encoding="utf-8-sig").fillna("")
    if limit:
        qs = qs.head(limit)
    rows = []
    for r in qs.itertuples():
        gold = r.dap_an.split("|")
        for m in modes:
            try:
                res = rag.answer(r.cau_hoi, mode=m, model=model, use_llm=use_llm)
            except Exception as e:
                sys.exit(f"Lỗi khi gọi mô hình: {e}\nKiểm tra Ollama đang chạy và đã `ollama pull {model}`.")
            rows.append({"id": r.id, "hop": int(r.hop), "loai": r.loai, "che_do": m,
                         "cau_hoi": r.cau_hoi, "dap_an": r.dap_an,
                         "truy_hoi": frac(gold, res["context"]) if m != "none" else 0.0,
                         "tra_loi": res["answer"], "giay": res["seconds"],
                         "diem": frac(gold, res["answer"]) if use_llm else None})
        print(f"đã xong câu {r.id}/{len(qs)}", end="\r")
    df = pd.DataFrame(rows)
    df.to_csv("ketqua_chi_tiet.csv", index=False, encoding="utf-8-sig")
    df["dung_het"] = (df["diem"] == 1.0) if use_llm else None
    agg = {"truy_hoi": "mean"}
    if use_llm:
        agg.update(diem="mean", dung_het="mean", giay="mean")
    s = df.groupby(["che_do", "hop"]).agg(agg).round(3)
    print("\n\n=== TỔNG HỢP (truy_hoi: gold có trong ngữ cảnh đưa cho mô hình; "
          "diem: tỉ lệ đáp án có trong câu trả lời; dung_het: đúng toàn bộ) ===")
    print(s)
    s.to_csv("ketqua_tong_hop.csv", encoding="utf-8-sig")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("lenh", choices=["tao", "chay"])
    ap.add_argument("--thu-muc", default=".")
    ap.add_argument("--so", type=int, default=10, help="số câu mỗi loại khi tạo")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--modes", nargs="+", default=["none", "text", "graph"])
    ap.add_argument("--khong-llm", action="store_true")
    ap.add_argument("--gioi-han", type=int, default=0, help="chỉ chạy N câu đầu (để thử)")
    a = ap.parse_args()
    rag = load(a.thu_muc)
    if a.lenh == "tao":
        tao(rag, a.so, a.seed)
    else:
        chay(rag, a.model, a.modes, not a.khong_llm, a.gioi_han)