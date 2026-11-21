from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


OUT = Path(__file__).parent / 'Bao_cao_chuc_nang_mua_hang_va_danh_gia_NCC.docx'
doc = Document()
sec = doc.sections[0]
sec.top_margin = sec.bottom_margin = Cm(2)
sec.left_margin, sec.right_margin = Cm(2.7), Cm(2)
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'
normal.font.size = Pt(13)
normal.paragraph_format.line_spacing = 1.15
normal.paragraph_format.space_after = Pt(6)
for name, size in [('Title', 23), ('Subtitle', 15), ('Heading 1', 16), ('Heading 2', 14)]:
    style = doc.styles[name]
    style.font.name = 'Times New Roman'
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string('17365D')


def p(text, style=None):
    return doc.add_paragraph(text, style)


def h(text, level=1):
    doc.add_heading(text, level)


def bullets(items):
    for item in items:
        p(item, 'List Bullet')


def formula(text):
    row = doc.add_table(rows=1, cols=1)
    row.style = 'Table Grid'
    row.cell(0, 0).text = text
    p('')


def table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    for c, text in zip(t.rows[0].cells, headers):
        c.text = text
        for run in c.paragraphs[0].runs:
            run.bold = True
    for row in rows:
        for c, text in zip(t.add_row().cells, row):
            c.text = text
    p('')


