# Thu thập dữ liệu điện ảnh Việt Nam

Từ danh mục trong `Du-an-tich-hop.zip`, chương trình đọc lại các trang phim trên Wikipedia tiếng Việt và lấy nội dung báo chí theo từng đoạn. Đầu ra dùng chung định danh phim với dữ liệu của nhóm để người xử lý NLP có thể nối bài báo với tác phẩm.

## Chuẩn bị

Tải `Du-an-tich-hop.zip` từ thư mục Drive của nhóm và đặt trong `data_collection/`. Chương trình chỉ đọc bốn bảng dưới `inputs/data/` trong ZIP. Dùng Python 3.10 trở lên, chạy từ thư mục gốc dự án.

```bash
cd data_collection
python -m pip install -r requirements.txt
python collect.py Du-an-tich-hop.zip --refresh --limit 3 --out demo
```

Lệnh thử tải tối đa ba URL mỗi nhóm gồm trang phim, bài có liên kết phim và bài độc lập. Trong lần thử với 3 phim và 6 bài báo, chương trình tạo 41 nút và 69 cạnh. Kết quả thay đổi khi nguồn cập nhật HTML.

Để chạy toàn bộ danh mục, dùng thư mục đầu ra mới cho mỗi lần quét.

```bash
python collect.py Du-an-tich-hop.zip --refresh --workers 4 --out fresh
```

### Cách thu thập

1. [dataset.py](dataset.py) kiểm tra khóa nút, khóa cạnh theo phim và các mã phim trong JSONL.
2. [collect.py](collect.py) lấy URL phim từ bảng cạnh. Chương trình học ánh xạ nhãn trong bảng thông tin Wikipedia sang loại quan hệ từ trường bằng chứng của bộ dữ liệu.
3. Với mỗi vai trò, chương trình chỉ nhận tên khớp duy nhất trong danh mục. Đạo diễn và diễn viên cùng phim tạo cạnh `DIRECTED_ACTOR`. Phim mới và tên chưa có trong danh mục cần được bổ sung ở đợt cập nhật danh mục.
4. Trình tải hợp nhất URL bài báo đã có với liên kết trích dẫn trên trang phim thuộc các tên miền trong ZIP. Mỗi URL giữ danh sách phim liên quan. Bài độc lập giữ danh sách rỗng. Bộ lọc yêu cầu tiêu đề và ít nhất 250 ký tự nội dung, loại đoạn trùng trong bài.

### Kiểm tra bộ dữ liệu gốc ngoại tuyến

```bash
python collect.py Du-an-tich-hop.zip --out baseline
```

Lệnh này kiểm tra và xuất lại dữ liệu có sẵn trong ZIP. Bảng dưới ghi nhận số liệu của tệp Drive có MD5 `ca4477f01cacdc5438ded56d5a63f5dc`.

| Tệp | Nội dung | Quy mô trong ZIP |
| --- | --- | ---: |
| `nodes.csv` | 837 phim, 3.359 người, 563 tổ chức | 4.759 nút |
| `edges.csv` | Quan hệ Wikipedia thuộc 16 loại | 16.463 cạnh |
| `news.jsonl` | Bài có liên kết phim | 3.293 bài |
| `newsroom.jsonl` | Bài thu thập riêng | 66 bài |

Hai tệp JSONL có 3.359 URL phân biệt từ 10 tên miền. Mỗi dòng lưu lần lượt URL, tiêu đề, danh sách mã phim và danh sách đoạn văn. Bảng cạnh lưu `src, relation, dst, film, url, evidence, press`. Khi quét mới, trường `press` để trống cho bước đối chiếu bằng chứng báo chí.

Đọc `summary.json` để xem số lượng theo loại thực thể, quan hệ và nguồn báo. Kiểm tra `errors.json` để biết URL gặp lỗi hoặc thiếu dữ liệu. Các phép kiểm tra cấu trúc chưa đánh giá độ chính xác ngữ nghĩa của cạnh. Giữ ZIP và thư mục kết quả trên máy thu thập.
