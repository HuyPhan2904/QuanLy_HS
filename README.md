# Hệ thống quản lý học sinh – Flask (kiến trúc xây dựng mới)

Project mới được xây dựng lại từ đầu về mặt kiến trúc, nhưng giữ phạm vi nghiệp vụ và quy tắc trong project gốc. Không sao chép `legacy_app.py` hoặc adapter cũ vào kiến trúc đích.

## Phạm vi nghiệp vụ

- Toàn bộ UC01–UC17 vẫn thuộc phạm vi.
- Triển khai sâu: UC04 (lập danh sách lớp), UC06 (bảng điểm), UC08 (báo cáo tổng kết môn học), UC10 (quản lý/áp dụng môn học).
- Các UC còn lại triển khai ở mức cơ bản, đúng luồng hoạt động được mô tả trong source.
- Baseline nghiệp vụ và các điểm còn chờ xác nhận: `docs/business_scope.md`.

## Trạng thái hiện tại

**Giai đoạn 1 – Foundation & Application Factory.** Đây là bộ khung Flask sạch. Nghiệp vụ, SQLAlchemy Models và schema sẽ được triển khai ở các giai đoạn tiếp theo.

## Công nghệ

- Python 3.10+
- Flask 3.x
- Flask-SQLAlchemy
- Flask-Migrate / Alembic
- Flask-Login
- Flask-WTF (CSRF protection)
- SQLite
- openpyxl (dùng ở chức năng xuất Excel)

## Cài đặt trên Windows

```powershell
python -c "import sys; print(sys.executable)"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python run.py
```

Truy cập `http://127.0.0.1:5000` và `http://127.0.0.1:5000/health`.

Chọn đúng interpreter `.venv\Scripts\python.exe` trong VS Code. Không dùng `pip` của một Python rồi chạy bằng một Python khác.

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
```

## Lộ trình

1. Foundation & Application Factory – đang hoàn thiện.
2. SQLAlchemy Models, quan hệ và migration.
3. DAO – truy vấn dữ liệu.
4. Authentication và phân quyền.
5. Services – nghiệp vụ.
6. Controllers – kết nối route với service.
7. Giao diện – tái sử dụng và kết nối template có sẵn.
8. Reports và Excel.
9. Tích hợp, kiểm thử UC04/UC06/UC08/UC10 và đóng gói cuối cùng.
