"""Service UC06 — khung nghiệp vụ phía server.

Giai đoạn hiện tại hoàn thiện giao diện bằng dữ liệu mẫu trên trình duyệt.
Các hàm dưới đây là điểm nối để triển khai nghiệp vụ và database sau.
"""

from app.dao import grade_dao
from app.services.grade_validation import (
    validate_grade_columns,
    validate_grade_score,
)


class GradeServiceError(Exception):
    """Lỗi nghiệp vụ nhập điểm."""


def get_teacher_gradebook_options(ma_nd):
    """TODO: lấy năm học, học kỳ, lớp, môn thuộc phân công của giáo viên."""
    raise NotImplementedError


def open_gradebook(ma_phan_cong, ma_hk, ma_nd):
    """TODO: kiểm tra phân công, năm học, môn áp dụng và mở/tạo bảng điểm."""
    raise NotImplementedError


def get_gradebook_data(ma_bang_diem, ma_nd):
    """TODO: lấy học sinh, cột điểm, điểm đã lưu và trạng thái bảng."""
    raise NotImplementedError


def update_grade_columns(ma_bang_diem, ma_nd, so_cot_15p, so_cot_1t):
    """TODO: kiểm tra số cột và không xóa cột đã có điểm."""
    validate_grade_columns(so_cot_15p, so_cot_1t)
    raise NotImplementedError


def save_scores(ma_bang_diem, ma_nd, entries):
    """TODO: kiểm tra quyền/trạng thái/phiên bản rồi lưu nguyên transaction.

    entries dự kiến:
    [
        {"ma_hs": 1, "ma_cot_diem": 1, "gia_tri": "8.5"},
    ]

    Ô trống là chưa nhập, không tự hiểu là điểm 0 hoặc lệnh xóa.
    """
    for entry in entries:
        validate_grade_score(entry.get("gia_tri"), allow_empty=True)

    raise NotImplementedError
