"""Phân tích mạng xã hội: thế giới nhỏ, PageRank, cộng đồng, hạt nhân (k-core).
Cách chạy:  py sna.py [thư_mục_chứa_nodes.csv_và_edges.csv]
Kết quả lưu vào thư mục  sna_output/
"""
import sys, json, random, time
from collections import Counter
from pathlib import Path

import networkx as nx
import pandas as pd

import argparse
ap = argparse.ArgumentParser()
ap.add_argument("folder", nargs="?", default=".", help="thư mục chứa nodes.csv, edges.csv")
ap.add_argument("--bo-bai-bao", action="store_true",
                help="bỏ node Article/Outlet, chỉ giữ mạng thực thể (người, phim, tổ chức)")
ap.add_argument("--ra", default="sna_output", help="tên thư mục kết quả")
args = ap.parse_args()
folder = Path(args.folder)
out = Path(args.ra); out.mkdir(exist_ok=True)
log = open(out / "ket_qua.txt", "w", encoding="utf-8")

def say(*a):
    s = " ".join(str(x) for x in a)
    print(s); log.write(s + "\n"); log.flush()

# ---------- 1. Đọc dữ liệu ----------
nodes = pd.read_csv(folder / "nodes.csv", dtype=str, encoding="utf-8-sig").fillna("")
edges = pd.read_csv(folder / "edges.csv", dtype=str, encoding="utf-8-sig").fillna("")
if args.bo_bai_bao:
    drop = set(nodes.loc[nodes["kind"].isin(["Article", "Outlet"]), "id"])
    nodes = nodes[~nodes["id"].isin(drop)]
    edges = edges[~edges["src"].isin(drop) & ~edges["dst"].isin(drop)]
    say(f"[Chế độ bỏ bài báo] đã bỏ {len(drop)} node Article/Outlet")
name = dict(zip(nodes["id"], nodes["name"]))
kind = dict(zip(nodes["id"], nodes["kind"])) if "kind" in nodes else {}

# Đồ thị vô hướng, bỏ cạnh lặp và cạnh tự nối (cho các chỉ số về khoảng cách)
U = nx.Graph()
U.add_nodes_from(nodes["id"])
U.add_edges_from(zip(edges["src"], edges["dst"]))
U.remove_edges_from(nx.selfloop_edges(U))
# Đồ thị có hướng (cho PageRank)
D = nx.DiGraph(list(zip(edges["src"], edges["dst"])))
D.remove_edges_from(nx.selfloop_edges(D))

say("=" * 60, "\n0. TỔNG QUAN\n", "=" * 60)
say("Số node:", U.number_of_nodes(), "| Số cạnh (đã bỏ lặp):", U.number_of_edges())
say("Bậc trung bình:", round(2 * U.number_of_edges() / U.number_of_nodes(), 2))
say("Mật độ:", f"{nx.density(U):.6f}")
iso = sum(1 for n in U if U.degree(n) == 0)
say("Node cô lập (không có cạnh):", iso)
comps = sorted(nx.connected_components(U), key=len, reverse=True)
say("Số thành phần liên thông:", len(comps), "| 3 thành phần lớn nhất:", [len(c) for c in comps[:3]])
lcc = U.subgraph(comps[0]).copy()
say(f"Thành phần liên thông lớn nhất: {len(lcc)} node ({len(lcc)/U.number_of_nodes():.1%} mạng)")
say("Phân bố loại node:", dict(Counter(kind.values()).most_common(8)))
say("Phân bố quan hệ:", dict(Counter(edges["relation"]).most_common(10)))

# ---------- 2. Thế giới nhỏ ----------
def path_stats(G, max_sources=3000, seed=42):
    """Trả về (L trung bình, đường kính ước lượng, phân bố độ dài). Mạng lớn thì lấy mẫu nguồn."""
    srcs = list(G)
    if len(srcs) > max_sources:
        random.Random(seed).shuffle(srcs); srcs = srcs[:max_sources]
    dist, total, cnt = Counter(), 0, 0
    for s in srcs:
        for t, d in nx.single_source_shortest_path_length(G, s).items():
            if d > 0:
                dist[d] += 1; total += d; cnt += 1
    return total / cnt, max(dist), dict(sorted(dist.items()))

say("\n" + "=" * 60, "\n1. THẾ GIỚI NHỎ (trên thành phần liên thông lớn nhất)\n", "=" * 60)
t0 = time.time()
L, diam, dist = path_stats(lcc)
C = nx.average_clustering(lcc)
say(f"Khoảng cách ngắn nhất trung bình  L = {L:.3f}")
say(f"Đường kính (lớn nhất tìm được)      = {diam}")
say(f"Hệ số gom cụm trung bình            C = {C:.4f}")
total = sum(dist.values())
say("Phân bố độ dài đường đi ngắn nhất (tỉ lệ các cặp node):")
for d, c in dist.items():
    say(f"   {d} bước: {c/total:6.1%}")
pd.DataFrame({"so_buoc": list(dist), "so_cap": list(dist.values())}).to_csv(
    out / "phan_bo_khoang_cach.csv", index=False)

