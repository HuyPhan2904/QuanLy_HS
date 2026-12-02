# Đối chiếu thiết kế và mã nguồn

Cơ sở: đề bài Đề tài 4 Quản lý học sinh; Use Case Diagram; Class Diagram (18 lớp, 27 liên kết); Enumeration; đặc tả UC04/06/08/10 và BR-01–12; Sequence UC03, UC04, UC08 và UC10 tổng quát + 4 nghiệp vụ. Áp dụng quy ước lập trình chung đã cung cấp: Application Factory, Blueprint, phân tầng, snake_case, PascalCase, dùng chung db, migration, kiểm tra quyền server, commit/rollback, pytest. Project ai2401saleapp là tham chiếu tư duy lập trình trực tiếp, không sao chép kiến trúc cũ trái quy ước nhóm.

## Lớp nghiệp vụ

| Lớp UML | Nơi khai báo / triển khai |
|---|---|
| NamHoc | models/nam_hoc.py, ngày bắt đầu/kết thúc, học kỳ |
| KhoiLop, Lop, PhanLop | models/lop.py, sĩ số dẫn xuất, lịch sử hiệu lực |
| HocSinh | models/hoc_sinh.py, trạng thái, giới tính, kiểm tra tuổi |
| ThongTinTiepNhan | models/thong_tin_tiep_nhan.py, liên kết học sinh/năm/khối |
| KetQuaMonHoc | models/ket_qua_mon_hoc.py, khóa riêng, liên kết bảng điểm/học sinh, thuộc tính trung bình/đạt dẫn xuất từ điểm |
| BangDiem | models/bang_diem.py, trạng thái, thao tác khóa/mở, người thực hiện |
| PhanCongGiangDay | models/phan_cong_giang_day.py, lớp, giáo viên, học kỳ, áp dụng môn |
| NguoiDung, VaiTro | models/user.py, quan hệ N-N, mật khẩu hash |
| QuyDinh | models/quy_dinh.py, một nguồn lịch sử hiệu lực |
| HocKy | models/hoc_ky.py, số học kỳ và mốc ngày |
| Diem | models/diem.py, điểm, người nhập, kiểm tra giá trị |
| CotDiem | models/cot_diem.py, loại/lần/hệ số |
| KhoiMonHoc, MonHoc | models/subject.py, áp dụng theo năm, trạng thái, tên chuẩn hóa |
| KetQuaNamHoc | models/ket_qua_nam_hoc.py, duy nhất học sinh/năm |

Các phương thức miền được khai báo tại model; Service điều phối quyền, dữ liệu và giao dịch. Duy trì tên cột snake_case đã thống nhất thay vì đổi tên vật lý sang camelCase. Bội số nghiệp vụ như 2 học kỳ, lớp tối thiểu mỗi khối, 1 phân lớp hiệu lực tại một thời điểm, đủ cơ cấu cột được kiểm tra qua Service và ràng buộc phù hợp trong DB. Có các thực thể kỹ thuật phục vụ audit/phiên bản/biên nhận không có trong sơ đồ lớp nghiệp vụ. Với dữ liệu legacy thiếu người nhập hay thông tin tiếp nhận, không tự bịa giá trị; cần đối chiếu.

## Kiểu liệt kê

`models/enums.py` tập trung 10 kiểu: TrangThaiHocSinh, GioiTinh, LoaiTiepNhan, PhuongThucTuyenSinh, KetQuaLenLop, KetQuaRenLuyen, TrangThaiApDung, LoaiDanhGia, TrangThaiBangDiem, TrangThaiTaiKhoan. Mã lưu cũ được ánh xạ để tránh phá dữ liệu: loại tiếp nhận 1/2; LoaiDanhGia 15_PHUT/MOT_TIET/DIEM_THI tương ứng 15P/1T/THI; DANG_MO/DA_KHOA tương ứng MO/KHOA. Tên `15_PHUT` được truy cập qua Enum bằng khóa chuỗi vì không phải identifier hợp lệ của Python.

## Đặc tả và Sequence

