# Mạng phim Việt Nam

Mở báo cáo trong Bao-cao.pdf. Dữ liệu đã nạp ở data/phim.kuzu. Python 3.12, kuzu==0.11.3, lxml và reportlab. Script báo cáo dùng font DejaVu Sans trên Linux. Chạy lệnh từ thư mục dự án.

```sh
python -m pip install kuzu==0.11.3 lxml reportlab
python -c "import kuzu; db=kuzu.Database('data/phim.kuzu',read_only=True,buffer_pool_size=268435456); print(kuzu.Connection(db).execute('MATCH ()-[r]->() RETURN count(r)').get_next())"
```

Để dùng Neo4j 5, cài gói neo4j và cấu hình NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DATABASE trỏ đến CSDL của nhóm. Chạy python neo4j_import.py. Mã nạp dùng MERGE theo định danh và phim, phù hợp để chạy lại trên cùng snapshot. Bản đã kiểm thử tại workspace sử dụng Kùzu.

## Tạo lại dữ liệu

Chạy theo thứ tự crawl.py, press.py, build.py và database.py bằng Python. Hai bước đầu cần mạng. Cache gzip nằm trong data/cache, dùng chung giữa các bước. Khi gặp HTTP 429 hãy đợi trước khi chạy lại. Mạng nguồn thay đổi theo thời gian. Dùng thư mục dự án riêng cho mỗi lần cập nhật để giữ snapshot cũ.

sample.py lấy mẫu và đọc lại bảng nguồn từ cache. report.py xuất bản đánh giá đã đối chiếu cho snapshot hiện tại. Mẫu mới cần được chấm lại. data/audit.csv dành cho một lượt đánh giá độc lập 300 cạnh.

Trong edges.csv, src là chủ thể, dst là đối tượng, film là khóa tác phẩm làm ngữ cảnh. Cặp đạo diễn và diễn viên có thể có nhiều cạnh nếu cùng làm nhiều phim. Nguồn và văn bản đối chiếu ở url, evidence và press. Tên nút hiển thị có thể khác khóa Wiki do nghệ danh hoặc nhãn liên kết. Chỉ đóng gói trích đoạn sử dụng cho đồ thị; bản HTML và toàn văn báo lưu tại máy thu thập.
