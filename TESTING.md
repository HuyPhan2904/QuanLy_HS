# Kiểm thử

Cài `requirements-test.txt`, chạy `python -m pytest -v --tb=short` trong môi trường ảo. Fixture dùng database SQLite riêng để không đụng dữ liệu thật. Các test bao phủ validation, UC04, UC06/07/08/10/17, phân quyền, model, template, luồng xem trước UC03, idempotency và migration. Không đổi kỳ vọng chỉ để test PASS; cập nhật các test theo hợp đồng nghiệp vụ mới (một chữ số thập phân, POST logout, lưu bản nháp nguyên tử, vai trò nhiều–nhiều).

Kiểm tra bổ sung: `python tests/check_migrations_direct.py` chạy 5 tình huống migration bằng Alembic Operations và SQLite in-memory. Lệnh này không chạy ứng dụng Flask.

Chạy riêng: `python -m pytest tests/test_uml_contract.py -v`, `python -m pytest tests/test_integration_sync.py -v`, `python -m pytest tests/test_migration_sync.py -v`. Xem TEST_RESULT.md để phân biệt kiểm thử đã thực thi và phần cần xác nhận. Khi kiểm thử giao diện, thực hiện lần lượt ADMIN thiết lập danh mục, GIAO_VU tiếp nhận/phân lớp/chuyển lớp, GIAO_VIEN nhập điểm/đối chiếu điểm/xuất Excel, ADMIN xem Chart.js/khóa/mở khóa và thay đổi quy định. Kiểm tra cả quyền sai, dữ liệu trống/sai, hủy, phiên bản cũ, yêu cầu trùng và mất kết nối.
