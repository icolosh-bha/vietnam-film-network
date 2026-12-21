# Vietnam Film Network

**Mạng lưới quan hệ điện ảnh Việt Nam được xây dựng từ dữ liệu báo chí bằng Python, xử lý ngôn ngữ tự nhiên và Neo4j.**

Dự án phục vụ học phần **Phân tích phương tiện mạng xã hội (Social Media Analytics / Social Network Analysis)**. Hệ thống thu thập bài báo từ RSS và các trang lưu trữ của cơ quan báo chí, trích xuất quan hệ giữa nhân vật, tác phẩm và tổ chức, kiểm tra bằng chứng tự động, khử trùng lặp và nhập dữ liệu vào một đồ thị Neo4j.

## Kết quả thu thập và xây dựng mạng

**Mạng nghề nghiệp kết hợp báo chí và Wikipedia có 4.759 nút, 17.834 cạnh phân biệt và 21 loại quan hệ.** Mạng gồm 3.359 người, 837 phim và 563 tổ chức. Cả ba chỉ số quy mô đều vượt mốc 110% yêu cầu tối thiểu. Độ chính xác của mạng kết hợp vẫn cần được đánh giá độc lập.

| Chỉ số | Tối thiểu | Mục tiêu 110% | Mạng nghề nghiệp kết hợp |
| --- | ---: | ---: | ---: |
| Nút | 2.000 | 2.200 | **4.759** |
| Cạnh | 5.000 | 5.500 | **17.834** |
| Loại quan hệ | 10 | 11 | **21** |

### Từ nguồn thu thập đến đồ thị

| Giai đoạn | Số lượng | Cách tính |
| --- | ---: | --- |
| Bài báo đầu vào | 3.359 | 3.293 URL trong `news.jsonl` và 66 URL trong `newsroom.jsonl`, tất cả đều khác nhau |
| Bài báo có mặt trên đồ thị | 2.782 | 82,8% số URL đầu vào có nút bài báo sau khi lọc trùng nội dung và đối sánh phim |
| Bài báo làm nguồn cho quan hệ nghề nghiệp | 888 | Đếm URL phân biệt trên 3.741 cạnh nghề nghiệp của lớp báo chí |
| Nguồn Wikipedia | 837 | Đếm URL phân biệt trên 16.463 cạnh của lớp Wikipedia |

[Thư mục dữ liệu đầu vào](snapshots/neo4j-wsl2-1/data/) · [Mã trích xuất](snapshots/neo4j-wsl2-1/press_graph/extract.py) · [Bảng cạnh báo chí](snapshots/edges.csv)

### Phân bố 2.782 bài theo 10 nguồn báo

| Nguồn | Số bài | Nguồn | Số bài |
| --- | ---: | --- | ---: |
| VTV | 567 | VietNamNet | 222 |
| Tuổi Trẻ | 561 | Thể thao & Văn hóa | 163 |
| VnExpress | 536 | VOV | 142 |
| Thanh Niên | 319 | Pháp Luật TP.HCM | 22 |
| Người Lao Động | 238 | Dân trí | 12 |

Mỗi cạnh `PUBLISHED` nối một tòa soạn với một bài báo. Ba nguồn VTV, Tuổi Trẻ và VnExpress đóng góp 1.664 bài, chiếm 59,8% số bài trên đồ thị.

### Quy mô theo phạm vi phân tích

| Phạm vi | Nút | Cạnh | Loại quan hệ |
| --- | ---: | ---: | ---: |
| Báo chí, gồm bài báo và tòa soạn (dữ liệu mặc định của Streamlit) | 4.847 | 21.596 | 24 |
| Báo chí, chỉ giữ các nút tham gia quan hệ nghề nghiệp | 1.257 | 3.741 | 14 |
| Wikipedia | 4.759 | 16.463 | 16 |
| Báo chí và Wikipedia, gồm cả nguồn và cạnh lặp giữa hai lớp | 7.551 | 38.059 | 31 |
| **Mạng nghề nghiệp kết hợp sau khử trùng** | **4.759** | **17.834** | **21** |

Trong bản CSV báo chí, 4.847 nút gồm 1.328 người, 628 phim, 99 tổ chức, 2.782 bài báo và 10 tòa soạn. Khi phân tích cộng tác, nhóm chỉ giữ các cạnh giữa người, phim và tổ chức. Hai lớp có tổng cộng 20.204 cạnh nghề nghiệp. Sau khi gộp 2.370 cạnh trùng theo bộ khóa `(src, relation, dst, film)`, còn 17.834 cạnh. Hai người hợp tác trong hai phim khác nhau vẫn được tính riêng cho từng phim.

