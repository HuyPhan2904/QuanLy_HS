"""Nghiệp vụ của Người 1: UC03/11/12 (học sinh), UC04, UC05, UC09, UC13."""

import re
from datetime import date, datetime

from app.dao import student_dao as dao
from app.models import HocSinh, Lop, PhanLop

DEFAULT_RULES = {"TUOI_TOI_THIEU": 15, "TUOI_TOI_DA": 20, "SI_SO_TOI_DA": 40}
RULE_LABELS = {
    "TUOI_TOI_THIEU": "Tuổi tối thiểu",
    "TUOI_TOI_DA": "Tuổi tối đa",
    "SI_SO_TOI_DA": "Sĩ số tối đa của lớp",
}
GENDERS = ("Nam", "Nữ")
PHONE_RE = re.compile(r"^[0-9+\s.\-]{8,15}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class StudentServiceError(Exception):
    """Lỗi nghiệp vụ có thể hiển thị cho người dùng."""


def _safe(action):
    """Chạy action, commit; lỗi bất kỳ thì rollback (không lưu dở dang)."""
    try:
        result = action()
        dao.commit()
        return result
    except Exception:
        dao.rollback()
        raise


# ================= UC09 – Quy định =================
def get_rules():
    rules = {}
    for key, default in DEFAULT_RULES.items():
        raw = dao.get_rule(key)
        try:
            rules[key] = int(raw) if raw is not None else default
        except ValueError:
            rules[key] = default
    return rules


def update_rules(form):
    try:
        values = {k: int(str(form.get(k, "")).strip()) for k in DEFAULT_RULES}
    except ValueError:
        raise StudentServiceError("Các quy định phải là số nguyên.")

    if values["TUOI_TOI_THIEU"] < 1 or values["TUOI_TOI_DA"] < 1:
        raise StudentServiceError("Tuổi phải lớn hơn 0.")
    if values["TUOI_TOI_THIEU"] > values["TUOI_TOI_DA"]:
        raise StudentServiceError("Tuổi tối thiểu không được lớn hơn tuổi tối đa.")
    if values["SI_SO_TOI_DA"] < 1:
        raise StudentServiceError("Sĩ số tối đa phải lớn hơn 0.")

    def action():
        for key, value in values.items():
            dao.set_rule(key, value)

    # Giảm sĩ số tối đa không xóa danh sách lớp đã lưu (BR-03).
    _safe(action)


# ================= UC03 / UC11 / UC12 – Học sinh =================
def calculate_age(birth, on_date=None):
    on_date = on_date or date.today()
    before_birthday = (on_date.month, on_date.day) < (birth.month, birth.day)
    return on_date.year - birth.year - int(before_birthday)


def _clean_student_form(form):
    ho_ten = " ".join((form.get("ho_ten") or "").split())
    if not ho_ten:
        raise StudentServiceError("Họ tên không được để trống.")
    if len(ho_ten) > 100:
        raise StudentServiceError("Họ tên tối đa 100 ký tự.")

    gioi_tinh = form.get("gioi_tinh")
    if gioi_tinh not in GENDERS:
        raise StudentServiceError("Vui lòng chọn giới tính.")

    try:
        ngay_sinh = datetime.strptime(form.get("ngay_sinh", ""), "%Y-%m-%d").date()
    except ValueError:
        raise StudentServiceError("Ngày sinh không hợp lệ.")

    rules = get_rules()
    age = calculate_age(ngay_sinh)
    if not rules["TUOI_TOI_THIEU"] <= age <= rules["TUOI_TOI_DA"]:
        raise StudentServiceError(
            f"Tuổi học sinh phải từ {rules['TUOI_TOI_THIEU']} đến "
            f"{rules['TUOI_TOI_DA']} (hiện tại {age} tuổi)."
        )

    dia_chi = (form.get("dia_chi") or "").strip()
    if not dia_chi:
        raise StudentServiceError("Địa chỉ không được để trống.")
    if len(dia_chi) > 255:
        raise StudentServiceError("Địa chỉ tối đa 255 ký tự.")

    so_dien_thoai = (form.get("so_dien_thoai") or "").strip() or None
    if so_dien_thoai and not PHONE_RE.match(so_dien_thoai):
        raise StudentServiceError("Số điện thoại không hợp lệ.")

    email = (form.get("email") or "").strip() or None
    if email and (len(email) > 100 or not EMAIL_RE.match(email)):
        raise StudentServiceError("Email không hợp lệ.")

    return {
        "ho_ten": ho_ten, "gioi_tinh": gioi_tinh, "ngay_sinh": ngay_sinh,
        "dia_chi": dia_chi, "so_dien_thoai": so_dien_thoai, "email": email,
    }


def list_students(keyword=None):
    students = dao.search_students(keyword)
    return [(s, calculate_age(s.ngay_sinh) if s.ngay_sinh else None) for s in students]


def get_student_or_error(ma_hs):
    student = dao.get_student(ma_hs)
    if student is None:
        raise StudentServiceError("Không tìm thấy học sinh.")
    return student


def create_student(form):
    data = _clean_student_form(form)
    if dao.find_duplicate_student(data["ho_ten"], data["ngay_sinh"]):
        raise StudentServiceError("Hồ sơ bị trùng (cùng họ tên và ngày sinh).")

    def action():
        student = HocSinh(**data)
        dao.add(student)
        return student

    return _safe(action)


def update_student(ma_hs, form):
    student = get_student_or_error(ma_hs)
    data = _clean_student_form(form)
    if dao.find_duplicate_student(data["ho_ten"], data["ngay_sinh"], exclude_id=ma_hs):
        raise StudentServiceError("Hồ sơ bị trùng (cùng họ tên và ngày sinh).")

    def action():
        for key, value in data.items():
            setattr(student, key, value)

    _safe(action)


def delete_student(ma_hs):
    student = get_student_or_error(ma_hs)
    if dao.student_has_placement(ma_hs) or dao.student_has_scores(ma_hs):
        raise StudentServiceError(
            "Học sinh đã có phân lớp hoặc điểm, không thể xóa."
        )
    _safe(lambda: dao.delete(student))


# ================= UC13 – Lớp học =================
def list_classes_with_size(ma_nam_hoc=None, ma_khoi=None):
    rules = get_rules()
    sizes = dao.class_size_map(ma_nam_hoc)
    years = {y.ma_nam_hoc: y.ten_nam_hoc for y in dao.list_years()}
    blocks = {b.ma_khoi: b.ten_khoi for b in dao.list_blocks()}
    rows = []
    for lop in dao.list_classes(ma_nam_hoc, ma_khoi):
        si_so = sizes.get(lop.ma_lop, 0)
        rows.append({
            "lop": lop, "nam_hoc": years.get(lop.ma_nam_hoc),
            "khoi": blocks.get(lop.ma_khoi), "si_so": si_so,
            "cho_trong": max(rules["SI_SO_TOI_DA"] - si_so, 0),
        })
    return rows, rules


def get_class_or_error(ma_lop):
    lop = dao.get_class(ma_lop)
    if lop is None:
        raise StudentServiceError("Không tìm thấy lớp.")
    return lop


def _clean_class_name(raw):
    ten_lop = " ".join((raw or "").split())
    if not ten_lop:
        raise StudentServiceError("Tên lớp không được để trống.")
    if len(ten_lop) > 30:
        raise StudentServiceError("Tên lớp tối đa 30 ký tự.")
    return ten_lop


def create_class(form):
    ten_lop = _clean_class_name(form.get("ten_lop"))
    try:
        ma_khoi = int(form.get("ma_khoi"))
        ma_nam_hoc = int(form.get("ma_nam_hoc"))
    except (TypeError, ValueError):
        raise StudentServiceError("Vui lòng chọn khối và năm học.")
    if dao.get_block(ma_khoi) is None or dao.get_year(ma_nam_hoc) is None:
        raise StudentServiceError("Khối hoặc năm học không tồn tại.")
    if dao.find_class_by_name(ten_lop, ma_nam_hoc):
        raise StudentServiceError("Tên lớp đã tồn tại trong năm học này.")

    def action():
        lop = Lop(ten_lop=ten_lop, ma_khoi=ma_khoi, ma_nam_hoc=ma_nam_hoc)
        dao.add(lop)
        return lop

    return _safe(action)


def rename_class(ma_lop, form):
    lop = get_class_or_error(ma_lop)
    ten_lop = _clean_class_name(form.get("ten_lop"))
    if dao.find_class_by_name(ten_lop, lop.ma_nam_hoc, exclude_id=ma_lop):
        raise StudentServiceError("Tên lớp đã tồn tại trong năm học này.")

    def action():
        lop.ten_lop = ten_lop

    _safe(action)


def delete_class(ma_lop):
    lop = get_class_or_error(ma_lop)
    if dao.class_size_map().get(ma_lop, 0) > 0:
        raise StudentServiceError("Lớp đang có học sinh, không thể xóa.")
    if dao.class_has_assignments(ma_lop):
        raise StudentServiceError("Lớp đã có phân công giảng dạy, không thể xóa.")
    _safe(lambda: dao.delete(lop))


def get_class_detail(ma_lop):
    lop = get_class_or_error(ma_lop)
    students = dao.students_in_class(ma_lop)
    return lop, students, get_rules()["SI_SO_TOI_DA"]


# ================= UC04 – Lập danh sách lớp =================
def _vietnamese_sort_key(name):
    """Sắp theo tên gọi (từ cuối) rồi đến cả họ tên."""
    parts = name.strip().lower().split()
    return (parts[-1] if parts else "", name.lower())


def propose_allocation(ma_nam_hoc, ma_khoi, student_ids, class_ids=None):
    """Đề xuất xếp lớp, chưa lưu. Chọn lớp còn ít học sinh nhất."""
    if dao.get_year(ma_nam_hoc) is None or dao.get_block(ma_khoi) is None:
        raise StudentServiceError("Vui lòng chọn năm học và khối.")
    if not student_ids:
        raise StudentServiceError("Vui lòng chọn ít nhất một học sinh.")

    classes = dao.list_classes(ma_nam_hoc, ma_khoi)
    if class_ids:
        classes = [c for c in classes if c.ma_lop in class_ids]
    if not classes:
        raise StudentServiceError(
            "Chưa có lớp phù hợp. Hãy tạo lớp trong mục Lớp học (UC13)."
        )

    waiting_ids = {s.ma_hs for s in dao.unplaced_students(ma_nam_hoc)}
    students = [s for s in dao.get_students_by_ids(student_ids) if s.ma_hs in waiting_ids]
    students.sort(key=lambda s: _vietnamese_sort_key(s.ho_ten))
    if not students:
        raise StudentServiceError("Các học sinh đã chọn đều đã có lớp trong năm học.")

    capacity = get_rules()["SI_SO_TOI_DA"]
    sizes = dao.class_size_map(ma_nam_hoc)
    load = {c.ma_lop: sizes.get(c.ma_lop, 0) for c in classes}

    assigned, unassigned = [], []
    for student in students:
        available = [c for c in classes if load[c.ma_lop] < capacity]
        if not available:
            unassigned.append(student)
            continue
        target = min(available, key=lambda c: (load[c.ma_lop], c.ten_lop))
        load[target.ma_lop] += 1
        assigned.append((student, target))

    return {
        "assigned": assigned, "unassigned": unassigned,
        "load": {c: load[c.ma_lop] for c in classes}, "capacity": capacity,
    }


def confirm_allocation(ma_nam_hoc, ma_khoi, pairs):
    """Kiểm tra lại toàn bộ rồi lưu một lần; sai một điểm thì không lưu gì."""
    cleaned = []
    seen = set()
    for raw in pairs:
        try:
            ma_hs, ma_lop = (int(x) for x in raw.split(":"))
        except ValueError:
            raise StudentServiceError("Dữ liệu xếp lớp không hợp lệ.")
        if ma_hs in seen:
            raise StudentServiceError("Một học sinh bị xếp trùng.")
        seen.add(ma_hs)
        cleaned.append((ma_hs, ma_lop))
    if not cleaned:
        raise StudentServiceError("Không có học sinh nào để lưu.")

    capacity = get_rules()["SI_SO_TOI_DA"]
    sizes = dao.class_size_map(ma_nam_hoc)
    added = {}

    for ma_hs, ma_lop in cleaned:
        lop = dao.get_class(ma_lop)
        if lop is None or lop.ma_nam_hoc != ma_nam_hoc or lop.ma_khoi != ma_khoi:
            raise StudentServiceError("Lớp không thuộc năm học/khối đã chọn. Hãy tải lại.")
        if dao.get_student(ma_hs) is None:
            raise StudentServiceError("Có học sinh không còn tồn tại. Hãy tải lại.")
        if dao.get_placement_in_year(ma_hs, ma_nam_hoc):
            raise StudentServiceError(
                "Có học sinh đã được xếp lớp trong năm học này. Hãy tải lại."
            )
        added[ma_lop] = added.get(ma_lop, 0) + 1
        if sizes.get(ma_lop, 0) + added[ma_lop] > capacity:
            raise StudentServiceError(
                f"Lớp {lop.ten_lop} vượt sĩ số tối đa {capacity}. Hãy đề xuất lại."
            )

    def action():
        for ma_hs, ma_lop in cleaned:
            dao.add(PhanLop(ma_hs=ma_hs, ma_lop=ma_lop))

    _safe(action)
    return len(cleaned)


# ================= UC05 – Chuyển lớp =================
def move_student(ma_hs, ma_lop_moi):
    student = get_student_or_error(ma_hs)
    lop_moi = get_class_or_error(ma_lop_moi)

    current = dao.get_placement_in_year(ma_hs, lop_moi.ma_nam_hoc)
    if current is None:
        raise StudentServiceError("Học sinh chưa có lớp trong năm học của lớp mới.")
    if current.ma_lop == ma_lop_moi:
        raise StudentServiceError("Học sinh đang học lớp này.")

    lop_cu = dao.get_class(current.ma_lop)
    if lop_cu.ma_khoi != lop_moi.ma_khoi:
        raise StudentServiceError("Chỉ được chuyển giữa các lớp cùng khối.")

    capacity = get_rules()["SI_SO_TOI_DA"]
    if dao.class_size_map(lop_moi.ma_nam_hoc).get(ma_lop_moi, 0) >= capacity:
        raise StudentServiceError(f"Lớp {lop_moi.ten_lop} đã đủ sĩ số tối đa {capacity}.")

    def action():
        dao.delete(current)
        dao.flush()
        dao.add(PhanLop(ma_hs=ma_hs, ma_lop=ma_lop_moi))

    _safe(action)
    return student, lop_cu, lop_moi