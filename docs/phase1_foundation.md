# Giai đoạn 1 – Foundation & Application Factory

## Mục tiêu

Tạo một Flask application mới, sạch, độc lập với project cũ. Chưa triển khai nghiệp vụ và chưa tạo bảng database ở giai đoạn này.

## Tư duy thiết kế

- `run.py`: entry point để chạy chương trình.
- `app/__init__.py`: Application Factory, khởi tạo Flask và lắp các thành phần.
- `app/config.py`: cấu hình tập trung.
- `app/extensions.py`: khai báo extension object dùng chung.
- `app/controllers/`: các Blueprint, mỗi nhóm URL/nghiệp vụ có module riêng.
- `app/models/`: nơi định nghĩa SQLAlchemy Model ở Giai đoạn 2.
- `app/dao/`: nơi đặt truy vấn dữ liệu ở giai đoạn DAO.
- `app/services/`: nơi triển khai quy tắc nghiệp vụ.
- `tests/`: kiểm thử nền tảng.
- `docs/business_scope.md`: baseline phạm vi và quy tắc được bảo toàn từ README gốc.

## Vì sao chưa tạo Model và database?

Model phải được thiết kế sau khi đối chiếu đầy đủ schema, quan hệ, khóa ngoại, ràng buộc và 4 UC trọng tâm. Nếu tạo bảng ngay trong Giai đoạn 1, ta sẽ trộn lẫn hai nhiệm vụ: khởi tạo Flask và thiết kế dữ liệu. Giai đoạn 1 chỉ chứng minh app factory, cấu hình và Blueprint hoạt động.

## Cài đặt trên Windows PowerShell

```powershell
# Mo PowerShell tai thu muc project
python -c "import sys; print(sys.executable)"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python run.py
```

Nếu PowerShell chặn việc kích hoạt môi trường ảo:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Trong VS Code, chọn Python Interpreter tại `.venv\Scripts\python.exe`.

Mở `http://127.0.0.1:5000`; kiểm tra `http://127.0.0.1:5000/health`.

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
```

## Điều kiện hoàn thành Giai đoạn 1

- Flask app được tạo qua `create_app()`.
- Config được tách khỏi entry point.
- SQLAlchemy, Flask-Migrate, Flask-Login và CSRF extension được khai báo và khởi tạo.
- Các Blueprint nghiệp vụ được đăng ký.
- Trang `/` và endpoint `/health` phản hồi thành công.
- Không có `legacy_app.py`, `legacy_adapter.py` hoặc truy vấn `sqlite3` cũ trong kiến trúc mới.
- Chưa tạo schema/database cho đến Giai đoạn 2.
