import csv,json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Table,TableStyle
D=Path(__file__).resolve().parent
stats=json.loads((D/'verified.json').read_text())
with (D/'edges.csv').open() as f:E=list(csv.DictReader(f))
with (D/'nodes.csv').open() as f:N={r['id']:r for r in csv.DictReader(f)}
for name,file in [('DV','DejaVuSans'),('DVB','DejaVuSans-Bold')]:
 pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/dejavu/'+file+'.ttf'))
body=ParagraphStyle('body',fontName='DV',fontSize=11,leading=17,spaceAfter=12)
heading=ParagraphStyle('head',fontName='DVB',fontSize=22,leading=28,spaceAfter=21,textColor=colors.HexColor('#154956'))
small=ParagraphStyle('small',fontName='DV',fontSize=9,leading=13)
flow=[]
def title(s):
 if flow:flow.append(PageBreak())
 flow.append(Paragraph(escape(s),heading))
def p(s):flow.append(Paragraph(escape(s),body))
def table(rows):
 t=Table([[Paragraph(escape(str(c)),small) for c in r] for r in rows],colWidths=[300,135]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#d9ece8')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),0.25,colors.lightgrey)]));flow.extend([t,Spacer(1,12)])
rel=stats['relations']
title('Mạng báo chí về phim Việt Nam')
p('Báo cáo thực nghiệm • Trích xuất thông tin tiếng Việt và phân tích bằng Neo4j')
p('Đơn vị phân tích là bài báo, tác phẩm, cá nhân hoặc tổ chức được văn bản nhắc đến. Khi bài báo có dấu hiệu ngôn ngữ đủ rõ, bộ trích xuất liên kết người với tác phẩm theo vai trò. Mỗi cạnh lưu URL và đoạn bằng chứng.')
table([['Chỉ tiêu','Đếm trong Neo4j'],['Nút',stats['nodes']],['Cạnh',stats['edges']],['Loại quan hệ',len(rel)]])
p('Ngưỡng nghiệm thu theo yêu cầu 110% là 2.200 nút, 5.500 cạnh và 11 loại. Phép đếm trên đây dành riêng cho lớp báo chí.')
title('02   Tổ chức công việc')
p('Đề xuất phân công cho nhóm. Chưa có thông tin tên hoặc mã sinh viên.')
for s in ['Nguồn dữ liệu • Lựa chọn đầu báo, kiểm tra URL, theo dõi phản hồi lỗi, kiểm tra bài và đoạn thân bài.', 'Xử lý ngôn ngữ • Chuẩn hóa tên và tên phim, xử lý từ chỉ nghề nghiệp, kiểm tra các tên có thể chỉ nhiều người.', 'Cơ sở dữ liệu • Thiết kế khóa, nạp Neo4j theo lô, đối chiếu dữ liệu sau khi nạp và chuẩn bị môi trường WSL2.', 'Đánh giá • Đọc mẫu cạnh kèm bằng chứng, phân tích các ca suy diễn sai quan hệ và báo cáo mức độ bất định.']:p(s)
title('03   Nguồn và phạm vi')
p('Danh mục phim Việt Nam và tên người trong ê-kíp từ Wiki cung cấp từ điển và URL đầu vào. Bộ thu thập mở từng URL báo, lấy tiêu đề và đoạn nội dung. Cạnh trong lớp báo chí được sinh từ chính nội dung đã tải hoặc từ hai credit có dẫn chứng báo.')
hosts=Counter(urlsplit(k.split('|',1)[1]).hostname for k,v in N.items() if v['kind']=='Article')
table([['Tên miền','Bài trong mạng'],*hosts.most_common()])
p('Nguồn chỉ bao phủ những bài được dẫn từ các trang phim đã thu thập. Số bài theo tên miền cũng phụ thuộc vào khả năng truy cập và cấu trúc HTML.')
title('04   Thu thập và chuẩn hóa')
for s in ['Cache • crawl.py lưu HTML nén theo hàm băm URL. news_collect.py lập hàng đợi URL duy nhất và dùng tối đa 24 luồng cho các yêu cầu đọc độc lập.', 'Tách bài • Chọn tiêu đề H1 và đoạn văn từ phần nội dung, bỏ đoạn lặp. Đồng nhất khoảng trắng, chuẩn hóa Unicode NFC và chia câu theo dấu kết thúc câu.', 'Loại trùng • Một bài có nhiều URL có thể xuất hiện trong tập ứng viên. Cặp tiêu đề và đoạn mở đầu đã chuẩn hóa được dùng để phát hiện bản trùng.', 'Khớp phim • Tên phim phải xuất hiện trong tiêu đề hoặc thân bài. Tên từ hai từ trở xuống cần dấu trích dẫn hoặc từ “phim” đứng trước. Cách này làm giảm nhầm lẫn nhưng bỏ sót một số cách trình bày.']:p(s)
title('05   Nút và nhận diện tên')
table([['Loại nút','Số lượng'],*stats['kinds'].items()])
p('Mỗi người hoặc tổ chức được liên kết với khóa thực thể trong danh mục phim. Trong phạm vi từng phim, bí danh trỏ đến nhiều khóa bị loại. Tên dài được so theo biên từ và đúng kiểu viết hoa; tên viết tắt chỉ được giữ khi đủ dài.')
p('Nút Article nhận URL làm khóa. Nút Outlet lấy tên miền làm định danh. MENTIONS_PERSON ghi sự xuất hiện của tên ở cấp bài. Để tính số cộng sự nghề nghiệp, chỉ dùng cạnh credit hoặc cạnh chiếu có ngữ cảnh phim.')
title('06   Phân loại cạnh')
table([['Quan hệ','Số cạnh'],*sorted(rel.items(),key=lambda x:-x[1])])
title('07   Từ câu báo đến credit')
p('Phép trích xuất trực tiếp tìm cấu trúc chủ thể và vị từ như “do … làm đạo diễn”. Nhánh khác yêu cầu tên người gần dấu hiệu nghề nghiệp, phim trong câu hoặc tiêu đề và credit tương ứng trong từ điển phim. Chỉ một trong hai điều kiện tên + vai trò hoặc tên + phim chưa đủ để sinh cạnh theo nhánh này.')
for typ in ['ACTED_IN','DIRECTED','PRODUCED']:
 r=next((r for r in E if r['relation']==typ),None)
 if r:p(typ+' • '+N[r['src']]['name']+' → '+N[r['dst']]['name']);p(r['evidence'][:300])
p('Khi có hai credit của cùng phim, phép chiếu cho phép nối đạo diễn và diễn viên. Bằng chứng cho hai vế được lưu trong thuộc tính evidence.')
title('08   Neo4j và phân tích mạng')
p('Neo4j Community 5.26 lưu mỗi quan hệ bằng một kiểu cạnh. Ràng buộc duy nhất trên FilmEntity.id và MERGE theo hai đầu, phim, lớp nguồn giúp nạp lại cùng snapshot. Chương trình verify.py so từng loại cạnh trong CSV với kết quả trả về qua Bolt.')
p('Đạo diễn có nhiều cộng sự diễn viên phân biệt nhất trong phép chiếu của tập báo.')
table([['Đạo diễn','Số diễn viên'],*[(r['director'],r['actors']) for r in stats['directors']]])
p('Bậc chỉ phản ánh những quan hệ bộ trích xuất tìm thấy trong nguồn báo đã quét. Độ nổi tiếng trên báo và mức phủ của từ điển ảnh hưởng trực tiếp đến kết quả.')
title('09   Kiểm định và sai số')
score=D/'quality.json'
if score.exists():
 q=json.loads(score.read_text());p(q['summary'])
else:p('Chưa có kết quả kiểm định riêng cho lớp báo chí.')
p('Đánh giá cần kiểm tra đúng hai đầu cạnh, loại cạnh và phim liên quan. Một bài có thể nhắc đến nhiều tác phẩm hoặc vai trò trước đây của nhân vật. Khoảng cách giữa tên người và từ chỉ vai trò có thể gây nhầm đối tượng.')
p('Sai số nguồn gồm tiêu đề phim trùng cụm từ thông dụng, người trùng tên và đoạn đề xuất bài liên quan lọt vào vùng nội dung. Kết quả đánh giá trên mẫu ngẫu nhiên chung không đại diện riêng cho các loại hiếm.')
title('10   Bàn giao và tái lập')
p('Trong WSL2 Ubuntu, chạy bash wsl-import.sh từ thư mục đã giải nén. Docker Compose tạo Neo4j Community, ràng buộc cổng Browser và Bolt vào loopback. Script chờ Bolt sẵn sàng rồi nạp dữ liệu báo chí.')
p('WSL2.md trình bày truy vấn thống kê và cách thu thập lại. Các file CSV, verified.json và bản dump Neo4j dành cho cùng snapshot. Có thể sử dụng đường đi và bậc trên mạng cộng sự sau khi lọc theo loại cạnh.')
p('Các quan hệ tuyển vai hoặc tranh cãi cần câu chỉ rõ người phát biểu, đối tượng, phủ định và nguồn. Mức bao phủ những tình huống này còn hạn chế. Bộ trích xuất sử dụng từ điển nên có thể bỏ sót nhân sự lần đầu xuất hiện trên báo.')
p('Nhóm chưa cung cấp URL kho GitHub hoặc danh sách thành viên. Mã nguồn được bàn giao trong gói tải về. Chưa xác minh trên máy Windows/WSL2 thực tế.')
title('11   Mạng nghề nghiệp kết hợp')
combined=json.loads((D/'combined.json').read_text())
p('Neo4j thứ hai lưu cả credit tham chiếu từ Wikipedia và lớp báo chí. Hai nguồn cho cùng credit được giữ riêng để người đọc có thể tra lại bằng chứng. Nút trùng định danh dùng chung giữa hai lớp.')
table([['Chỉ tiêu', 'Kết quả đối chiếu'],['Nút trong CSDL kết hợp',combined['nodes']],['Cạnh bằng chứng',combined['edges']],['Loại quan hệ',combined['types']],['Nút người, tổ chức, tác phẩm',combined['career_nodes']],['Cạnh nghề nghiệp sau khử trùng theo phim',combined['career_edges']]])
p('Trong mạng kết hợp, 21.596/38.059 cạnh bằng chứng (56,7%) đến từ lớp báo chí. Trong lớp thuần báo, khi lọc bỏ tài liệu và tòa soạn còn 3.741 cạnh nghề nghiệp, 1.257 nút có cạnh và 14 loại. Phần còn lại mô tả bài báo, đơn vị xuất bản hoặc đối tượng được đề cập.')
p('Dùng combined/neo4j.dump hoặc chạy bash wsl-import.sh --with-wiki khi cần phân tích mạng nghề nghiệp đạt cả quy mô nút và cạnh. Bản dump trong press_graph chỉ chứa lớp báo.')
def footer(c,d):
 c.setFont('DV',9);c.drawString(45,30,'Điện ảnh Việt Nam   /   Neo4j');c.drawRightString(545,30,str(d.page))
SimpleDocTemplate(str(D/'Bao-cao-bao-chi.pdf'),pagesize=A4,topMargin=50,bottomMargin=48,title='Mạng báo chí về phim Việt Nam').build(flow,onFirstPage=footer,onLaterPages=footer)