[Danh sách nút báo chí](snapshots/nodes.csv) · [Thống kê báo chí](snapshots/neo4j-wsl2-1/press_graph/verified.json) · [Thống kê kết hợp](snapshots/neo4j-wsl2-1/press_graph/combined.json)

### 14 loại quan hệ nghề nghiệp từ báo chí

| Quan hệ | Cạnh | Quan hệ | Cạnh |
| --- | ---: | --- | ---: |
| Cùng tham gia phim (`CO_CAST`) | 1.187 | Đạo diễn và quay phim (`DIRECTOR_CINEMATOGRAPHER`) | 30 |
| Đạo diễn và diễn viên (`DIRECTED_ACTOR`) | 854 | Quay phim (`SHOT`) | 29 |
| Tham gia diễn xuất (`ACTED_IN`) | 849 | Phát hành (`DISTRIBUTED`) | 3 |
| Đạo diễn phim (`DIRECTED`) | 486 | Đóng cặp (`SCREEN_PARTNER`) | 1 |
| Đạo diễn và biên kịch (`DIRECTOR_WRITER`) | 111 | Dựng phim (`EDITED`) | 1 |
| Viết kịch bản (`WROTE`) | 108 | Sáng tác nhạc (`COMPOSED`) | 1 |
| Sản xuất (`PRODUCED`) | 45 | Đạo diễn và nhà sản xuất (`DIRECTOR_PRODUCER`) | 36 |

### Độ chính xác trên mẫu báo chí

| Nhóm cạnh | Khớp bằng chứng | Tỷ lệ |
| --- | ---: | ---: |
| Xuất bản, nhắc đến thực thể và xác định vai trò | 77/79 | 97,5% |
| Quan hệ nghề nghiệp | 18/21 | 85,7% |
| **Toàn mẫu** | **95/100** | **95,0%** |

Trợ lý đã đối chiếu 100 cạnh báo chí được lấy ngẫu nhiên với hạt giống `217`. Khoảng tin cậy Wilson 95% của tỷ lệ khớp toàn mẫu là 88,8–97,8%. Riêng nhóm nghề nghiệp có 3/21 cạnh chưa đạt. Mẫu này chưa có người gán nhãn độc lập và chỉ bao phủ lớp báo chí, nên chưa đủ căn cứ xác nhận độ chính xác trên 90% cho mạng nghề nghiệp kết hợp.

[Bảng kiểm định từng cạnh](snapshots/audit_news.csv) · [Phương pháp kiểm định](snapshots/neo4j-wsl2-1/press_graph/quality.json)

## Chạy bản dữ liệu có sẵn trên WSL2

Bản dữ liệu trong `snapshots/neo4j-wsl2-1/` giúp khảo sát quan hệ giữa đạo diễn, diễn viên, đoàn phim và tác phẩm ngay trong Neo4j. Bản này khai thác 2.782 bài của 10 đầu báo, dùng danh mục phim và tên từ Wikipedia để nhận diện thực thể. Pipeline News V3 và RSS V4 ở thư mục gốc có quy trình thu thập và số liệu riêng.

Trong Ubuntu WSL2, cần Git, Python 3 có mô-đun `venv` và Docker có Compose v2. Nếu sử dụng Docker Desktop trên Windows, bật WSL integration cho Ubuntu. Lệnh `cp -n` đặt hai bảng CSV báo chí vào thư mục `press_graph/` mà trình nhập sử dụng và giữ lại các tệp đã có.

```bash
git clone https://github.com/icolosh-bha/vietnam-film-network.git
cd vietnam-film-network/snapshots/neo4j-wsl2-1
cp -n ../nodes.csv ../edges.csv press_graph/
bash wsl-import.sh --with-wiki
```

Nhập mật khẩu Neo4j khi script yêu cầu, sau đó mở <http://localhost:7474> và đăng nhập bằng tài khoản `neo4j`. Để chỉ nạp lớp báo chí vào một cơ sở dữ liệu mới, dùng `bash wsl-import.sh`.

Sau khi nạp cả hai lớp vào cơ sở dữ liệu mới, bước kiểm tra cuối in ra `4847 21596 24` vì `verify.py` chỉ kiểm tra lớp báo chí. Để kiểm tra quy mô toàn mạng, chạy hai truy vấn sau trong Neo4j Browser, mỗi lần một truy vấn.

