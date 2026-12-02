"""Các hàm kiểm tra điểm dùng cho UC06.

Không chứa truy vấn database. Có thể tái sử dụng khi xây dựng API lưu điểm.
"""

from decimal import Decimal, InvalidOperation


MIN_GRADE = Decimal("0")
MAX_GRADE = Decimal("10")
MAX_DECIMAL_PLACES = 2


class GradeValidationError(ValueError):
    """Lỗi dữ liệu điểm."""

    def __init__(self, message, code="INVALID_GRADE"):
        super().__init__(message)
        self.message = message
        self.code = code


def is_empty(value):
    """Kiểm tra ô điểm trống."""
    return value is None or (isinstance(value, str) and value.strip() == "")


def validate_grade_score(value, allow_empty=True):
    """Trả về Decimal hợp lệ hoặc None nếu ô trống được cho phép."""
    if is_empty(value):
        if allow_empty:
            return None
        raise GradeValidationError("Vui lòng nhập đầy đủ điểm.", "EMPTY_SCORE")

    if isinstance(value, bool):
        raise GradeValidationError("Điểm phải là một số hợp lệ.")

    normalized = str(value).strip()
    if "," in normalized and "." in normalized:
        raise GradeValidationError(
            "Không được dùng đồng thời dấu chấm và dấu phẩy.",
            "INVALID_NUMBER_FORMAT",
        )

    normalized = normalized.replace(",", ".")

    try:
        score = Decimal(normalized)
    except (InvalidOperation, ValueError):
        raise GradeValidationError("Điểm phải là một số hợp lệ.")

    if not score.is_finite():
        raise GradeValidationError("Điểm phải là một số hữu hạn.")

    if score < MIN_GRADE or score > MAX_GRADE:
        raise GradeValidationError("Điểm phải nằm trong khoảng từ 0 đến 10.")

    decimal_places = max(0, -score.as_tuple().exponent)
    if decimal_places > MAX_DECIMAL_PLACES:
        raise GradeValidationError(
            "Điểm chỉ được có tối đa 2 chữ số thập phân."
        )

    return score


def validate_grade_columns(count_15p, count_1t):
    """Kiểm tra số cột: 1–5 cột 15 phút, 1–3 cột 1 tiết, đúng 1 cột thi."""
    if not 1 <= count_15p <= 5:
        raise GradeValidationError(
            "Số cột điểm 15 phút phải từ 1 đến 5.",
            "INVALID_15P_COUNT",
        )

    if not 1 <= count_1t <= 3:
        raise GradeValidationError(
            "Số cột điểm 1 tiết phải từ 1 đến 3.",
            "INVALID_1T_COUNT",
        )

    return True

def validate_grade_columns(so_cot_15p, so_cot_1t):
    """Kiểm tra số lượng cột điểm."""

    if not isinstance(so_cot_15p, int) or not 0 <= so_cot_15p <= 5:
        raise ValueError("Số cột điểm 15 phút phải từ 0 đến 5.")

    if not isinstance(so_cot_1t, int) or not 0 <= so_cot_1t <= 3:
        raise ValueError("Số cột điểm 1 tiết phải từ 0 đến 3.")