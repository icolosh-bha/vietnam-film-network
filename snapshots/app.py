import unicodedata
from itertools import permutations
from pathlib import Path

import networkx as nx
import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network

try:
    from graphrag import GraphRAG
except ImportError:
    GraphRAG = None

# SỬA theo dữ liệu của bạn: quan hệ -> từ khoá hay gặp trong câu hỏi
KEYWORDS = {
    "WORKS_AT": ["làm việc", "công ty", "cơ quan"],
    "LOCATED_IN": ["ở đâu", "đặt tại", "trụ sở"],
    "FRIEND_OF": ["bạn của", "bạn bè"],
}
COLORS = px.colors.qualitative.Set2

st.set_page_config(page_title="Phân tích mạng xã hội", page_icon="🕸️", layout="wide")


def norm(s):
    s = unicodedata.normalize("NFC", str(s)).lower()
    for p in "?,.!:;":
        s = s.replace(p, " ")
    return " ".join(s.split())


def pick(df, *options, required=True):
    cols = {c.lower().strip(): c for c in df.columns}
    for o in options:
        if o in cols:
            return df[cols[o]].str.strip()
    if required:
        st.error(f"Thiếu cột {options[0]}. File đang có: {list(df.columns)}")
        st.stop()
    return pd.Series("", index=df.index)


def read_data():
    files = []
    for names in (("nodes.csv", "node.csv"), ("edges.csv", "edge.csv")):
        files.append(next((n for n in names if Path(n).exists()), None))
    st.sidebar.header("Dữ liệu")
    up_n = st.sidebar.file_uploader("File node (CSV)", type="csv")
    up_e = st.sidebar.file_uploader("File edge (CSV)", type="csv")
    src_n, src_e = up_n or files[0], up_e or files[1]
    if src_n and src_e:
        return (pd.read_csv(src_n, dtype=str, encoding="utf-8-sig").fillna(""),
                pd.read_csv(src_e, dtype=str, encoding="utf-8-sig").fillna(""))
    st.sidebar.warning("Đang dùng DỮ LIỆU MẪU")
    n = pd.DataFrame([("1", "An", "Người"), ("2", "Bình", "Người"), ("3", "Chi", "Người"),
                      ("4", "Công ty X", "Tổ chức"), ("5", "Hà Nội", "Địa điểm")],
                     columns=["id", "name", "type"])
    e = pd.DataFrame([("1", "WORKS_AT", "4"), ("4", "LOCATED_IN", "5"),
                      ("1", "FRIEND_OF", "2"), ("2", "FRIEND_OF", "3")],
                     columns=["source", "relation", "target"])
    return n, e


def build(nodes, edges):
    ids = pick(nodes, "id", "node_id", ":id")
    names = pick(nodes, "name", "title", "label_name")
    types = pick(nodes, "kind", "type", "label", ":label", required=False)
    G = nx.MultiDiGraph()
    for i, n, t in zip(ids, names, types):
        G.add_node(i, name=n or i, type=t or "Không rõ")
    skipped = 0
    for s, r, t in zip(pick(edges, "src", "source_id", "source", ":start_id", "from"),
                       pick(edges, "relation", "type", ":type", "relationship"),
                       pick(edges, "dst", "target_id", "target", ":end_id", "to")):
        if s in G and t in G:
            G.add_edge(s, t, rel=r)
        else:
            skipped += 1
    return G, skipped


@st.cache_data
def analyse(node_ids, pairs):
    U = nx.Graph()
    U.add_nodes_from(node_ids)
    U.add_edges_from((a, b) for a, b in pairs if a != b)
    D = nx.DiGraph(list(pairs))
    D.add_nodes_from(node_ids)
    k = min(300, len(U))  # mạng lớn: xấp xỉ betweenness
    table = pd.DataFrame({
        "Degree": nx.degree_centrality(U),
        "Betweenness": nx.betweenness_centrality(U, k=k, seed=42),
        "Closeness": nx.closeness_centrality(U),
        "PageRank": nx.pagerank(D),
    })
    comms = nx.community.louvain_communities(U, seed=42) if U.number_of_edges() else [{n} for n in U]
    comms = sorted(comms, key=len, reverse=True)
    table["Cộng đồng"] = pd.Series({n: i + 1 for i, c in enumerate(comms) for n in c})
    stats = {
        "Mật độ": nx.density(U),
        "Bậc trung bình": 2 * U.number_of_edges() / max(len(U), 1),
        "Thành phần liên thông": nx.number_connected_components(U),
        "Hệ số gom cụm": nx.average_clustering(U) if len(U) else 0,
        "Số cộng đồng": len(comms),
        "Modularity": nx.community.modularity(U, comms) if U.number_of_edges() else 0,
    }
    return table, stats