```cypher
MATCH (n:FilmEntity)
RETURN count(n) AS so_nut
```

```cypher
MATCH (:FilmEntity)-[r]->(:FilmEntity)
WHERE r.layer IN ['press', 'wiki']
RETURN count(r) AS so_canh, count(DISTINCT type(r)) AS so_loai_quan_he
```

Để tìm phim và câu báo làm căn cứ cho một lần hợp tác, chạy trong Neo4j Browser:

```cypher
MATCH (d)-[r:DIRECTED_ACTOR {layer: 'press'}]->(a)
RETURN d.name AS dao_dien, a.name AS dien_vien,
       r.film AS phim, r.url AS nguon, r.evidence AS bang_chung
LIMIT 20
```

[Hướng dẫn nạp CSV và khôi phục dump](snapshots/neo4j-wsl2-1/WSL2.md) · [Báo cáo 11 trang](snapshots/neo4j-wsl2-1/press_graph/Bao-cao-bao-chi.pdf) · [Bảng kiểm định từng cạnh](snapshots/audit_news.csv)

## Một cạnh trong mạng có ý nghĩa gì?

Trong dữ liệu mẫu, cạnh `Anthony Võ → DIRECTED_ACTOR → Anh Tài` gắn với phim *Huyền sử vua Đinh*. Mỗi dòng trong bảng cạnh có các trường `src`, `relation`, `dst`, cùng các trường ngữ cảnh như `film`, `url` và `evidence` để lần về câu báo gốc. Khi phân tích cộng tác, có thể chọn các quan hệ như `DIRECTED_ACTOR` (đạo diễn làm việc với diễn viên), `CO_CAST` (cùng tham gia dàn diễn viên) hoặc `PRODUCED` (sản xuất phim). Các cạnh như `MENTIONS_PERSON` cho biết một bài báo nhắc đến ai.

## Chạy thử với Streamlit

Từ terminal Linux, macOS hoặc WSL, chạy các lệnh sau để mở ứng dụng với hai tệp CSV đi kèm. Chế độ này chạy ngay cả khi máy chưa cài Neo4j.

```bash
git clone https://github.com/icolosh-bha/vietnam-film-network.git
cd vietnam-film-network
python3 -m venv .venv
source .venv/bin/activate
python -m pip install streamlit pandas networkx plotly pyvis
cd snapshots
python -m streamlit run app.py
```

Mở địa chỉ Streamlit hiển thị trong terminal. Tab **Tổng quan** cho biết thành phần mạng, **Node quan trọng** dùng để xem thứ hạng các nút và **Đồ thị** dùng để khám phá các kết nối.

| Bạn muốn làm gì? | Bắt đầu từ đâu? |
| --- | --- |
| Thu thập bài báo mới qua RSS và trích xuất quan hệ | [Pipeline báo chí](news_pipeline/) và hướng dẫn bên dưới |
| Phân tích cấu trúc mạng trên dữ liệu CSV | [Mã phân tích](snapshots/sna.py) · [Kết quả đã xuất](snapshots/sna_output/) |
| Khảo sát đồ thị trong Neo4j | [Hướng dẫn WSL2, phần khôi phục dump](snapshots/neo4j-wsl2-1/WSL2.md) · [Bản dump](snapshots/neo4j-wsl2-1/press_graph/neo4j.dump) |
| Xem cách nhóm xây dựng và đánh giá lớp báo chí | [Báo cáo PDF](snapshots/neo4j-wsl2-1/press_graph/Bao-cao-bao-chi.pdf) |

## Pipeline thu thập News V3 và RSS V4

> Các mục dưới đây mô tả quy trình thử nghiệm thu thập báo chí ở thư mục gốc. Số liệu của từng lần chạy được theo dõi riêng với bộ dữ liệu trong `snapshots/`.

## 1. Mục tiêu và phạm vi

Đối tượng nghiên cứu gồm người tham gia sản xuất phim, tác phẩm điện ảnh/truyền hình và tổ chức liên quan đến ngành phim Việt Nam. Quan hệ chỉ được tạo khi bộ trích xuất tìm thấy phát biểu cụ thể trong nội dung bài báo đã tải, kèm nguồn và câu bằng chứng.

| Chỉ tiêu | Mục tiêu dự án |
| --- | ---: |
| Nút trong đồ thị | ≥ 2.200 |
| Cạnh quan hệ | ≥ 5.500 |
| Loại quan hệ có dữ liệu thực tế | ≥ 11 |
| Edge Precision | > 90% khi được đánh giá bằng tập tham chiếu độc lập |

