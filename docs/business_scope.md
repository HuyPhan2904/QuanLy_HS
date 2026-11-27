# Phạm vi nghiệp vụ được bảo toàn từ project gốc

Tài liệu này được trích xuất và tổ chức lại từ README của project `quanly_hocsinh_flask.zip` do người dùng cung cấp. Đây là baseline nội bộ cho việc tái cấu trúc, không phải tài liệu đặc tả mới.

## 1. Phạm vi Use Case

Project gốc tuyên bố phạm vi UC01–UC17. README cho biết UC04, UC06, UC08 và UC10 là các Use Case được đặc tả chi tiết; các UC còn lại được triển khai ở mức chức năng cơ bản phù hợp tên UC và quy tắc đã cung cấp.

| UC | Đường dẫn/nhóm chức năng trong project gốc | Mức triển khai mới |
|---|---|---|
| UC01 | `/login` – đăng nhập | Cơ bản, đúng luồng |
| UC02 | Đăng xuất từ thanh điều hướng | Cơ bản, đúng luồng |
| UC03 | `/students` – tiếp nhận hồ sơ học sinh | Cơ bản, đúng luồng |
| UC04 | `/allocation` – lập danh sách lớp | **Trọng tâm: triển khai sâu** |
| UC05 | `/placements/move` – chuyển lớp | Cơ bản, đúng luồng |
| UC06 | `/gradebooks` – bảng điểm, nhập/sửa và khóa/mở | **Trọng tâm: triển khai sâu** |
| UC07 | `/exports/annual-average.xlsx` – xuất Excel điểm TB HK1/HK2 | Cơ bản, đúng luồng |
| UC08 | `/reports` – báo cáo tổng kết môn học | **Trọng tâm: triển khai sâu** |
| UC09 | `/rules` – quản lý quy định | Cơ bản, đúng luồng |
| UC10 | `/subjects` – quản lý và áp dụng môn học | **Trọng tâm: triển khai sâu** |
| UC11–UC12 | Nhóm quản lý hồ sơ học sinh tại `/students` | Cơ bản, đúng luồng theo source |
| UC13 | `/classes` – quản lý lớp | Cơ bản, đúng luồng |
| UC14–UC15 | `/users` – quản lý tài khoản và vai trò | Cơ bản, đúng luồng |
| UC16 | `/assignments` – phân công giảng dạy | Cơ bản, đúng luồng |
| UC17 | Nhóm bảng điểm tại `/gradebooks` | Cơ bản, đúng luồng ngoài phần UC06 trọng tâm |

README không nêu tên riêng và mô tả đầy đủ từng UC01–UC17. Vì vậy, khi xây dựng chi tiết, không tự đặt thêm luồng thay thế nếu source chưa hỗ trợ; cần đối chiếu thêm tài liệu UML/Use Case nếu người dùng cung cấp.

## 2. Quy tắc nghiệp vụ từ README gốc

1. Tuổi học sinh được tính tại ngày tiếp nhận theo quy định đang có hiệu lực.
2. Mỗi học sinh có tối đa một phân lớp đang hiệu lực trong cùng năm học.
3. Sĩ số tối đa lấy theo quy định đang có hiệu lực; thay đổi giới hạn không xóa danh sách lớp đã lưu.
4. Mỗi năm học có hai học kỳ. Phân công giảng dạy chỉ hợp lệ khi năm học của lớp, môn học được áp dụng và học kỳ trùng nhau.
5. Điểm nằm trong khoảng 0–10. Hệ số triển khai: thường xuyên/15 phút = 1, một tiết = 2, điểm thi = 3. Làm tròn 1 chữ số thập phân.
6. Một môn được xem là đạt khi điểm trung bình môn >= 5.
7. Cấu trúc cột điểm theo BR-05: 1–5 cột 15 phút, 1–3 cột một tiết, đúng 1 cột thi.
8. Khi khóa bảng điểm, mọi học sinh thuộc lớp tại ngày cuối học kỳ phải có đủ điểm ở các cột.
9. UC08 dùng danh sách lớp tại ngày cuối học kỳ để xử lý học sinh chuyển lớp giữa kỳ. README ghi rõ đây là quy ước kỹ thuật cần giảng viên/nhà trường xác nhận.
10. UC07 tính trung bình cộng các điểm trung bình môn trong từng học kỳ. Nếu thiếu điểm môn, Excel đánh dấu thiếu dữ liệu và không tính điểm TB chính thức cho học kỳ đó.
11. Điểm trường cũ của học sinh chuyển trường được lưu riêng trong `diem_truong_cu`, không cộng vào điểm chính thức tại trường mới.
12. Điều kiện lên lớp giản lược theo lựa chọn đồ án: điểm TB cả năm >= 5 và kết quả rèn luyện từ Đạt trở lên. Đây là quy tắc của project, không khẳng định thay thế đầy đủ quy định hiện hành.

