# Người 2 – Điểm số và báo cáo

Bản cập nhật này triển khai ở mức cơ bản UC06, UC07, UC08 và UC17 dựa trên các Model có trong dự án.

## Các chức năng

- UC06: Chọn phân công lớp/môn và học kỳ; tải danh sách học sinh; thêm cột 15P/1T/THI; nhập điểm; lưu nháp; lưu chính thức; ghi lịch sử khi tạo/sửa điểm.
- UC07: Xuất bảng điểm hiện tại ra Excel (`.xlsx`).
- UC08: Báo cáo sĩ số, số học sinh đủ/thiếu điểm, đạt/chưa đạt và điểm trung bình có trọng số.
- UC17: ADMIN khóa bảng điểm đã chính thức và đủ điểm hoặc mở khóa.

## Cài đặt / cập nhật

1. Sao lưu thư mục dự án hiện tại.
2. Giải nén ZIP cập nhật vào đúng thư mục gốc `QuanLy_HS`, cho phép ghi đè các file cùng tên.
3. Không ghi đè `.env`, `instance/school.db` hoặc thư mục `.venv`.
4. Chạy:

```powershell
.\.venv\Scripts\python.exe -m compileall app
.\.venv\Scripts\python.exe run.py
```

5. Mở `http://127.0.0.1:5000/login` để đăng nhập.

## Tài khoản

Đăng nhập dùng bảng `nguoi_dung` hiện có. `mat_khau_hash` phải được tạo bằng Werkzeug `generate_password_hash`, không lưu mật khẩu dạng chữ thường. Tài khoản có `vai_tro` là `GIAO_VIEN` dùng UC06/UC07/UC08 theo phân công; tài khoản `ADMIN` được xem báo cáo và dùng UC17.

Nếu dự án đã có chức năng tạo tài khoản ở UC14, hãy dùng chức năng đó để tạo tài khoản. Nếu chưa có, có thể tạo người dùng qua Flask shell:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py shell
```

```python
from werkzeug.security import generate_password_hash
from app.extensions import db
from app.models import NguoiDung
u = NguoiDung(ten_dang_nhap='admin', mat_khau_hash=generate_password_hash('Admin@123'), ho_ten='Quan tri vien', vai_tro='ADMIN')
db.session.add(u)
db.session.commit()
```

Đổi mật khẩu mẫu ngay sau khi thử nghiệm. Không tạo trùng `ten_dang_nhap`.

## Lưu ý cần biết

- Không tạo bảng mới và không sửa cấu trúc Database trong bản này.
- Quy tắc điểm: 0–10, tối đa 2 chữ số thập phân; cột 15P tối đa 5 (hệ số 1), 1T tối đa 3 (hệ số 2), THI tối đa 1 (hệ số 3).
- Lưu nháp cho phép còn ô trống. Lưu chính thức yêu cầu tất cả học sinh có điểm ở mọi cột.
- Lưu chính thức không tự khóa bảng điểm.
- Điểm trung bình tính theo trọng số các cột hiện có, chỉ tính khi đủ điểm, làm tròn 1 chữ số thập phân. Báo cáo tạm xem đạt khi trung bình >= 5.0.
- Không có chức năng xóa cột đã có điểm; không xóa bản ghi điểm vì lịch sử đang tham chiếu đến `ma_diem`.
- Model `BangDiem` hiện chỉ có thời điểm cập nhật trạng thái, chưa có cột lưu mã ADMIN khóa/mở khóa. Vì vậy UC17 lưu thời gian nhưng chưa lưu được mã người thực hiện vào Database. Muốn lưu người thao tác lâu dài cần bổ sung cột hoặc bảng nhật ký và tạo migration sau khi nhóm thống nhất ERD.
- Bản code đã được kiểm tra cú pháp Python; cần chạy thử trên bản Database thực tế để xác nhận dữ liệu phân công, học kỳ và bảng `khoi_mon_hoc` đã có đầy đủ.
- Chức năng đăng nhập được nối với Flask-Login; nó giả định mật khẩu trong `mat_khau_hash` dùng Werkzeug hash. Nếu hệ thống của nhóm đang dùng thuật toán hash khác, cần điều chỉnh phần kiểm tra trong `auth_controller.py` cho khớp.