def draw(G, node_ids, triples=None, table=None, height=560):
    net = Network(height=f"{height}px", width="100%", directed=True, cdn_resources="in_line")
    for n in node_ids:
        group = int(table.loc[n, "Cộng đồng"]) if table is not None else 1
        size = 12 + 150 * float(table.loc[n, "PageRank"]) if table is not None else 20
        net.add_node(n, label=G.nodes[n]["name"], title=G.nodes[n]["type"],
                     color=COLORS[(group - 1) % len(COLORS)], size=min(size, 50))
    if triples is None:
        sub = G.subgraph(node_ids)
        triples = [(s, d["rel"], t) for s, t, d in sub.edges(data=True)]
    for s, r, t in triples:
        net.add_edge(s, t, title=r, label=r if len(triples) <= 60 else " ")
    components.html(net.generate_html(), height=height + 20)


def neighbors(G, n):
    for _, v, d in G.out_edges(n, data=True):
        yield v, (n, d["rel"], v)
    for u, _, d in G.in_edges(n, data=True):
        yield u, (u, d["rel"], n)


def answer(G, question):
    q = f" {norm(question)} "
    ents = []
    for n, d in sorted(G.nodes(data=True), key=lambda x: -len(x[1]["name"])):
        name = norm(d["name"])
        if name and f" {name} " in q:
            ents.append(n)
            q = q.replace(f" {name} ", " | ")
    if not ents:
        return "Không tìm thấy thực thể nào trong câu hỏi.", []
    if len(ents) >= 2:
        U = G.to_undirected(as_view=True)
        if not nx.has_path(U, ents[0], ents[1]):
            return "Hai thực thể không có đường nối.", []
        p = nx.shortest_path(U, ents[0], ents[1])
        triples = [next(e for v, e in neighbors(G, a) if v == b) for a, b in zip(p, p[1:])]
        return f"Hai thực thể liên hệ qua {len(triples)} bước.", triples
    rels = [r for r, kws in KEYWORDS.items() if any(k in q for k in kws)]
    results = []
    for order in permutations(rels[:3]):
        paths = [(ents[0], [], {ents[0]})]
        for rel in order:
            paths = [(v, p + [e], seen | {v}) for node, p, seen in paths
                     for v, e in neighbors(G, node) if e[1] == rel and v not in seen]
        results += paths
    results = [(end, p) for end, p, _ in results if p]
    if not results:
        return "Chưa tìm được đường suy luận. Hãy kiểm tra từ khoá quan hệ.", []
    names = sorted({G.nodes[end]["name"] for end, _ in results})
    return "Đáp án: " + ", ".join(names), list(dict.fromkeys(e for _, p in results for e in p))


nodes_df, edges_df = read_data()
G, skipped = build(nodes_df, edges_df)
if not len(G):
    st.error("Không có node nào.")
    st.stop()
table, stats = analyse(tuple(G.nodes), tuple((s, t) for s, t in G.edges()))
table["Tên"] = [G.nodes[n]["name"] for n in table.index]
table["Loại"] = [G.nodes[n]["type"] for n in table.index]

st.title("🕸️ Phân tích mạng xã hội trên đồ thị tri thức")
if skipped:
    st.warning(f"Bỏ qua {skipped} cạnh trỏ tới node không tồn tại.")
cols = st.columns(4)
cols[0].metric("Số node", f"{len(G):,}")
cols[1].metric("Số cạnh", f"{G.number_of_edges():,}")
cols[2].metric("Bậc trung bình", f"{stats['Bậc trung bình']:.2f}")
cols[3].metric("Số cộng đồng", stats["Số cộng đồng"])
cols = st.columns(4)
for col, key in zip(cols, ["Mật độ", "Hệ số gom cụm", "Modularity", "Thành phần liên thông"]):
    col.metric(key, f"{stats[key]:.4f}" if isinstance(stats[key], float) else stats[key])

tab1, tab2, tab3, tab4 = st.tabs(["📊 Tổng quan", "⭐ Node quan trọng", "🌐 Đồ thị", "💬 Chatbot"])

with tab1:
    a, b = st.columns(2)
    rel = pd.Series([d["rel"] for *_, d in G.edges(data=True)], name="Quan hệ", dtype=str)
    a.plotly_chart(px.bar(rel.value_counts().reset_index(), x="Quan hệ", y="count",
                          title="Phân bố quan hệ"), use_container_width=True)
    b.plotly_chart(px.pie(table, names="Loại", hole=0.5, title="Loại node"), use_container_width=True)
    deg = pd.DataFrame({"Bậc": [d for _, d in G.degree()]})
    st.plotly_chart(px.histogram(deg, x="Bậc", title="Phân bố bậc"), use_container_width=True)