| Yêu cầu | Cách thực hiện |
|---|---|
| UC03 | Xem trước hồ sơ, xác nhận/hủy, kiểm tra lại, lưu atomic, yêu cầu kết quả năm trước đã được xác nhận khi chuyển trường |
| UC04 | Lọc năm/khối, ngày hiệu lực, đề xuất, chọn phần đã xếp, phiên bản và mã yêu cầu, kiểm tra lại sĩ số/điều kiện, lưu atomic, xem danh sách và tra cứu kết quả sau mất kết nối |
| UC06 | Bốn bộ lọc, bảng điểm theo phân công, draft, cột/điểm lưu đồng thời, phiên bản và roster, kiểm tra quyền, hiển thị điểm TB/đạt, xác nhận đối chiếu điểm cũ; biên nhận lưu |
| UC08 | Mốc báo cáo theo học kỳ, sĩ số theo lịch sử, số đạt/số thiếu, tỷ lệ chỉ khi đủ dữ liệu, Chart.js, chính thức/tạm thời |
| UC10 | Tổng quát và bốn nghiệp vụ thêm/gỡ/đổi tên/tìm kiếm; preview/xác nhận, phạm vi năm học, phiên bản, phụ thuộc và ngừng áp dụng |
| UC01/02/05/07/09/11–17 | Đăng nhập/đăng xuất, chuyển lớp, Excel, quy định, hồ sơ, lớp, tài khoản, phân quyền, phân công và khóa điểm |

BR-01–04: kiểm tra tuổi/quy định theo mốc, sĩ số, lịch sử, năm/học kỳ; BR-05–07: 1–5 cột 15P, 1–3 cột 1T, 1 THI, điểm mới 0–10 tối đa một chữ số thập phân, trung bình khi đủ điểm, ROUND_HALF_UP, hệ số 1–2–3, trung bình cả năm theo hai học kỳ; BR-08–10: khóa bảng đủ điểm, lịch sử, đối chiếu chuyển lớp, báo cáo theo ngày; BR-11–12: tên môn chuẩn hóa, duy nhất áp dụng, ngừng thay vì xóa, khóa/constraint và giao dịch. Cần xác nhận các tình huống cạnh biên bằng HTTP và trình duyệt thật.

## Quyết định triển khai và giới hạn không được che giấu

- Không có Sequence UC06 trong tám sơ đồ gửi; UC06 dựa trên đặc tả. SD10.2 ghi xóa liên kết, BR-11 ghi ngừng áp dụng; mã chọn ngừng áp dụng. Các thông điệp UC10 bổ sung mã năm học theo đặc tả.
- QuyDinh dùng DateTime để giữ nhiều lần thay đổi trong ngày, khác kiểu LocalDate của sơ đồ. Duy trì mã vật lý legacy và thêm thuộc tính miền ánh xạ. Các phiên bản, audit, biên nhận là phần bổ sung kỹ thuật. BangDiem giữ trạng thái lưu và trạng thái khóa riêng. Điểm trung bình không lưu trùng; tính trực tiếp từ điểm nguồn qua lớp KetQuaMonHoc.
- Phân lớp theo ngày (ngày kết thúc bao gồm ngày đó); không thực hiện hai lần chuyển trong cùng ngày. Phân công theo học kỳ. Điểm cũ lớp trước chỉ dùng để đối chiếu, giáo viên xác nhận trước khi nhập ở lớp mới, không tự ghi đè hoặc tự cộng.
- Điểm đã lưu không bị xóa bằng ô trống; yêu cầu sửa điểm rõ ràng. Điểm mới một chữ số thập phân, lịch sử hai chữ số được giữ và cần kiểm tra trước khi xác nhận chính thức. Dữ liệu lịch sử đã mất không thể tái tạo bằng migration.
- Điểm TB các môn theo học kỳ dùng trung bình cộng khi đủ dữ liệu; điều kiện lên lớp giản lược của project: TB năm từ 5 và rèn luyện từ Đạt, cần nhóm/giảng viên xác nhận. Không coi đây là quy định pháp luật hiện hành. Quyền ADMIN không tự bao gồm quyền của giáo viên/giáo vụ; có thể gán nhiều vai trò.
- Chưa chạy toàn bộ Flask/HTTP/Chart.js trên trình duyệt thật. Không cam kết tương ứng tuyệt đối mọi chi tiết UML vật lý hay mọi nhánh lỗi chỉ từ kiểm thử độc lập. Đọc TEST_RESULT.md.
