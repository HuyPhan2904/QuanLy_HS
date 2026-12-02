# Test UC06, UC07, UC08, UC17

## Các tình huống được kiểm thử

- **UC06:** thêm cột; nhập/sửa điểm; lưu lịch sử; điểm trống; điểm sai định dạng, nhỏ hơn 0, lớn hơn 10, quá 2 chữ số thập phân; học sinh/cột điểm không thuộc bảng; gửi trùng ô; sai giáo viên; bảng điểm đã khóa; lưu chính thức nhưng thiếu điểm; rollback khi dữ liệu có lỗi.
- **UC07:** tải file Excel và kiểm tra số dòng thực tế với sĩ số 38 và 42; sai quyền giáo viên; bảng điểm chưa tồn tại.
- **UC08:** tính đạt/chưa đạt/tỉ lệ; sĩ số tại ngày báo cáo; học kỳ đã kết thúc/chưa kết thúc/chưa bắt đầu; thiếu điểm; chưa có bảng điểm; không có lớp áp dụng môn; sĩ số 0; bộ lọc sai.
- **UC17:** khóa/mở khóa; bảng điểm chưa chính thức; thiếu cơ cấu cột; thiếu điểm; lớp không có học sinh; khóa hai lần/mở khi chưa khóa; lưu người thao tác và thời điểm.
- **API:** chưa đăng nhập, sai vai trò, thiếu tham số, trạng thái khóa không phải Boolean, URL không tồn tại.

## An toàn dữ liệu

Mỗi test dùng SQLite in-memory do fixture tạo ra. Không đọc/ghi `instance/school.db` và không cần chạy server Flask.

## Cách chạy trên PowerShell

Mở PowerShell tại thư mục gốc `QuanLy_HS`, sau đó cài công cụ test:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
```

Chạy toàn bộ:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Chạy từng nhóm:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_uc06.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_uc07.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_uc08.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_uc17.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_routes.py -v
```

## Một lỗi đã phát hiện trong mã hiện tại

`app/services/grade_validation.py` định nghĩa `validate_grade_columns()` hai lần. Python chỉ giữ định nghĩa thứ hai, hiện cho phép 0 cột 15P hoặc 0 cột 1T. Hai test phát hiện trường hợp này được đánh dấu `XFAIL` để báo lỗi đã biết mà không làm toàn bộ bộ test chuyển sang trạng thái thất bại. Sau khi sửa hàm, hãy bỏ decorator `@pytest.mark.xfail` của test đó để bắt buộc kiểm thử.

Lưu ý: bộ test được viết theo schema và code có trong ZIP bạn gửi. Chưa có kết quả chạy thực tế trên môi trường `.venv` của máy bạn.