with tab2:
    metric = st.selectbox("Xếp hạng theo", ["PageRank", "Degree", "Betweenness", "Closeness"])
    top = table.nlargest(15, metric)
    st.plotly_chart(px.bar(top.iloc[::-1], x=metric, y="Tên", orientation="h",
                           title=f"Top node theo {metric}"), use_container_width=True)
    st.dataframe(top[["Tên", "Loại", "PageRank", "Degree", "Betweenness", "Closeness",
                      "Cộng đồng"]], hide_index=True, use_container_width=True)
    st.info("Degree: nhiều kết nối. Betweenness: cầu nối giữa các nhóm. "
            "Closeness: gần các node khác. PageRank: được node quan trọng trỏ tới.")
    st.download_button("Tải bảng số liệu", table.to_csv(index=False).encode("utf-8-sig"), "sna.csv")

with tab3:
    limit = st.slider("Số node hiển thị (PageRank cao nhất)", 1, max(2, min(len(G), 300)),
                      min(len(G), 100))
    st.caption("Màu: cộng đồng. Kích thước: PageRank.")
    draw(G, list(table.nlargest(limit, "PageRank").index), table=table)

with tab4:
    st.caption("GraphRAG: tìm thực thể trong câu hỏi → lấy đồ thị con và bằng chứng báo chí → "
               "mô hình ngôn ngữ nhỏ trả lời có trích dẫn.")
    ready = GraphRAG is not None and {"kind", "src", "dst", "evidence"} <= (
        set(nodes_df.columns) | set(edges_df.columns))
    if not ready:
        st.warning("Cần file graphrag.py cùng thư mục và dữ liệu có cột kind, src, dst, evidence.")
    else:
        @st.cache_resource
        def get_rag(_n, _e):
            return GraphRAG(_n, _e)
        rag = get_rag(nodes_df, edges_df)
        left, right = st.columns([3, 1])
        with right:
            mode = st.radio("Chế độ", ["graph", "text", "none"], format_func={
                "graph": "GraphRAG", "text": "RAG văn bản (đối chứng)",
                "none": "Chỉ mô hình (đối chứng)"}.get)
            model = st.text_input("Mô hình Ollama (≤ 9B)", "qwen2.5:7b")
            use_llm = st.checkbox("Dùng mô hình ngôn ngữ", True,
                                  help="Tắt để chỉ xem dữ kiện truy hồi được")
        with left:
            with st.form("ask"):
                q = st.text_input("Câu hỏi", placeholder="Ví dụ: Phim Dòng máu anh hùng có những diễn viên nào?")
                sent = st.form_submit_button("Hỏi")
        if sent and q:
            try:
                with st.spinner("Đang truy hồi và suy luận..."):
                    res = rag.answer(q, mode=mode, model=model, use_llm=use_llm)
            except Exception as e:
                st.error(f"{e}. Kiểm tra Ollama đang chạy và đã tải mô hình (ollama pull {model}).")
                st.stop()
            if res["answer"]:
                st.success(res["answer"])
            c = st.columns(3)
            c[0].metric("Thực thể nhận ra", len(res["seeds"]))
            c[1].metric("Dữ kiện từ đồ thị", len(res["facts"]))
            c[2].metric("Thời gian (giây)", res["seconds"])
            if res["seeds"]:
                st.write("**Thực thể:** " + "; ".join(f"{rag.name[s]} ({rag.kind[s]})" for s in res["seeds"]))
            elif mode == "graph":
                st.info("Không nhận ra thực thể nào. Hãy viết đúng tên phim hoặc người.")
            if res["evidences"]:
                st.write("**Bằng chứng báo chí:**")
                for i, e in enumerate(res["evidences"], 1):
                    st.markdown(f"[{i}] {e['text'][:300]} — [nguồn]({e['url']})")
            if res["triples"]:
                with st.expander(f"Dữ kiện đồ thị ({len(res['triples'])} cạnh)"):
                    for s, r, t in res["triples"]:
                        st.write(f"{rag.name[s]} → **{r}** → {rag.name[t]}")
                used = [n for n in dict.fromkeys(x for s, _, t in res["triples"] for x in (s, t)) if n in G]
                triples = [(s, r, t) for s, r, t in res["triples"] if s in G and t in G]
                draw(G, used[:80], triples, table, height=420)