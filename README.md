# Hệ thống quản lý học sinh

Đây là đồ án xây dựng hệ thống quản lý học sinh dành cho trường trung học phổ thông. Hệ thống hỗ trợ nhà trường quản lý hồ sơ học sinh, lớp học, môn học, điểm số và thống kê kết quả học tập theo từng năm học, học kỳ.

Mục tiêu của đề tài là giảm bớt các công việc quản lý thủ công, hạn chế sai sót khi xử lý dữ liệu và vận dụng kiến thức phân tích, thiết kế hệ thống vào xây dựng một ứng dụng web thực tế.

## 1. Chức năng chính

Hệ thống phân quyền theo ba nhóm người dùng:

| Vai trò | Chức năng |
| --- | --- |
| Nhân viên nhà trường (`GIAO_VU`) | Tiếp nhận, tra cứu và cập nhật hồ sơ học sinh; quản lý lớp; lập danh sách lớp; chuyển lớp. |
| Giáo viên (`GIAO_VIEN`) | Nhập và cập nhật điểm theo phân công; lưu tạm, lưu chính thức bảng điểm; xuất bảng điểm năm học ra Excel. |
| Quản trị viên (`ADMIN`) | Thiết lập năm học, học kỳ; quản lý môn học, tài khoản, vai trò và trạng thái tài khoản; đổi mật khẩu tài khoản; phân công giảng dạy; thay đổi quy định; xem báo cáo tổng kết môn học và khóa/mở khóa bảng điểm. |

Tất cả người dùng đều có thể đăng nhập và đăng xuất. Một tài khoản có thể được cấp nhiều vai trò.

### Một số xử lý nghiệp vụ

- Kiểm tra độ tuổi khi tiếp nhận học sinh và sĩ số khi phân lớp, chuyển lớp theo quy định đang áp dụng.
- Xem trước phương án phân lớp và xác nhận trước khi lưu; lưu lại lịch sử phân lớp.
- Quản lý môn học theo khối và năm học, hạn chế dữ liệu trùng lặp và kiểm tra dữ liệu liên quan trước khi ngừng áp dụng môn học.
- Kiểm tra quyền giảng dạy, giá trị điểm từ 0 đến 10 và trạng thái bảng điểm khi lưu.
- Tính điểm trung bình và thống kê tỷ lệ đạt khi đủ dữ liệu; trình bày báo cáo dưới dạng bảng và biểu đồ.
- Lưu mật khẩu dưới dạng hash, kiểm tra quyền ở phía server và bảo vệ các biểu mẫu bằng CSRF.

## 2. Công nghệ sử dụng

| Thành phần | Công nghệ |
| --- | --- |
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript, Jinja2 |
| Cơ sở dữ liệu | SQLite |
| ORM | SQLAlchemy, Flask-SQLAlchemy |
| Quản lý migration | Alembic, Flask-Migrate |
| Xác thực và biểu mẫu | Flask-Login, Flask-WTF, Werkzeug |
| Biểu đồ | Chart.js |
| Xuất Excel | openpyxl |
| Kiểm thử | pytest |

## 3. Cấu trúc project

```text
QuanLy_HS/
├── app/
│   ├── controllers/       # Tiếp nhận request và điều hướng
│   ├── dao/               # Truy vấn và thao tác cơ sở dữ liệu
│   ├── models/            # Các lớp thực thể và enumeration
│   ├── services/          # Xử lý nghiệp vụ và kiểm tra dữ liệu
│   ├── static/            # CSS, JavaScript
│   ├── templates/         # Giao diện HTML/Jinja2
│   ├── __init__.py        # Khởi tạo ứng dụng Flask
│   ├── config.py          # Cấu hình ứng dụng
│   └── extensions.py      # Các extension của Flask
├── migrations/            # Lịch sử thay đổi cấu trúc CSDL
├── tests/                 # Các bài kiểm thử
├── .env.example           # Mẫu cấu hình môi trường
├── requirements.txt      # Thư viện cần thiết
├── requirements-test.txt # Thư viện phục vụ kiểm thử
├── pytest.ini            # Cấu hình pytest
├── seed.py               # Khởi tạo dữ liệu tối thiểu
└── run.py                # Chạy ứng dụng
```

Project được tổ chức theo mô hình MVC kết hợp với Service và DAO để tách giao diện, xử lý nghiệp vụ và truy cập dữ liệu. Thư mục `instance/` được tạo khi ứng dụng khởi động và chứa cơ sở dữ liệu SQLite nếu sử dụng cấu hình mặc định.

## 4. Hướng dẫn cài đặt và chạy

### Yêu cầu

- Python 3.12 trở lên được khuyến nghị.
- Git (nếu tải mã nguồn bằng lệnh clone).
- Trình duyệt web. Cần kết nối Internet để tải Chart.js từ CDN khi sử dụng biểu đồ báo cáo.