## 3. Dữ liệu khởi tạo trong project gốc

- Năm học 2026–2027 và hai học kỳ mẫu.
- Khối 10, 11, 12.
- Mỗi khối một lớp mẫu: 10A1, 11A1, 12A1.
- Môn Toán, Ngữ văn, Tiếng Anh.
- Quy định tuổi 15–20 và sĩ số tối đa 40.
- Tài khoản demo ADMIN, GIAOVU, GIAOVIEN.

Các dữ liệu mẫu này chỉ được tạo lại trong giai đoạn seed dữ liệu sau khi Model và quan hệ được hoàn thiện.

## 4. Quy trình nghiệp vụ tổng thể trong README

1. Đăng nhập bằng tài khoản phù hợp vai trò.
2. Kiểm tra năm học, học kỳ, khối, lớp và quy định.
3. Áp dụng môn học cho từng khối/năm học.
4. Tạo tài khoản giáo viên và phân vai trò.
5. Phân công giáo viên, lớp, môn và học kỳ. Một phân công tạo bảng điểm mặc định gồm một cột 15 phút, một cột một tiết và một cột thi.
6. Giáo vụ tiếp nhận học sinh. Học sinh mới lưu phương thức và điểm xét tuyển; học sinh chuyển trường lưu trường cũ và điểm cũ riêng để tham khảo.
7. Lập danh sách lớp: chọn năm học/khối, chọn học sinh, xem trước, xác nhận. Học sinh được sắp theo tên gọi tiếng Việt rồi chia vào lớp còn ít học sinh nhất; lớp đầy thì học sinh còn lại chưa được bố trí.
8. Giáo viên nhập/sửa điểm. Ô trống là chưa nhập, không tự chuyển thành 0.
9. Quản trị viên kiểm tra và khóa bảng điểm khi đủ cấu trúc cột và đủ điểm bắt buộc.
10. Xem báo cáo tổng kết môn học hoặc xuất Excel điểm TB HK1/HK2.
11. Tổng kết năm học là tiện ích mở rộng: nhập điểm TB năm và kết quả rèn luyện đã được nhà trường xác nhận, sau đó xét lên lớp theo quy tắc giản lược.

## 5. Các điểm source đánh dấu cần xác nhận, không tự ý thay đổi

- UC08/UC07 thống kê theo lớp của học sinh tại mốc cuối học kỳ; cần xác nhận nếu giảng viên yêu cầu quy tắc khác.
- UC05 hiện hỗ trợ chuyển trong cùng khối/năm học; chuyển khối được xử lý qua tổng kết năm.
- UC07 dùng trung bình cộng các môn vì tài liệu chưa quy định công thức chung cấp học kỳ.
- Chưa có nhật ký lịch sử đầy đủ mọi lần khóa/mở bảng; source chỉ lưu người và thời điểm thay đổi trạng thái gần nhất theo schema tối giản.
- Không có import hàng loạt Excel, gửi email, sao lưu tự động hoặc triển khai nhiều máy chủ trong phạm vi source.
