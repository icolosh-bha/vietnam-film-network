# Mạng báo chí phim Việt Nam trên WSL2

Giải nén gói vào thư mục Linux, ví dụ ~/mang-phim. Mặc định script nạp đồ thị báo chí trong press_graph vào Neo4j. data/nodes.csv và data/edges.csv là danh mục Wiki để nhận diện tên cùng tác phẩm. neo4j_import.py --layer wiki cho phép nạp thêm lớp tham chiếu nếu cần.

## Chạy trên Ubuntu WSL2

Bật WSL integration cho distro Ubuntu trong Docker Desktop, hoặc dùng Docker Engine có Compose v2 trong distro. Cài python3-venv nếu Ubuntu chưa có. Mở terminal trong thư mục chứa compose.yaml rồi chạy:

```bash
bash wsl-import.sh
```

Nhập mật khẩu ít nhất 8 ký tự khi được hỏi. Lần chạy sau dùng lại mật khẩu của volume đã tạo. Dịch vụ lắng nghe loopback. Mở http://localhost:7474 từ Windows, đăng nhập bằng tài khoản neo4j và mật khẩu vừa nhập. Có thể dùng Docker Compose với biến NEO4J_PASSWORD đã export thay cho nhập tương tác. Volume graph_data giữ cơ sở dữ liệu giữa các lần khởi động.

## Kiểm tra trong Neo4j Browser

```cypher
MATCH (n:PressEntity) RETURN n.kind, count(*) ORDER BY count(*) DESC
```

```cypher
MATCH ()-[r {layer:'press'}]->() RETURN type(r), count(*) ORDER BY count(*) DESC
```

```cypher
MATCH (d)-[r:DIRECTED_ACTOR {layer:'press'}]->(a)
RETURN d.name, a.name, r.film, r.evidence LIMIT 20
```

Cạnh PUBLISHED lưu tờ báo và bài. MENTIONS_* lưu đối tượng xuất hiện trong văn bản. IDENTIFIES_* lưu cách tác giả giới thiệu một người trong bài. Cạnh nghề nghiệp như DIRECTED giữ phim làm đích. DIRECTED_ACTOR là cạnh chiếu từ hai credit cùng phim và có bằng chứng cho hai vế. Một credit có nhiều bài hỗ trợ dùng một dẫn chứng trong bản xuất. Mỗi URL dẫn về nguồn xuất bản.

## Thu thập lại

Cài Python 3.10 trở lên, lxml và thư viện neo4j. Giữ hai CSV tham chiếu Wiki trong data/. Để quét lại từ đầu chạy python crawl.py, python build.py, python news_collect.py, sau đó python press_graph/extract.py. news_collect.py tìm URL báo từ trang Wiki đã cache, rồi tải song song và ghi các đoạn bài vào data/news.jsonl. Nếu đã có file news.jsonl có thể chạy lại bước trích xuất ngoại tuyến. Các URL lỗi được ghi vào data/errors.log. Tệp toàn văn báo dùng tại máy thu thập; gói bàn giao chỉ mang câu bằng chứng và URL.

Khi nạp snapshot khác, chọn CSDL hoặc volume mới để các cạnh đã biến mất khỏi nguồn cũ không còn trong phép đếm. Các lần nạp lại cùng snapshot dùng MERGE. Chạy press_graph/verify.py với NEO4J_URI, NEO4J_USER và NEO4J_PASSWORD để so khớp từng loại cạnh với CSV. WSL2 chưa được chạy trực tiếp trên máy Windows trong phiên này.

## Khôi phục bản dump

Với Neo4j Community 5.26 đã cài, chọn thư mục dữ liệu mới, dừng DBMS và chạy `neo4j-admin database load neo4j --from-path=/duong/dan/toi/press_graph`. Sau khi khởi động, tài khoản do DBMS đích quản lý. Bản dump chỉ chứa database neo4j của lớp báo. Cách nạp CSV bằng wsl-import.sh là lựa chọn mặc định và không yêu cầu chạy neo4j-admin.

## Đo độ chính xác

audit_news.csv chứa các cạnh đã lấy mẫu, câu báo và nhãn kiểm định. Các cạnh nghề nghiệp được kiểm tra theo phim, còn các cạnh nhắc tên chỉ yêu cầu bằng chứng về việc đề cập. Mở URL ở cột url để xem toàn văn. Không dùng tỷ lệ kiểm tra từ bản Wiki để đánh giá báo chí.

CO_CAST liên kết hai thành viên dàn diễn viên của cùng tác phẩm khi mỗi người có credit ACTED_IN dựa trên báo. SCREEN_PARTNER đòi hỏi cụm “đóng cặp với/cùng” nêu rõ hai người. CAST_FOR_ROLE yêu cầu người tuyển, người được chọn và cụm chỉ hành động tuyển vai trong cùng câu. CRITICIZED_WORK có quy tắc riêng cho người chỉ trích đích danh phim. Một quy tắc chỉ có loại cạnh trong Neo4j khi thực sự tìm được bằng chứng.

Truy vấn đường đi ngắn trên mạng nghề nghiệp (thay hai tên trước khi chạy):

```cypher
MATCH (a:PressEntity {name:'Victor Vũ'}),(b:PressEntity {name:'Trấn Thành'})
MATCH p=shortestPath((a)-[:DIRECTED_ACTOR|DIRECTOR_PRODUCER|CO_CAST*..6]-(b))
RETURN p LIMIT 1
```

Để lấy thêm bài mới từ chuyên mục phim của báo, chạy python newsroom.py trước press_graph/extract.py. Với đầu vào này, bộ trích xuất tìm phim có ít nhất ba từ trong tiêu đề hoặc phần đầu bài. Mô hình hiện ưu tiên precision và có thể bỏ sót nghệ sĩ chưa xuất hiện trong từ điển.

## Mạng kết hợp dùng cho bài tập cuối kỳ

Chạy `bash wsl-import.sh --with-wiki` để nạp cả hai lớp. Gói có sẵn combined/neo4j.dump cho cấu hình này. Mạng kết hợp chứa 7.551 nút và 38.059 cạnh có thuộc tính nguồn; nếu một credit có cả hai nguồn thì có hai cạnh bằng chứng. Lớp báo đóng góp 21.596 cạnh (56,7%). Khi loại nút bài báo, tờ báo và khử trùng credit theo hai đầu, loại, phim, còn 4.759 nút và 17.834 quan hệ nghề nghiệp hoặc quan hệ với tác phẩm.

```cypher
MATCH (a:FilmEntity)-[r]->(b:FilmEntity)
WHERE a.kind IN ['Person','Film','Organization'] AND b.kind IN ['Person','Film','Organization']
RETURN count(DISTINCT [a.id,type(r),b.id,r.film]) AS professional_edges
```

Trong lớp thuần báo, cùng điều kiện cho 3.741 cạnh nghề nghiệp trên 1.257 nút tham gia. Các thống kê còn lại của lớp báo tính cả bài báo và tòa soạn. Cách đếm này giúp lựa chọn đúng mạng cho thuật toán phân tích cuối kỳ.