Quy trình News V3 và RSS V4 chỉ sử dụng nguồn báo chí.

### Lần chạy thử trước khi mở rộng RSS V4

| Chỉ số | Giá trị |
| --- | ---: |
| URL bài báo đã phát hiện | 482 |
| Bài báo tải nội dung thành công | 451 |
| Quan hệ ứng viên được trích xuất | 7 |
| Nút có trong Neo4j | 11 |
| Cạnh có trong Neo4j | 6 |
| Loại quan hệ có trong Neo4j | 1 (`DIRECTED`) |

Bảng trên ghi lại lần thử tại máy phát triển. Các báo cáo của bước sàng lọc tự động và nạp thử Neo4j nằm trong [reports/news_v2](reports/news_v2/).

## 2. Kiến trúc xử lý

```text
RSS / Publisher Archive / Sitemap
             |
             v
  Khám phá URL và lọc chủ đề
             |
             v
  Tải nội dung bài báo gốc
             |
             v
  Nhận diện thực thể và quan hệ
             |
             v
  Kiểm tra kỹ thuật từng assertion
  (URL, publisher, hash, evidence, offset,
   kiểu thực thể và tái chạy quy tắc)
             |
             v
  Gộp quan hệ trùng và xuất CSV
             |
             v
      Neo4j :NewsV2
```

Hệ thống thực hiện các giai đoạn trên tự động, không yêu cầu nhập nhãn kiểm duyệt bằng tay để chạy pipeline. **Kiểm tra kỹ thuật 100% assertion không đồng nghĩa với độ chính xác thực tế 100% hay Precision >90%.**

### Công nghệ

- **Python 3.13**: thu thập và xử lý dữ liệu, khai thác quan hệ dựa trên mẫu câu tiếng Việt.
- **Requests, feedparser, Beautiful Soup, trafilatura**: xử lý RSS và nội dung bài báo.
- **CSV / JSON**: lưu dữ liệu trung gian, kết quả kiểm tra và báo cáo.
- **Neo4j**: quản lý và truy vấn mạng lưới quan hệ.
- **WSL2 / Ubuntu**: môi trường chạy trong quá trình phát triển.

## 3. Nguồn dữ liệu

Nguồn được quản lý tại [`config/news_sources.csv`](config/news_sources.csv). Pipeline hiện cấu hình các cơ quan báo chí như Tuổi Trẻ, Thanh Niên, VnExpress, VTV, Dân trí, Tiền Phong, Báo Văn Hóa và Báo Điện tử Chính phủ. Không phải nguồn nào cũng cung cấp RSS: một số nguồn được sử dụng qua trang lưu trữ hoặc sitemap.

Bản RSS V4 bổ sung các kênh chuyên mục điện ảnh, giải trí, truyền hình và hậu trường. Việc một feed có trong cấu hình **không bảo đảm** feed còn hoạt động hoặc có bài báo phù hợp. Mỗi URL được kiểm tra để bảo đảm thuộc nhà xuất bản đã khai báo; việc tải bài tuân thủ giới hạn truy cập và quy tắc của nguồn.

Nguyên tắc dữ liệu:

- Chỉ sử dụng nội dung bài báo gốc đã tải để trích xuất quan hệ; metadata RSS dùng để tìm URL, không được coi là bằng chứng xác nhận cạnh.
- Loại URL từ Wikipedia, Wikidata và các miền Wiki liên quan khỏi pipeline News V2/V3/V4.
- Lưu URL xuất xứ, mã bài viết, câu bằng chứng và vị trí xuất hiện trong bài.
- Không tự tạo nút/cạnh thiếu căn cứ để đáp ứng chỉ tiêu số lượng.
- Không đưa toàn văn bài báo lưu trong cache riêng tư lên GitHub.

## 4. Cài đặt

### Yêu cầu

- Python 3.13 và `pip`.
- Neo4j đang chạy, có thể kết nối qua Bolt.
- Git; WSL2/Ubuntu hoặc môi trường Linux tương đương.