title = p('BÁO CÁO MÔ TẢ CHỨC NĂNG', 'Title')
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
p('Tính nhu cầu nguyên liệu, đề xuất nhập hàng,\nquản lý xuất nhập kho và đánh giá nhà cung cấp', 'Subtitle').alignment = WD_ALIGN_PARAGRAPH.CENTER
p('Dự án KLTN • Tài liệu phục vụ trình bày với giảng viên').alignment = WD_ALIGN_PARAGRAPH.CENTER
p('Ngày lập: 12/11/2026').alignment = WD_ALIGN_PARAGRAPH.CENTER
h('1. Mục đích và phạm vi')
p('Tài liệu mô tả cách các chức năng hiện được triển khai trong mã nguồn dự án KLTN: tính thiếu nguyên liệu, xếp hạng nhà cung cấp, lập và duyệt đề xuất, tạo đơn mua, nhận hàng nhiều đợt, lưu lịch sử và xuất nguyên liệu cho sản xuất.')
p('Cơ sở mô tả là mã nguồn tại E:\\KLTN\\Lan2\\KLTN. Các ví dụ trong tài liệu là số liệu minh họa, không phải dữ liệu thật của hệ thống. Việc đọc mã nguồn chưa xác nhận trạng thái triển khai, cấu trúc hay dữ liệu của cơ sở dữ liệu đang chạy.')
h('2. Luồng nghiệp vụ tổng thể')
formula('Dự báo sản phẩm → Quy đổi nguyên liệu theo BOM → Tính thiếu và lượng cần mua → Gợi ý NCC → Lập đề xuất → Duyệt đề xuất → Sinh đơn mua → Duyệt đơn mua → Nhận hàng → Cập nhật tồn và điểm NCC')
p('Nhánh sản xuất sử dụng tồn kho thông qua ba thao tác: giữ nguyên liệu theo kế hoạch, xuất nguyên liệu thực tế và hủy phần giữ chưa sử dụng. Lịch sử giao hàng quá khứ có thể được nhập riêng để bổ sung dữ liệu đánh giá NCC.')
h('3. Tính nhu cầu và lượng nguyên liệu cần mua')
h('3.1. Quy đổi nhu cầu dự báo theo BOM', 2)
p('Người dùng chọn một lần dự báo. Hệ thống cộng số lượng dự báo theo sản phẩm, sau đó sử dụng BOM đang áp dụng để tính nhu cầu từng nguyên liệu. BOM là công thức phối trộn nguyên liệu cho sản phẩm.')
formula('Nhu cầu nguyên liệu (kg) = Số sản phẩm dự báo × Khối lượng một sản phẩm (kg) ÷ Hệ số thu hồi × Tỷ lệ phối trộn nguyên liệu')
p('Ví dụ: dự báo 1.000 sản phẩm, mỗi sản phẩm nặng 0,5 kg, hệ số thu hồi 80%, nguyên liệu A chiếm 60% thì nhu cầu A = 1.000 × 0,5 ÷ 0,8 × 0,6 = 375 kg.')
bullets(['Mỗi sản phẩm phải có đúng một BOM đang sử dụng.', 'Tổng tỷ lệ phối trộn phải bằng 100%; hệ số thu hồi + tỷ lệ hao hụt phải bằng 100%.', 'Khối lượng sản phẩm và đơn vị kg/g phải hợp lệ. Hệ thống báo lỗi khi thiếu hoặc sai dữ liệu bắt buộc.'])
h('3.2. Tính thiếu hàng và giới hạn lượng mua', 2)
p('Hệ thống dùng bản ghi tồn kho mới nhất của từng nguyên liệu. Lượng đã giữ cho sản xuất được gọi là số lượng book.')
formula('Tồn khả dụng = Tồn thực tế − Số lượng book\nHàng đang về = Tổng (Số lượng đặt − Lũy kế thực nhận) của các đơn DA_DUYET còn thiếu\nSố lượng thiếu = Nhu cầu dự báo + Tồn an toàn − Tồn khả dụng − Hàng đang về\nSức chứa còn lại = max(0, Tồn tối đa − Tồn khả dụng − Hàng đang về)\nLượng cần mua = min(max(0, Số lượng thiếu), Sức chứa còn lại)')
p('Ví dụ: nhu cầu 100 kg, tồn an toàn 20 kg, tồn khả dụng 50 kg và hàng đang về 30 kg thì thiếu 40 kg. Nếu tồn tối đa là 105 kg, sức chứa theo công thức hiện tại là 25 kg, nên hệ thống đề nghị mua 25 kg.')
bullets(['Số lượng thiếu âm thể hiện đang dư so với nhu cầu và mức an toàn; lượng cần mua luôn không âm.', 'Đơn chưa duyệt chưa được tính là hàng đang về. Khi nhận một phần, chỉ phần còn thiếu của đơn mở được tính.', 'Hiện chưa lọc hàng đang về theo thời điểm giao so với kỳ cần nguyên liệu.', 'Tồn kho đơn vị g được đổi sang kg khi tính nhu cầu. Kết quả trả về làm tròn hai chữ số thập phân.', 'Thiếu bản ghi tồn kho sẽ báo lỗi; hệ thống không tự giả định tồn bằng 0.'])
h('4. Đánh giá hiệu suất nhà cung cấp')
h('4.1. Dữ liệu và tiêu chí tính điểm', 2)
p('Điểm hiệu suất NCC được tính từ lịch sử giao nhận thực tế và lịch sử giao hàng nhập bổ sung. Một đơn có nhiều phiếu nhận được gộp lại thành một đơn khi tổng hợp KPI. KPI là chỉ số đo hiệu suất.')
table(['Tiêu chí', 'Trọng số', 'Cách xác định'], [
    ['Chất lượng', '35%', 'Tỷ lệ lượng đạt kiểm định trên lượng giao; chỉ dùng dòng có kết quả kiểm định.'],
    ['Đúng hạn', '30%', 'Số đơn chốt có giao hàng và ngày nhận cuối không vượt ngày hẹn / tổng số đơn chốt.'],
    ['Giao đủ', '20%', 'Lũy kế lượng chấp nhận nhập kho / lượng đặt; bình quân từng dòng rồi bình quân các đơn.'],
    ['Thời gian giao', '15%', 'min(1, số ngày dự kiến trong cấu hình / thời gian giao thực tế trung bình). Thực tế bằng 0 ngày được tính 1.'],
])
p('Các tỷ lệ thành phần được đưa về khoảng 0–1. Thời gian giao thực tế trung bình lấy từ ngày đặt đến ngày nhận cuối của các đơn đã chốt có giao hàng. Chất lượng được cộng theo từng đơn vị đo, tính tỷ lệ mỗi đơn vị rồi lấy trung bình để tránh cộng trực tiếp các đơn vị khác nhau.')
h('4.2. Công thức điểm và dữ liệu còn thiếu', 2)
formula('Độ đầy đủ KPI = Tổng trọng số các KPI có dữ liệu\nĐiểm NCC = [Tổng (KPI × trọng số có dữ liệu) / Độ đầy đủ KPI] × 100')
p('Nếu đầy đủ bốn KPI, công thức tương đương: Điểm NCC = (Chất lượng × 0,35 + Đúng hạn × 0,30 + Giao đủ × 0,20 + Điểm thời gian giao × 0,15) × 100.')
p('Ví dụ: chất lượng 95%, đúng hạn 80%, giao đủ 90%, điểm thời gian giao 100% thì điểm = 33,25 + 24 + 18 + 15 = 90,25/100.')
bullets(['Thiếu KPI nào thì loại trọng số KPI đó khỏi mẫu số. Không có KPI nào thì trả về chưa có điểm.', 'Đơn đang giao dở đã tham gia tỷ lệ giao đủ; điểm có thể giảm tạm thời khi đơn chưa nhận xong.', 'Đúng hạn và thời gian giao chỉ dùng đơn đã chốt theo điều kiện của từng KPI.', 'Dòng chưa kiểm định không được coi là chất lượng đạt; lượng nhập kho không tự thay thế lượng đạt kiểm định.', 'KPI được tổng hợp chung theo NCC. Hệ thống tính điểm trên các cấu hình nguyên liệu NCC cung ứng, rồi lấy trung bình; cấu hình số ngày giao có thể làm điểm từng cấu hình khác nhau.', 'Điểm được làm tròn hai chữ số thập phân. Nhận hàng, nhập lịch sử và thao tác tính lại điểm đều có thể cập nhật điểm NCC.'])
h('5. Gợi ý và xếp hạng nhà cung cấp')
p('Điểm ưu tiên dùng khi mua hàng khác với điểm hiệu suất NCC. Hệ thống lấy các NCC đang hoạt động có cung ứng nguyên liệu được chọn, xét xác nhận cung ứng trước rồi mới so sánh điểm.')
h('5.1. Ưu tiên theo xác nhận cung ứng', 2)
table(['Thứ tự', 'Nhóm', 'Điều kiện'], [
    ['1', 'Đã xác nhận đủ', 'Bản xác nhận mới nhất còn hiệu lực, lượng còn lại đủ cho yêu cầu.'],
    ['2', 'Chưa xác nhận', 'Chưa có xác nhận hoặc xác nhận mới nhất chưa có hiệu lực/đã hết hạn.'],
    ['3', 'Đã xác nhận không đủ', 'Có xác nhận còn hiệu lực nhưng lượng còn lại nhỏ hơn lượng yêu cầu.'],
])
p('Lượng còn lại được xác định từ lượng NCC xác nhận trừ phần đã phân bổ theo các đề xuất liên quan. Xác nhận được xét theo đúng cặp NCC–nguyên liệu và phạm vi lần dự báo. Tồn kho NCC khai báo không thay thế xác nhận cung ứng.')
h('5.2. Điểm ưu tiên trong cùng nhóm', 2)
formula('Điểm giá = Giá dương thấp nhất trong danh sách / Giá NCC × 100\nĐiểm ưu tiên = Điểm giá × 30% + Điểm NCC × Độ đầy đủ KPI × 70%')
p('Độ đầy đủ KPI trong phép tính là tỷ lệ 0–1. Nếu chưa có điểm NCC, phần hiệu suất đóng góp 0 điểm; giao diện vẫn thể hiện chưa có KPI. Giá không dương nhận điểm giá bằng 0 theo quy tắc hiện tại.')
p('Ví dụ: điểm giá 80, điểm NCC 90 và độ đầy đủ KPI 65% thì điểm ưu tiên = 80 × 30% + 90 × 65% × 70% = 64,95 điểm.')
p('Thứ tự sắp xếp: nhóm xác nhận cung ứng → điểm ưu tiên giảm dần → giá tăng dần → số ngày giao dự kiến tăng dần → mã NCC tăng dần. Điểm ưu tiên được làm tròn hai chữ số trước khi so sánh. NCC có hiệu suất cao nhất chưa chắc đứng đầu nếu thuộc nhóm cung ứng có mức ưu tiên thấp hơn.')
h('6. Đề xuất nhập hàng và đơn mua')
bullets(['Lập đề xuất: kiểm tra nguyên liệu, NCC đang hoạt động, cấu hình cung ứng, đơn giá và xác nhận. Đề xuất mới ở trạng thái CHO_DUYET.', 'Nếu gắn với dự báo: tổng lượng đề xuất của từng nguyên liệu không được vượt lượng cần mua được tính lại tại thời điểm lập.', 'Ngoại lệ khi lập: cho phép NCC chưa xác nhận nếu người dùng chấp nhận và ghi lý do. Khi duyệt và sinh đơn, hệ thống vẫn kiểm tra xác nhận đủ còn hiệu lực.', 'Duyệt đề xuất: chuyển sang DA_DUYET; từ chối chuyển TU_CHOI và lưu lý do.', 'Sinh đơn: gom các dòng theo NCC, mỗi NCC một đơn; lưu giá dự kiến đã chụp tại đề xuất và chặn sinh đơn trùng.', 'Duyệt đơn mua: đơn mới CHUA_DUYET, được duyệt thành DA_DUYET mới nhận hàng. Hệ thống cũng hỗ trợ lập đơn mua trực tiếp.'])
h('7. Nhận hàng và nhập kho nhiều đợt')
p('Một đơn mua có thể được nhận nhiều lần. Mỗi lần nhận tạo một phiếu riêng, ghi ngày nhận, lượng giao, lượng đạt/không đạt kiểm định, lượng chấp nhận nhập kho, lý do và người xác nhận.')
formula('Lũy kế thực nhận mới = Lũy kế thực nhận cũ + Lượng chấp nhận đợt này\nTồn thực tế mới = Tồn thực tế cũ + Lượng chấp nhận nhập kho đã quy đổi đơn vị')
bullets(['Chỉ nhận đơn DA_DUYET còn mở; lượng giao và lượng nhận đợt mới không vượt phần còn chờ.', 'Mỗi lần gửi phải có đủ các dòng nguyên liệu của đơn; nhập 0 cho dòng không giao trong đợt.', 'Nếu chưa đủ và chưa chốt, đơn giữ DA_DUYET; phần còn thiếu tiếp tục là hàng đang về.', 'Nhận đủ tự chốt DA_NHAN_HANG. Có thể chốt sớm dù thiếu nhưng phải ghi lý do; phần thiếu không còn là hàng đang về.', 'Chỉ lượng chấp nhận nhập kho làm tăng tồn. Với danh mục đơn vị g, lượng mua/nhận kg được nhân 1.000 khi cộng kho.', 'Phiếu nhận, giao dịch kho, lũy kế thực nhận và điểm NCC được xử lý trong cùng giao dịch cơ sở dữ liệu.', 'Mã yêu cầu giúp chống ghi nhận trùng khi gửi lại cùng thao tác.'])
p('Ví dụ: đặt 100 kg, đợt 1 chấp nhận 60 kg và chưa chốt thì cộng kho 60 kg, còn 40 kg đang về. Đợt 2 chấp nhận 35 kg rồi chốt thiếu 5 kg thì tổng nhận là 95 kg; phần 5 kg không còn được tính đang về. Tỷ lệ giao đủ của dòng là 95%.')
p('Lưu ý khi trình diễn: hộp thoại hiện mặc định bật “Chốt nhận hàng của đơn”. Cần bỏ chọn nếu muốn tiếp tục nhận các đợt sau.')
h('8. Lịch sử nhập nguyên liệu và Excel')
p('Màn hình Mua hàng → Lịch sử nhập nguyên liệu hiển thị mỗi dòng là một phiếu nhận. Một đơn giao ba đợt có ba phiếu độc lập. Chi tiết phân biệt số đặt của cả đơn với số giao/nhận của riêng đợt.')
table(['Nội dung', 'Nhận hàng thật', 'Nhập lịch sử quá khứ'], [
    ['Nguồn', 'THUC_TE', 'LICH_SU'],
    ['Cộng tồn kho', 'Có, theo lượng chấp nhận', 'Không'],
    ['Giao dịch kho', 'Có, liên kết phiếu nhận', 'Không tạo mới'],
    ['Đơn mua thật', 'Gắn đơn mua hiện có', 'Không tạo đơn mua thật'],
    ['Tham gia KPI NCC', 'Có', 'Có'],
])
bullets(['Tìm/lọc theo phiếu, mã đơn, NCC, nguyên liệu và ngày nhận; xem lượng giao, chấp nhận, chất lượng, người xác nhận, lý do và tồn trước/sau nếu có giao dịch kho.', 'Tổng số lượng được thể hiện riêng từng đơn vị đo. Tồn trước/sau lấy từ giao dịch liên kết, không suy ngược từ tồn hiện tại.', 'Nhập Excel lịch sử: tải mẫu → xem trước → sửa lỗi nếu có → xác nhận nhập. Hệ thống kiểm tra trùng và tính hợp lệ trước khi lưu cả file trong một giao dịch.', 'Lịch sử không có kiểm định được phép để trống cả số đạt và không đạt; nếu có nhập thì phải đủ hai số và hợp lệ.', 'Xuất Excel theo bộ lọc trên toàn bộ dữ liệu phù hợp. Báo cáo xuất có thông tin chi tiết, không mặc định là mẫu để nhập ngược.', 'Các nút xem, nhập, xuất, tính điểm và duyệt phụ thuộc quyền được cấp cho tài khoản.'])
h('9. Xuất nguyên liệu cho sản xuất')
table(['Thao tác', 'Ảnh hưởng tồn', 'Kiểm soát'], [
    ['Giữ theo kế hoạch/BOM', 'Tăng book; tồn thực tế chưa đổi; khả dụng giảm.', 'Kế hoạch chờ sản xuất, đủ khả dụng tất cả nguyên liệu, không giữ lặp.'],
    ['Xuất thực tế', 'Giảm tồn thực tế và book cùng lượng thực xuất.', 'Cho xuất nhiều đợt; không vượt giữ còn lại hoặc tồn thực tế; chống yêu cầu lặp.'],
    ['Hủy phần giữ', 'Giảm book phần chưa xuất; tồn thực tế không đổi.', 'Giữ lịch sử phần đã xuất; không giải phóng hai lần.'],
])
p('Các thao tác được lưu vào sổ giao dịch kho, gồm tồn trước/sau, giữ trước/sau, tham chiếu kế hoạch hoặc đơn mua, người thực hiện và lý do. Việc trừ nguyên liệu được thực hiện qua thao tác xuất kho theo kế hoạch; luồng này không tự trừ kho chỉ vì có đơn bán hàng.')
h('10. Các điểm cần nêu rõ khi báo cáo')
bullets(['Phân biệt điểm hiệu suất NCC với điểm ưu tiên mua: điểm ưu tiên còn xét giá và độ đầy đủ KPI, đồng thời chịu thứ tự nhóm xác nhận cung ứng.', 'Phân biệt lượng giao, lượng đạt kiểm định và lượng chấp nhận nhập kho; ba giá trị có thể khác nhau.', 'Một đơn nhiều lần nhận chỉ là một mẫu đơn khi tính KPI, nhưng có nhiều phiếu trong lịch sử.', 'Chốt thiếu làm dừng tính phần thiếu là hàng đang về; các lần tính nhu cầu tiếp theo sẽ dùng tình trạng tồn và cam kết mới.', 'Đơn đang giao dở có thể làm giảm KPI giao đủ; các KPI không cùng điều kiện chọn mẫu.', 'Lượng mua bị giới hạn bởi tồn tối đa; vì vậy cần mua có thể nhỏ hơn lượng thiếu.', 'Công thức sức chứa hiện dùng tồn khả dụng. Hàng đang về chưa xét thời điểm giao so với kỳ nhu cầu; đây là giới hạn cần cân nhắc nếu mở rộng.', 'Một số tài liệu cũ mô tả nhận một lần hoặc điểm chất lượng từ cấu hình. Nội dung báo cáo này ưu tiên logic trong mã nguồn hiện tại.'])
h('11. Gợi ý kịch bản trình bày trực tiếp')
for text in [
    'Chọn một lần dự báo, giải thích số sản phẩm và BOM tạo ra nhu cầu nguyên liệu.',
    'Chọn một nguyên liệu, đối chiếu nhu cầu, tồn khả dụng, tồn an toàn, hàng đang về và lượng cần mua.',
    'Mở gợi ý NCC, giải thích nhóm xác nhận, điểm giá, điểm hiệu suất và độ đầy đủ KPI.',
    'Lập đề xuất, duyệt và tạo đơn mua; giải thích mỗi NCC tạo một đơn.',
    'Duyệt đơn, nhận đợt 1 và bỏ chọn chốt; kiểm tra tồn tăng và phần còn chờ.',
    'Nhận đợt 2, chốt đơn; mở lịch sử để thấy hai phiếu và xem điểm NCC cập nhật.',
    'Giới thiệu nhập lịch sử Excel và nhấn mạnh thao tác này không cộng tồn; sau đó trình bày giữ/xuất nguyên liệu theo kế hoạch.'
]:
    p(text, 'List Number')
