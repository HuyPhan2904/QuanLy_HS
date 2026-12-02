# QuanLy_HS — bản thống nhất UML và đặc tả

Ứng dụng Flask quản lý học sinh, dùng Application Factory, Blueprint, Controller – Service – DAO – Model, SQLite, Flask-Migrate/Alembic, Jinja2, JavaScript thuần và Chart.js. Bản này chỉnh sửa từ `QuanLy_HS.rar` đã gửi, không phải patch ghi đè từng phần.

## Cài đặt và chạy (PowerShell)

Giải nén vào thư mục mới; không xóa thư mục project hay database cũ. ZIP không chứa `.git`, `.env`, `.venv` hoặc database cá nhân. Nếu cập nhật repository đang làm việc, tạo nhánh riêng, sao lưu rồi chép các file mới và xóa chính xác các file trong `REMOVED_FILES.txt` (không xóa migration cũ). Không commit dữ liệu cá nhân.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
Copy-Item .env.example .env
```

Mở `.env` và điền `FLASK_SECRET_KEY` bằng khóa ngẫu nhiên, lấy từ lệnh sau. Giữ khóa riêng tư; không commit `.env`.

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Với database mới, giữ `DATABASE_URL=sqlite:///school.db`. Chạy:

```powershell
.\.venv\Scripts\python.exe -m flask --app run.py db heads
.\.venv\Scripts\python.exe -m flask --app run.py db upgrade
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe -m pytest -v --tb=short
.\.venv\Scripts\python.exe run.py
```

HEAD mong đợi: `20261202_uml_complete`. Seed chỉ tạo danh mục khối/vai trò tối thiểu và yêu cầu tạo ADMIN nếu chưa có, không tự tạo tài khoản mặc định/học sinh mẫu. Mở `http://127.0.0.1:5000/login`. ADMIN thiết lập năm học, học kỳ, môn áp dụng, tài khoản, phân công; GIAO_VU tiếp nhận, phân lớp, chuyển lớp; GIAO_VIEN nhập và xuất điểm.

## Database đã có dữ liệu

File `instance/school.db` trong RAR đầu vào có kích thước 0 byte, nên không có database thực tế để xác nhận. Nếu nhóm có database khác đã sử dụng, dừng ứng dụng, sao lưu an toàn và thử trên bản sao. Đặt DATABASE_URL trỏ vào bản sao (đường dẫn tuyệt đối hoặc tương đối theo instance của Flask), chạy `db current`, `db heads`, `db upgrade`. Không dùng `db.create_all()` để thay migration, không stamp giả revision. Giữ nguyên tất cả 6 migration trước; revision mới hợp nhất cấu trúc quy định, bổ sung kết quả môn học, người nhập điểm và biên nhận lưu. Nếu chuyển từ legacy nhiều năm học, biến `KHOI_MON_HOC_YEAR_MAP` có thể cần ánh xạ JSON khóa `ma_khoi:ma_mon` tới danh sách mã năm học đã xác minh; ví dụ định dạng `{"1:1":[1]}` chỉ là minh họa. Đọc lỗi migration và đối chiếu dữ liệu thực, không gán bừa. Nếu quy định legacy và lịch sử không khớp, migration dừng để kiểm tra. Không downgrade phá dữ liệu; phục hồi bản sao nếu cần. Không nâng cấp database chung khi chưa kiểm thử thành công trên bản sao.

## Tài liệu

- `docs/DOI_CHIEU_UML.md`: đối chiếu yêu cầu và giới hạn.
- `TESTING.md`: lệnh kiểm thử.
- `TEST_RESULT.md`: kết quả đã thực hiện và chưa xác nhận.
- `REMOVED_FILES.txt`: danh sách file thừa đã bỏ; `MANIFEST.txt`: nội dung bản bàn giao.

Không tuyên bố đạt 100% theo nghĩa tuyệt đối: UC06 Sequence Diagram chưa được cung cấp (có đặc tả UC06); SD10.2 có ghi xóa liên kết trong khi BR-11 yêu cầu ngừng áp dụng. Ưu tiên BR-11 để bảo toàn lịch sử. Cần chạy Flask thật, kiểm thử trên trình duyệt và xác nhận các quyết định nghiệp vụ bổ sung trước khi bàn giao đồ án.