# So sánh với đồ thị ngẫu nhiên cùng số node, số cạnh
R = nx.gnm_random_graph(len(lcc), lcc.number_of_edges(), seed=1)
R = R.subgraph(max(nx.connected_components(R), key=len)).copy()
Lr, _, _ = path_stats(R)
Cr = nx.average_clustering(R)
sigma = (C / Cr) / (L / Lr)
say(f"Đồ thị ngẫu nhiên cùng cỡ:  L_rand = {Lr:.3f},  C_rand = {Cr:.5f}")
say(f"Chỉ số thế giới nhỏ  sigma = (C/C_rand)/(L/L_rand) = {sigma:.1f}")
say("=> KẾT LUẬN:", "mạng CÓ tính chất thế giới nhỏ (sigma > 1: gom cụm cao hơn hẳn ngẫu nhiên, "
    "mà khoảng cách vẫn xấp xỉ ngẫu nhiên)." if sigma > 1 else "mạng chưa thể hiện rõ thế giới nhỏ.")
say(f"(mất {time.time()-t0:.0f} giây)")

# ---------- 3. PageRank ----------
say("\n" + "=" * 60, "\n2. PAGERANK (damping = 0.85)\n", "=" * 60)
pr = nx.pagerank(D, alpha=0.85)
deg = dict(U.degree())
top = sorted(pr.items(), key=lambda x: -x[1])[:20]
say(f"{'Hạng':<5}{'Tên':<40}{'Loại':<12}{'PageRank':<12}{'Bậc'}")
for i, (n, v) in enumerate(top, 1):
    say(f"{i:<5}{name.get(n, n)[:38]:<40}{kind.get(n, ''):<12}{v:<12.5f}{deg.get(n, 0)}")
pd.DataFrame({"id": list(pr), "ten": [name.get(n, n) for n in pr],
              "loai": [kind.get(n, "") for n in pr], "pagerank": list(pr.values()),
              "bac": [deg.get(n, 0) for n in pr]}).sort_values("pagerank", ascending=False)\
  .to_csv(out / "pagerank.csv", index=False, encoding="utf-8-sig")

# ---------- 4. Cộng đồng ----------
say("\n" + "=" * 60, "\n3a. PHÁT HIỆN CỘNG ĐỒNG (Louvain)\n", "=" * 60)
G2 = U.subgraph([n for n in U if U.degree(n) > 0])
comm = sorted(nx.community.louvain_communities(G2, seed=42), key=len, reverse=True)
mod = nx.community.modularity(G2, comm)
say(f"Số cộng đồng: {len(comm)} | Modularity Q = {mod:.4f} (Q > 0.3 là cấu trúc cộng đồng rõ)")
rows = []
for i, c in enumerate(comm[:10], 1):
    members = sorted(c, key=lambda n: -pr.get(n, 0))
    say(f"\nCộng đồng {i}: {len(c)} node | loại: {dict(Counter(kind.get(n,'?') for n in c).most_common(3))}")
    say("   Node tiêu biểu:", "; ".join(name.get(n, n) for n in members[:8]))
for i, c in enumerate(comm, 1):
    for n in c:
        rows.append((n, name.get(n, n), kind.get(n, ""), i))
pd.DataFrame(rows, columns=["id", "ten", "loai", "cong_dong"]).to_csv(
    out / "cong_dong.csv", index=False, encoding="utf-8-sig")

# ---------- 5. Hạt nhân (k-core) ----------
say("\n" + "=" * 60, "\n3b. HẠT NHÂN MẠNG (k-core)\n", "=" * 60)
core = nx.core_number(lcc)
kmax = max(core.values())
say("Số node theo mức k-core:", dict(sorted(Counter(core.values()).items())[-6:]), "(6 mức cao nhất)")
nucleus = [n for n, k in core.items() if k == kmax]
say(f"Hạt nhân = {kmax}-core: {len(nucleus)} node, trong đó mỗi node nối với ít nhất {kmax} node khác trong hạt nhân")
say("Node trong hạt nhân (theo PageRank):")
for n in sorted(nucleus, key=lambda n: -pr.get(n, 0))[:25]:
    say(f"   {name.get(n, n)}  [{kind.get(n, '')}]  bậc={deg[n]}")
inter = Counter()
cid = {n: i for i, c in enumerate(comm, 1) for n in c}
for n in nucleus:
    inter[cid.get(n)] += 1
say("Hạt nhân thuộc các cộng đồng:", dict(inter.most_common(5)))
pd.DataFrame({"id": list(core), "ten": [name.get(n, n) for n in core],
              "k_core": list(core.values())}).to_csv(out / "k_core.csv", index=False,
                                                     encoding="utf-8-sig")

summary = {"nodes": U.number_of_nodes(), "edges": U.number_of_edges(), "L": L, "diameter": diam,
           "C": C, "L_rand": Lr, "C_rand": Cr, "sigma": sigma, "communities": len(comm),
           "modularity": mod, "kmax": kmax, "nucleus_size": len(nucleus)}
(out / "tom_tat.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
say("\nĐã lưu kết quả vào thư mục", out.resolve())
