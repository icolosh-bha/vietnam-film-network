import csv, collections, json, math
from pathlib import Path
from urllib.parse import urlsplit
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
D=Path(__file__).resolve().parent/'data'
def read(f): return list(csv.DictReader((D/f).open()))
N,E,R=map(read,['nodes.csv','edges.csv','review.csv'])
issues={25:'Tên hiển thị khác tên nguồn',34:'Chương trình hài ngoài phạm vi phim',47:'Nhãn hiển thị của bộ khác nguồn',63:'Chưa xác nhận đồng nhất tên Kiều Anh',73:'Âm nhạc chưa đủ để kết luận sáng tác',74:'Hậu tố DVD lẫn vào tên đơn vị'}
import hashlib
if hashlib.sha256((D/'review.csv').read_bytes()).hexdigest() != '89a3c2d3e97bf48f1cb474a0c8bf8d42bbf61c09a263273287b777f4802e5237':
 raise SystemExit('Mẫu đã thay đổi. Cần đối chiếu và chấm lại trước khi xuất báo cáo.')
for i,r in enumerate(R):r['judgment']=issues.get(i,'Khớp nguồn')
with (D/'review_scored.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=R[0]);w.writeheader();w.writerows(R)
C=Canvas(str(D.parent/'Bao-cao.pdf'),pagesize=(595,842))
for face,file in [('regular','DejaVuSans'),('bold','DejaVuSans-Bold')]:
 pdfmetrics.registerFont(TTFont(face,'/usr/share/fonts/truetype/dejavu/'+file+'.ttf'))
page=0
def start(title):
 global y,page
 if page:C.showPage()
 page+=1
 C.setFillColorRGB(.06,.30,.32);C.setFont('bold',10);C.drawString(48,792,'ĐIỆN ẢNH VIỆT NAM   /   PHÂN TÍCH MẠNG')
 C.setFont('bold',21);C.drawString(48,740,title)
 C.setFont('regular',9);C.drawString(48,38,'Báo cáo kỹ thuật   •   Bộ dữ liệu thực nghiệm');C.drawRightString(547,38,str(page));y=691
def p(s,b=False):
 global y
 face='bold' if b else 'regular';C.setFont(face,11);C.setFillColorRGB(.09,.13,.18)
 for line in simpleSplit(str(s),face,11,496):
  C.drawString(49,y,line);y-=17
 y-=8
count=collections.Counter(r['relation'] for r in E)
kinds=collections.Counter(r['kind'] for r in N)
start('01   Phạm vi và kết quả')
p('Mạng nghề nghiệp trong phim Việt Nam',True)
p('Một người có thể là diễn viên của phim này và là đạo diễn của phim khác. Gắn vai trò vào cạnh giúp truy vấn được từng lần hợp tác và giữ được tác phẩm làm bằng chứng.')
p(f'Bản dữ liệu gồm {len(N):,} nút, {len(E):,} cạnh và {len(count)} loại quan hệ. Các ngưỡng nghiệm thu quy mô lần lượt là 2.200, 5.500 và 11 theo yêu cầu 110%.')
for k,v in kinds.items():p(f'{k}     {v:,}')
p('Quốc gia sản xuất là tiêu chí chọn tác phẩm. Phim hợp tác quốc tế có ghi Việt Nam được đưa vào mạng. Bộ lọc dựa trên trường quốc gia và đạo diễn nên vẫn có thể thu nhận một số chương trình truyền hình ngoài phạm vi.')
start('02   Tổ chức công việc')
p('Phân công đề xuất theo vai trò',True)
for a in ['Phụ trách nguồn • Quản lý các thể loại gốc, kiểm tra nguồn báo và xem lỗi tải trong errors.log. Bàn giao danh mục URL và bộ nhớ đệm.','Phụ trách NLP • Kiểm tra nhãn tiếng Việt, dấu phân tách trong danh sách đoàn phim và ánh xạ tên riêng. Bàn giao nodes.csv, edges.csv và các quy tắc.','Phụ trách CSDL • Nạp bảng nút trước bảng cạnh, xác minh số lượng và chạy truy vấn hợp tác. Bàn giao phim.kuzu.','Phụ trách đánh giá • Đọc mẫu ngẫu nhiên, đối chiếu bằng chứng, tổng hợp lỗi định danh và báo cáo giới hạn thống kê.','Đề bài chưa cung cấp tên thành viên, mã số sinh viên hoặc kho GitHub. Cần điền thông tin thực tế trước khi nộp.']:p(a)
start('03   Thu thập Wikipedia')
p('crawl.py dùng urllib, lxml và tám luồng tải. Tập URL đã gặp hạn chế việc duyệt lặp qua các nhánh thể loại; mỗi trang phản hồi được lưu dưới dạng gzip theo hàm băm SHA-256 của URL.')
p('Các nhánh đầu vào gồm phim theo năm, phim theo đạo diễn, phim theo đơn vị sản xuất và phim truyền hình. Bộ thu thập đọc danh sách thành viên và thể loại con trong ba lượt. Trang phân trang ngoài kết quả đầu của một thể loại có thể bị bỏ sót.')
p(f"Danh mục phát hiện gồm {len(json.loads((D/'pages.json').read_text()))} URL ứng viên. Sau bước lọc và trích xuất có {kinds['Film']} nút tác phẩm.")
p('Một số yêu cầu bị máy chủ trả về HTTP 429. Bộ nhớ đệm cho phép chạy lại trên những trang thiếu. Nhật ký lỗi ghi theo từng lần yêu cầu nên số dòng lỗi có thể lớn hơn số trang còn thiếu.')
start('04   Khai thác nguồn báo chí')
p('press.py tìm liên kết ngoài trên trang Wikipedia của phim, chọn các tên miền báo Việt và lấy văn bản đoạn trong bài. Bản chạy giới hạn 240 URL theo thứ tự URL để kiểm soát khối lượng tải.')
press=[json.loads(x) for x in (D/'press.jsonl').open()]
for host,n in collections.Counter(urlsplit(x[0]).hostname for x in press).most_common():p(f'{host}     {n} bài có văn bản')
p('Luật xử lý câu yêu cầu cùng xuất hiện tên phim và cụm “đạo diễn + tên người”. Nguồn báo được gắn vào cạnh đạo diễn có sẵn dưới dạng URL và câu trích.')
p(f"{sum(bool(r['press']) for r in E)} cạnh có dẫn chứng báo chí bổ sung. Cùng xuất hiện trong câu vẫn có thể xảy ra khi bài đang so sánh hai phim.")
ex=next(r for r in E if r['press']);p(ex['film']+'   /   '+ex['src'],True);p(ex['press'].split(' | ')[-1][:320])
start('05   Tiền xử lý và định danh')
for s in ['1. Đọc bảng thông tin đầu tiên. So khớp chính xác nhãn trường và kiểm tra quốc gia. Loại một số chương trình trò chơi hoặc thực tế theo thể loại và trường giám khảo.','2. Chuẩn hóa Unicode NFC và khoảng trắng. Dùng thẻ xuống dòng, phần tử danh sách, dấu phẩy và một số ký hiệu phân cách để tách tên. Loại chú thích và mã định dạng khỏi văn bản.','3. Dùng trang đích của liên kết Wiki làm khóa thực thể khi có. Tên không liên kết được so với tập tên đích cùng loại. Loại mục có nhiều đích cạnh tranh; tên chưa có đích được giữ dưới dạng khóa văn bản.','4. Nhóm theo chủ thể, loại cạnh, đối tượng và phim. Một cặp đạo diễn – diễn viên có thể xuất hiện nhiều lần nếu có nhiều tác phẩm chung.','5. Một khóa tên chưa có liên kết có thể gộp nhầm hai người đồng danh. Ngược lại, trang đổi hướng hoặc nghệ danh chưa ánh xạ có thể tạo hai nút cho một người.']:p(s)
start('06   Từ điển quan hệ')
meaning=['Diễn xuất','Phát sóng','Âm nhạc, suy ra sáng tác','Chỉ đạo sáng tạo','Đạo diễn','Đạo diễn và diễn viên cùng phim','Phát hành','Dựng phim','Giám chế','Dẫn chuyện','Sản xuất','Đơn vị sản xuất','Quay phim','Lồng tiếng','Viết kịch bản','Viết cốt truyện']
for (k,n),m in zip(sorted(count.items()),meaning):p(f'{k}    ·    {m}    ·    {n:,}')
p('DIRECTED_ACTOR lưu phim chung trong thuộc tính film. Cạnh này chỉ chứng minh hai vai trò trong đoàn phim. Chứng cứ về việc đích thân tuyển vai cần một phát biểu riêng.')
start('07   Cơ sở dữ liệu và truy vấn')
p('Kùzu 0.11.3 là hệ quản trị đồ thị thuộc tính nhúng được đề xuất cho bài tập. CSDL đóng gói trong một tệp, hỗ trợ Cypher và mở rộng đường đi nhiều bước. Quy trình nạp tạo một bảng Entity và một bảng cạnh cho mỗi loại quan hệ.')
p('Đếm số lượt tham gia của diễn viên dưới từng đạo diễn',True)
p('MATCH (d:Entity)-[:DIRECTED]->(f:Entity)<-[:ACTED_IN]-(a:Entity) RETURN d.id, count(*) AS credits ORDER BY credits DESC LIMIT 10')
p('Đường đi hai bước qua phim biểu diễn một quan hệ nghề nghiệp có ngữ cảnh. Khi tính bậc của một người cần xác định trước đơn vị là số phim, số lượt hợp tác hoặc số đồng nghiệp phân biệt.')
p('Chạy thuật toán trên hình chiếu người – người bằng cách chọn DIRECTED_ACTOR. Khi tính thành phần liên thông yếu, duyệt cạnh theo cả hai chiều; khi đo số cộng sự, gộp các lần làm chung phim của cùng một cặp.')
start('08   Cấu trúc mạng hợp tác')
pairs=collections.Counter((r['src'],r['dst']) for r in E if r['relation']=='DIRECTED_ACTOR')
p(f'{len(pairs):,} cặp đạo diễn – diễn viên phân biệt trong {sum(pairs.values()):,} lần cùng đứng tên phim. Danh sách sau sắp theo số phim chung.')
for (a,b),n in pairs.most_common(9):p(f'{a.split("|")[1]}   /   {b.split("|")[1]}    ·    {n} phim')
p('Số lần xuất hiện chịu ảnh hưởng của độ đầy đủ danh sách diễn viên trên Wiki. Diễn viên quần chúng và nhân sự hậu trường ít được ghi nhận có thể có bậc thấp hơn số lần hợp tác thực tế.')
start('09   Kiểm định độ chính xác')
p('Đơn vị kiểm định là một cạnh đã xuất. Chọn ngẫu nhiên đều 80 cạnh không hoàn lại với seed 20261207. Đối chiếu tên, vai trò và tác phẩm với bảng thông tin nguồn; cạnh suy ra cần cả hai trường trong cùng phim.')
p('74/80 cạnh khớp trong lần rà soát, tương ứng precision mẫu 92,5%. Sáu trường hợp ngoài phạm vi, mơ hồ hoặc có lỗi định danh được tính là không đạt. Khoảng Wilson 95% xấp xỉ 84,6–96,5%.')
for i,v in issues.items():p(f'Mẫu {i:02}    {v}')
p('Mẫu do trợ lý đối chiếu, chưa có người gán nhãn độc lập. Kết quả đo mức khớp nguồn, chưa đo recall hoặc chứng minh precision toàn mạng vượt 90% với độ tin cậy 95%. Tệp review_scored.csv lưu từng phán định.')
start('10   Bàn giao và giới hạn')
p('Bản phát hành có mã thu thập, trích xuất, tạo CSDL, bảng cạnh kèm chứng cứ, mẫu đánh giá và báo cáo. Các phép đếm trên CSDL khớp với số bản ghi CSV. Có thể chạy truy vấn từ dữ liệu đã nạp mà không tải lại trang nguồn.')
p('Chưa tách vai chính/phụ, đóng cặp màn ảnh, casting, tranh cãi hoặc chê bai. Để thêm các quan hệ này cần phát biểu có chủ thể, tác phẩm, động từ và ngữ cảnh phủ định rõ ràng. Danh sách diễn viên đơn thuần không xác nhận cặp đôi trên màn ảnh.')
p('Ưu tiên cải tiến là xác minh tên chưa có liên kết, xử lý chuyển hướng Wiki, phân biệt ca sĩ và nhạc sĩ, thêm phân trang và kiểm định độc lập theo từng loại cạnh.')
p('Mã nguồn GitHub',True);p('Chưa có URL kho của nhóm. Mã nguồn đầy đủ nằm trong gói bàn giao. README.md mô tả cách tái lập từng bước.')
p('Nguồn đối chiếu',True);p('URL trang gốc nằm ở cột url của edges.csv. Cột press lưu URL và câu báo chí khi quy tắc tìm được bằng chứng. Mỗi lần tải lại có thể nhận phiên bản trang mới.')
C.save()
