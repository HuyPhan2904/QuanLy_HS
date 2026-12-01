from decimal import Decimal, InvalidOperation
from typing import Optional, Union


STATUS_ABSENT_WAITING_MAKEUP = "VANG_CHO_THI_BU"

MIN_GRADE = Decimal("0")
MAX_GRADE = Decimal("10")
MAX_DECIMAL_PLACES = 2

GradeInput = Union[str, int, float, Decimal]


class GradeValidationError(ValueError):
    """Lỗi dữ liệu điểm kèm mã để giao diện có thể hiển thị phù hợp."""

    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.message = message
        self.code = code


def _is_empty(value: object) -> bool:
    """Trả về True nếu giá trị là None hoặc chuỗi rỗng/khoảng trắng."""
    return value is None or (isinstance(value, str) and value.strip() == "")


def _to_decimal(value: GradeInput) -> Decimal:
    """Chuyển đầu vào thành Decimal, không tự làm tròn.

    Hỗ trợ dấu chấm hoặc dấu phẩy làm dấu thập phân. Không chấp nhận dùng
    đồng thời cả hai dấu trong một giá trị.
    """
    if isinstance(value, bool):
        raise GradeValidationError("Điểm phải là một số hợp lệ.", "INVALID_NUMBER")

    normalized = str(value).strip()
    if "," in normalized and "." in normalized:
        raise GradeValidationError(
            "Điểm phải sử dụng một dấu thập phân (dấu chấm hoặc dấu phẩy).",
            "INVALID_NUMBER_FORMAT",
        )

    normalized = normalized.replace(",", ".")

    try:
        number = Decimal(normalized)
    except (InvalidOperation, ValueError):
        raise GradeValidationError("Điểm phải là một số hợp lệ.", "INVALID_NUMBER")

    if not number.is_finite():
        raise GradeValidationError("Điểm phải là một số hữu hạn.", "INVALID_NUMBER")

    return number


def validate_grade_score(
    value: Optional[GradeInput],
    *,
    allow_empty: bool = True,
) -> Optional[Decimal]:
    """Kiểm tra một điểm số.

    Args:
        value: Giá trị giáo viên nhập.
        allow_empty: True khi lưu tạm; False khi lưu chính thức.

    Returns:
        Decimal nếu có điểm; None nếu ô trống được phép.

    Raises:
        GradeValidationError: Khi điểm sai định dạng hoặc ngoài quy định.
    """
    if _is_empty(value):
        if allow_empty:
            return None
        raise GradeValidationError("Chưa nhập điểm cho ô bắt buộc.", "EMPTY_SCORE")

    number = _to_decimal(value)  # type: ignore[arg-type]

    # Kiểm tra vượt thang trước để thông báo điểm > 10 đúng yêu cầu.
    if number > MAX_GRADE:
        raise GradeValidationError(
            "Điểm vượt quá thang điểm tối đa 10.", "GRADE_ABOVE_MAX"
        )

    if number < MIN_GRADE:
        raise GradeValidationError(
            "Điểm không được nhỏ hơn 0.", "GRADE_BELOW_MIN"
        )

    decimal_places = max(0, -number.as_tuple().exponent)
    if decimal_places > MAX_DECIMAL_PLACES:
        raise GradeValidationError(
            "Điểm chỉ được phép có tối đa 2 chữ số thập phân.",
            "TOO_MANY_DECIMAL_PLACES",
        )

    return number


def validate_grade_entry(
    score: Optional[GradeInput],
    *,
    status: Optional[str] = None,
    is_official: bool = False,
) -> Optional[Decimal]:
    """Kiểm tra một ô điểm.

    `status=None`: ô điểm thông thường.
    `status=VANG_CHO_THI_BU`: học sinh vắng và đang chờ kiểm tra/thi bổ sung.

    """
    if status is None:
        return validate_grade_score(score, allow_empty=not is_official)

    if status != STATUS_ABSENT_WAITING_MAKEUP:
        raise GradeValidationError(
            f"Trạng thái điểm '{status}' không được hỗ trợ.", "INVALID_GRADE_STATUS"
        )

    if not _is_empty(score):
        raise GradeValidationError(
            "Ô điểm đang chờ kiểm tra/thi bổ sung nên chưa được nhập điểm.",
            "SCORE_WITH_ABSENT_STATUS",
        )

    if is_official:
        raise GradeValidationError(
            "Học sinh đang chờ kiểm tra/thi bổ sung; chưa thể lưu bảng điểm chính thức.",
            "WAITING_MAKEUP_EXAM",
        )

    return None


def validate_gradebook_entries(
    entries: list,
    *,
    is_official: bool = False,
) -> None:
    """Kiểm tra danh sách các ô điểm trước khi lưu bảng điểm.

    Mỗi phần tử là dict có dạng:
        {"score": 8.5}
    hoặc:
        {"score": None, "status": "VANG_CHO_THI_BU"}

    Hàm dừng tại lỗi đầu tiên và chỉ kiểm tra dữ liệu, không ghi Database.
    """
    for index, entry in enumerate(entries, start=1):
        try:
            validate_grade_entry(
                entry.get("score"),
                status=entry.get("status"),
                is_official=is_official,
            )
        except GradeValidationError as error:
            raise GradeValidationError(
                f"Ô điểm thứ {index}: {error.message}", error.code
            ) from error