Thực hiện từ **thư mục gốc repository**:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-news-v2.txt
```

Tạo file `.env` trong thư mục gốc và điền thông tin Neo4j thực tế:

```dotenv
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=YOUR_NEO4J_PASSWORD
NEO4J_DATABASE=neo4j
```

**Không commit `.env`, mật khẩu, dữ liệu riêng tư hoặc cache nội dung bài báo lên GitHub.**

> Repository cần có các module `news_pipeline/unified.py`, `news_pipeline/rss_expand.py` và `news_pipeline/film_patterns_plus.py` của các bản cập nhật đã cài. Nếu các module chưa có, README không tự cài đặt chúng.

## 5. Chạy pipeline

### 5.1. Thu thập RSS, xử lý và import Neo4j bằng một lệnh

```bash
mkdir -p reports/news_v2
set -o pipefail
python -u -m news_pipeline.rss_expand run \
  --limit 300 \
  --delay 2 \
  --fetch-limit 200 \
  --fetch-batches 30 \
  --batch-size 200 \
  2>&1 | tee reports/news_v2/rss_v4.log
```

`--limit` giới hạn số entry đọc **trên mỗi feed**, không phải tổng URL. `--fetch-limit` là số bài được thử trong một đợt; `--fetch-batches` giới hạn số đợt tải. Dữ liệu RSS mới được lưu checkpoint sau từng feed. Dữ liệu đã có được tái sử dụng và các URL trùng được khử trùng lặp.

### 5.2. Chạy lại trên dữ liệu đã tải, không thu thập RSS mới

```bash
python -u -m news_pipeline.unified run \
  --discover none \
  --skip-fetch \
  2>&1 | tee reports/news_v2/unified.log
```

Lệnh này tái tạo assertion, kiểm tra bằng chứng, xuất CSV và cập nhật graph từ những bài đã có nội dung.

### 5.3. Chỉ xuất dữ liệu, chưa import Neo4j

```bash
python -u -m news_pipeline.rss_expand run \
  --limit 300 \
  --delay 2 \
  --fetch-limit 200 \
  --fetch-batches 10 \
  --no-import
```

### 5.4. Thu thập bổ sung bằng sitemap hoặc kho bài báo

```bash
python -u -m news_pipeline.unified run \
  --discover both \
  --discover-limit 1500 \
  --max-sitemaps 10 \
  --max-pages 10 \
  --max-attempts 20 \
  --fetch-limit 200 \
  --fetch-batches 10 \
  --delay 2
```

Các giới hạn giúp kiểm soát thời gian chạy và số lượt yêu cầu. Đối với sitemap, các trang không cho phép thu thập sẽ được bỏ qua, không tìm cách vượt hạn chế của nhà xuất bản.

## 6. Mô hình đồ thị Neo4j

Tất cả thực thể trong pipeline hiện tại sử dụng nhãn chung `NewsV2` và thuộc tính `dataset = 'news_v2'`.

| Loại thực thể | Nhãn phụ trong bản import đã sửa constraint |
| --- | --- |
| Cá nhân | `NewsV2Person` |
| Tác phẩm | `NewsV2Work` |
| Tổ chức | `NewsV2Organization` |

Ví dụ quan hệ: `DIRECTED`, `ACTED_IN`, `WROTE`, `PRODUCED`, `DISTRIBUTED_BY` và các loại khác được khai báo trong bộ trích xuất. **Chỉ những loại có cạnh thực tế mới được tính vào chỉ tiêu 11 loại quan hệ.**

Importer sử dụng `MERGE` theo `NewsV2.node_id` và nhãn phụ `NewsV2*` để tránh xung đột với các ràng buộc duy nhất của `Person`/`Work` từ những đồ thị cũ. Nhãn phụ này là bản sửa đã áp dụng trên máy phát triển, không phải mặc định của mọi bản V3 trước đó.

### Truy vấn xác minh trên Neo4j Browser

Đếm nút:

```cypher
MATCH (n:NewsV2)
WHERE n.dataset = 'news_v2'
RETURN count(n) AS TotalNodes;
```

Đếm cạnh và số loại quan hệ:

```cypher
MATCH (:NewsV2)-[r]->(:NewsV2)
WHERE r.dataset = 'news_v2'
RETURN count(r) AS TotalEdges,
       count(DISTINCT type(r)) AS RelationshipTypes;
```

Thống kê từng loại quan hệ:

```cypher
MATCH (:NewsV2)-[r]->(:NewsV2)
WHERE r.dataset = 'news_v2'
RETURN type(r) AS RelationshipType,
       count(r) AS Total
ORDER BY Total DESC;
```

## 7. Dữ liệu đầu ra và báo cáo

```text
config/
  news_sources.csv               # Danh mục báo và RSS/archive
  film_keywords.txt              # Từ khóa lọc bài
  project_targets.yaml           # Mục tiêu nghiệm thu