h('Phụ lục. Các tệp mã nguồn đối chiếu')
p('Đường dẫn tương đối tính từ thư mục KLTN:')
for text in [
    'backend/src/services/nhu_cau_nguyen_lieu_service.py — tính thiếu và lượng cần mua.',
    'backend/src/repositories/nhu_cau_nguyen_lieu_repository.py — tồn mới nhất và hàng đang về.',
    'backend/src/services/quy_doi_bom_service.py — quy đổi sản phẩm sang nguyên liệu.',
    'backend/src/services/delivery_kpi_service.py — tổng hợp KPI từ phiếu và đơn.',
    'backend/src/services/supplier_scoring.py — trọng số và điểm NCC.',
    'backend/src/services/goi_y_nha_cung_cap_service.py; supplier_ranking_explanation.py — gợi ý và xếp hạng.',
    'backend/src/services/supply_confirmation_service.py — xác nhận và lượng cung ứng còn lại.',
    'backend/src/services/de_xuat_nhap_hang_service.py; don_mua_service.py — đề xuất, đơn mua và duyệt.',
    'backend/src/services/delivery_service.py — nhận hàng nhiều đợt và cộng kho.',
    'backend/src/services/delivery_history_service.py; delivery_excel_service.py — lịch sử và Excel.',
    'backend/src/services/stock_production_service.py — giữ, xuất và hủy giữ.',
    'frontend/src/pages/don-mua/NhanHangDialog.tsx — thao tác nhận và tùy chọn chốt đơn.'
]:
    p(text, 'List Bullet')

footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run('KLTN • Mô tả nghiệp vụ hiện tại | Trang ')
field = OxmlElement('w:fldSimple')
field.set(qn('w:instr'), 'PAGE')
footer._p.append(field)
for run in footer.runs:
    run.font.size = Pt(10)
doc.core_properties.title = 'Mô tả chức năng mua hàng, tồn kho và đánh giá nhà cung cấp'
doc.core_properties.subject = 'Báo cáo chức năng hiện tại của dự án KLTN'
doc.core_properties.language = 'vi-VN'
OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print(OUT)
