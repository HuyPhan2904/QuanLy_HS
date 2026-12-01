
from decimal import Decimal, InvalidOperation

from app.extensions import db
from app.models import Diem, LichSuDiem
from app.dao import grade_dao


class GradeServiceError(Exception):
    """Lỗi nghiệp vụ liên quan đến nhập điểm."""


def _parse_score(raw_value):
    """Kiểm tra điểm: từ 0 đến 10, tối đa 2 chữ số thập phân."""
    if raw_value is None or str(raw_value).strip() == "":
        return None

    try:
        value = Decimal(str(raw_value).strip())
    except (InvalidOperation, ValueError):
        raise GradeServiceError("Điểm phải là một số hợp lệ.")

    if not value.is_finite():
        raise GradeServiceError("Điểm không hợp lệ.")

    if value < 0 or value > 10:
        raise GradeServiceError("Điểm phải nằm trong khoảng từ 0 đến 10.")

    if value.as_tuple().exponent < -2:
        raise GradeServiceError("Điểm chỉ được phép có tối đa 2 chữ số thập phân.")

    return value


def _validate_gradebook(ma_bang_diem, ma_nd):
    context = grade_dao.get_gradebook_context(ma_bang_diem)

    if context is None:
        raise GradeServiceError("Không tìm thấy bảng điểm.")

    bang_diem, phan_cong, lop, mon_hoc, hoc_ky, nam_hoc = context

    if phan_cong.ma_nd != ma_nd:
        raise GradeServiceError("Bạn không được phân công giảng dạy bảng điểm này.")

    if lop.ma_nam_hoc != hoc_ky.ma_nam_hoc:
        raise GradeServiceError(
            "Năm học của lớp không khớp với năm học của học kỳ."
        )

    if bang_diem.trang_thai_khoa == "KHOA":
        raise GradeServiceError("Bảng điểm đã bị khóa.")

    if bang_diem.trang_thai_luu == "CHINH_THUC":
        raise GradeServiceError(
            "Bảng điểm đã chính thức. Bạn cần gửi yêu cầu điều chỉnh điểm."
        )

    return bang_diem, phan_cong, lop


def get_gradebook_data(ma_bang_diem, ma_nd):
    """Lấy danh sách học sinh, cột điểm và điểm hiện có."""
    _validate_gradebook(ma_bang_diem, ma_nd)

    context = grade_dao.get_gradebook_context(ma_bang_diem)
    _, phan_cong, lop, mon_hoc, hoc_ky, nam_hoc = context

    students = grade_dao.get_students_in_class(lop.ma_lop)
    columns = grade_dao.get_grade_columns(ma_bang_diem)
    scores = grade_dao.get_scores_by_gradebook(ma_bang_diem)

    score_map = {
        (score.ma_cot_diem, score.ma_hs): score.gia_tri
        for score in scores
    }

    return {
        "gradebook": context[0],
        "class": lop,
        "subject": mon_hoc,
        "semester": hoc_ky,
        "school_year": nam_hoc,
        "students": students,
        "columns": columns,
        "scores": score_map,
    }


def save_scores(ma_bang_diem, ma_nd, entries):
    """
    Lưu nhiều điểm trong một transaction.

    entries có dạng:
    [
        {
            "ma_hs": 1,
            "ma_cot_diem": 2,
            "gia_tri": "8.5"
        }
    ]

    Ô điểm để trống được bỏ qua, không tự động xóa điểm cũ.
    """
    try:
        bang_diem, phan_cong, lop = _validate_gradebook(
            ma_bang_diem, ma_nd
        )

        students = grade_dao.get_students_in_class(lop.ma_lop)
        student_ids = {student.ma_hs for student in students}

        columns = grade_dao.get_grade_columns(ma_bang_diem)
        column_ids = {column.ma_cot_diem for column in columns}

        seen_cells = set()
        updated_count = 0
        inserted_count = 0

        for entry in entries:
            try:
                ma_hs = int(entry["ma_hs"])
                ma_cot_diem = int(entry["ma_cot_diem"])
            except (KeyError, TypeError, ValueError):
                raise GradeServiceError("Dữ liệu học sinh hoặc cột điểm không hợp lệ.")

            cell = (ma_hs, ma_cot_diem)

            if cell in seen_cells:
                raise GradeServiceError("Dữ liệu gửi lên có ô điểm bị trùng.")

            seen_cells.add(cell)

            if ma_hs not in student_ids:
                raise GradeServiceError(
                    f"Học sinh mã {ma_hs} không thuộc lớp của bảng điểm."
                )

            if ma_cot_diem not in column_ids:
                raise GradeServiceError(
                    f"Cột điểm mã {ma_cot_diem} không thuộc bảng điểm này."
                )

            new_value = _parse_score(entry.get("gia_tri"))

            # Ô trống không tạo điểm mới và không xóa điểm cũ.
            if new_value is None:
                continue

            old_score = grade_dao.get_score(ma_cot_diem, ma_hs)

            if old_score is None:
                new_score = Diem(
                    ma_cot_diem=ma_cot_diem,
                    ma_hs=ma_hs,
                    gia_tri=new_value,
                )
                grade_dao.add_score(new_score)
                db.session.flush()

                history = LichSuDiem(
                    ma_diem=new_score.ma_diem,
                    ma_nd=ma_nd,
                    diem_cu=None,
                    diem_moi=new_value,
                )
                grade_dao.add_score_history(history)
                inserted_count += 1

            else:
                old_value = old_score.gia_tri

                if old_value != new_value:
                    old_score.gia_tri = new_value

                    history = LichSuDiem(
                        ma_diem=old_score.ma_diem,
                        ma_nd=ma_nd,
                        diem_cu=old_value,
                        diem_moi=new_value,
                    )
                    grade_dao.add_score_history(history)
                    updated_count += 1

        grade_dao.save_changes()

        return {
            "inserted": inserted_count,
            "updated": updated_count,
            "message": "Lưu điểm thành công.",
        }

    except Exception:
        grade_dao.rollback_changes()
        raise