news_pipeline/
  rss_expand.py                  # Mở rộng và thu thập RSS V4
  unified.py                     # Điều phối pipeline và import Neo4j
  high_yield.py                  # Bộ trích xuất quan hệ
  film_patterns_plus.py          # Các mẫu câu mở rộng
  ...
data/news_v2/
  articles.csv                   # URL và metadata
  article_documents.csv          # Trạng thái fetch
  relation_assertions.csv        # Các assertion ứng viên
  unified_screening.csv          # Kết quả kiểm tra từng assertion
  private/article_text/         # Bài báo gốc: KHÔNG COMMIT
  export/graph/
    nodes.csv
    edges.csv
    edge_evidence.csv
reports/news_v2/
  rss_v4_collect.json
  rss_v4_progress.json
  unified_extraction.json
  unified_graph.json
  unified_neo4j.json
  rss_v4.log
```

Các file `data/news_v2/` và `reports/news_v2/` được tạo hoặc cập nhật trong quá trình chạy; không nhất thiết tồn tại trong một bản clone mới.

Xem tiến độ:

```bash
python -m news_pipeline.rss_expand report
python -m news_pipeline.unified status
python -m json.tool reports/news_v2/unified_graph.json
python -m json.tool reports/news_v2/unified_neo4j.json
```

## 8. Kiểm định chất lượng và Precision

Pipeline hiện tại tự động kiểm tra URL nguồn, hostname nhà xuất bản, nội dung được tải, mã SHA-256, câu bằng chứng nguyên văn, vị trí ký tự, cấu trúc thực thể, khả năng tái trích xuất và trùng lặp. Mỗi assertion nhận trạng thái `machine_pass` hoặc `rejected` cùng nguyên nhân tương ứng.

Đây là **machine screening**, không phải bộ Gold Standard đã được chấm độc lập. Các chỉ số `automatic_coverage_percent` hoặc `machine_pass_assertions` không thể thay thế phép đo **Edge Precision**. Báo cáo hiện tại chưa có kết quả đáng tin cậy để khẳng định Precision >90%; README không tự điền hoặc suy diễn chỉ số đó.

Mục tiêu học phần chỉ được xem là đạt đầy đủ khi số nút, số cạnh, số loại quan hệ và độ chính xác được đo và chứng minh bằng phương pháp phù hợp.

## 9. Kiểm thử và xử lý lỗi

Kiểm thử các module cập nhật:

```bash
python -m unittest discover -s tests -p 'test_unified_v3.py' -v
python -m unittest discover -s tests -p 'test_rss_v4.py' -v
```

Nếu Neo4j chỉ có vài nút/cạnh, đối chiếu số bài và quan hệ ở từng giai đoạn thay vì import lặp lại:

```bash
python -m news_pipeline.rss_expand report
python -m json.tool reports/news_v2/unified_extraction.json
python -m json.tool reports/news_v2/unified_graph.json
```

Nếu gặp `ModuleNotFoundError: No module named 'news_pipeline'`, chạy từ thư mục gốc bằng `python -m news_pipeline.rss_expand ...` thay vì gọi trực tiếp file `.py` trong thư mục con.

Nếu Neo4j báo uniqueness constraint khi import, kiểm tra `news_pipeline/unified.py`: `MERGE` phải xác định nút theo nhãn chung `NewsV2` và `node_id`, còn nhãn phân loại phải thuộc namespace `NewsV2*` để tránh va chạm với dữ liệu cũ. Không xóa constraint hoặc database để giải quyết lỗi này.

## 10. Repository và cách đóng góp

Repository: **[icolosh-bha/vietnam-film-network](https://github.com/icolosh-bha/vietnam-film-network)**.

Chỉ đưa lên GitHub mã nguồn, cấu hình không chứa bí mật, kiểm thử, tài liệu và báo cáo tổng hợp phù hợp. Không commit `.env`, `.venv`, `.backup`, tệp văn bản báo chí đầy đủ, dữ liệu bí mật hoặc log chứa thông tin nhạy cảm.

```bash
git status --short
git add README.md
git diff --cached --check
git commit -m "docs: update README for RSS V4 unified news graph"
git push origin main
```

---

**Phạm vi hiện tại:** mạng quan hệ ngành phim Việt Nam trích xuất từ báo chí; vận hành bằng pipeline tự động và một đồ thị Neo4j. Việc tăng dữ liệu hoặc cải tiến NLP phải đi kèm bằng chứng nguồn và đánh giá chất lượng, không được thay bằng số liệu tự tạo.