Các lệnh dưới đây sử dụng PowerShell trên Windows, chạy tại thư mục chứa `run.py`.

### Bước 1. Tải project

```powershell
git clone https://github.com/HuyPhan2904/QuanLy_HS.git
cd QuanLy_HS
```

Hoặc tải ZIP từ GitHub, giải nén rồi mở thư mục project trong VS Code.

### Bước 2. Tạo môi trường ảo và cài thư viện

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Nếu PowerShell chặn kích hoạt môi trường ảo, có thể dùng trực tiếp `.\.venv\Scripts\python.exe` thay cho `python` trong các lệnh tiếp theo (bao gồm lệnh cài thư viện).

### Bước 3. Thiết lập cấu hình

Sao chép file mẫu:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Mở file `.env`, dán chuỗi ngẫu nhiên vừa tạo vào `FLASK_SECRET_KEY`:

```dotenv
FLASK_SECRET_KEY=
FLASK_DEBUG=0
DATABASE_URL=sqlite:///school.db
```

Giá trị `FLASK_SECRET_KEY` không được để trống và phải có ít nhất 32 ký tự. Không đưa file `.env` hoặc khóa bí mật lên GitHub.

### Bước 4. Khởi tạo cơ sở dữ liệu

```powershell
python -m flask --app run.py db upgrade
python seed.py
```

Lệnh `db upgrade` tạo hoặc cập nhật cấu trúc cơ sở dữ liệu theo các migration có sẵn. File `seed.py` khởi tạo các vai trò, khối lớp 10, 11, 12 và yêu cầu tạo tài khoản quản trị viên nếu chưa có.

Khi được yêu cầu, nhập tên đăng nhập, mật khẩu mới (ít nhất 8 ký tự) và xác nhận mật khẩu. Không có mật khẩu quản trị mặc định được tạo sẵn bởi script này.

Nếu dùng database đã có dữ liệu, nên sao lưu trước khi chạy migration và kiểm tra đúng `DATABASE_URL`. Không cần chạy `seed.py` mỗi lần mở ứng dụng.

### Bước 5. Khởi động ứng dụng

```powershell
python run.py
```

Mở trình duyệt và truy cập [http://127.0.0.1:5000](http://127.0.0.1:5000).

Đăng nhập bằng tài khoản đã tạo ở bước trên. Nhấn `Ctrl + C` trong Terminal để dừng ứng dụng.

## 5. Sử dụng hệ thống lần đầu

Sau khi đăng nhập bằng tài khoản quản trị viên:

1. Vào **Thiết lập năm học** để khai báo thời gian năm học và hai học kỳ.
2. Kiểm tra **Quy định** về độ tuổi tiếp nhận và sĩ số tối đa.
3. Vào **Môn học** để thêm hoặc áp dụng các môn cho từng khối lớp.
4. Vào **Tài khoản** để tạo tài khoản giáo viên, nhân viên nhà trường và cấp vai trò phù hợp.
5. Vào **Phân công** để phân công giáo viên theo lớp, môn và học kỳ.
6. Đăng nhập bằng tài khoản nhân viên nhà trường để tiếp nhận học sinh, lập danh sách lớp; sử dụng tài khoản giáo viên để nhập điểm.
7. Đăng nhập bằng tài khoản quản trị viên để xem báo cáo tổng kết và thực hiện khóa/mở khóa bảng điểm.

Khi cần đổi mật khẩu cho một tài khoản, quản trị viên vào mục **Tài khoản**, chọn **Đổi mật khẩu**, nhập mật khẩu của quản trị viên hiện tại và mật khẩu mới của tài khoản cần đổi. Hệ thống không hiển thị mật khẩu gốc đã lưu.

## 6. Kiểm thử

Cài thêm thư viện kiểm thử và chạy pytest:

```powershell
python -m pip install -r requirements-test.txt
python -m pytest
```

Thư mục `tests/` gồm các bài kiểm thử về xác thực, phân quyền, nghiệp vụ nhập điểm, xuất Excel, báo cáo, khóa bảng điểm, migration và tính nhất quán dữ liệu.

## 7. Hạn chế và hướng phát triển

Hệ thống được xây dựng trong phạm vi đồ án sinh viên, chủ yếu phục vụ chạy thử và minh họa các nghiệp vụ quản lý học sinh. SQLite phù hợp với phạm vi hiện tại, nhưng cần đánh giá thêm khả năng xử lý khi có nhiều người truy cập đồng thời. Hệ thống cũng cần được kiểm thử thêm về hiệu năng, bảo mật và khả năng triển khai thực tế.

Trong tương lai, nhóm có thể cải thiện giao diện trên thiết bị di động, bổ sung các báo cáo thống kê, hoàn thiện cơ chế sao lưu dữ liệu và chuyển sang hệ quản trị cơ sở dữ liệu phù hợp hơn nếu mở rộng quy mô sử dụng.
