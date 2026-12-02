# Kết quả kiểm thử thực tế

Nguồn: project trong QuanLy_HS.rar, đã sửa trên bản sao độc lập. Database gốc không bị thay đổi. Không push GitHub.

| Hạng mục | Kết quả |
|---|---|
| Python compileall (app, tests, migrations) | PASS |
| JavaScript node --check | PASS (3 file) |
| Jinja2 parse | PASS (29 template) |
| Nghiệp vụ/validation/ORM/template, chạy với SQLAlchemy/SQLite thật và adapter cục bộ cho các thư viện Flask còn thiếu | 85 passed, 11 deselected |
| Alembic Operations trực tiếp trên chính các revision gốc và mới | 5/5 kịch bản PASS |
| Kiểm tra revision graph | 1 HEAD: 20261202_uml_complete |

Kết quả terminal của đợt chạy cuối:

```
85 passed, 11 deselected in 1.65s
HEAD: ['20261202_uml_complete']
PASS: empty
PASS: populated
PASS: ambiguous
PASS: existing_unified
PASS: mismatch_rollback
Jinja2 parse: 29
```

Năm kịch bản migration chạy trên SQLite in-memory: khởi tạo trống, dữ liệu cũ có điểm/quan hệ, nhiều năm học thiếu ánh xạ (chặn rồi áp dụng ánh xạ hợp lệ), database đã ở revision unified, quy định mâu thuẫn (chặn/rollback rồi kiểm tra lại). Kiểm tra bảo toàn điểm 8.25, lịch sử điểm, hash mật khẩu, mã và quan hệ bản ghi, khóa ngoại, vai trò và quy định mẫu. Script tái lập: `python tests/check_migrations_direct.py`.

## Chưa xác nhận

Môi trường hiện tại không có Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Migrate và Werkzeug. Không thể chạy toàn bộ pytest bằng ứng dụng Flask thật. 85 test trên là phạm vi chọn lọc qua adapter cục bộ (không bàn giao adapter giả Flask); không tính test HTTP chưa chạy là PASS. Chưa xác nhận HTTP, CSRF/login thực, export Excel qua HTTP, biểu đồ trên trình duyệt, toàn bộ lệnh Flask-Migrate CLI hay database thực tế của nhóm. File school.db trong RAR gốc có 0 byte. Cần chạy các lệnh trong README/TESTING.md trên môi trường ảo của nhóm và trên bản sao database trước khi dùng chính thức.
