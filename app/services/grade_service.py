"""Xu ly nghiep vu UC06, UC08 va UC17."""
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from app.extensions import db
from app.models import Diem, LichSuDiem
from app.dao import grade_dao
from app.services.grade_validation import validate_grade_score, GradeValidationError

class GradeServiceError(ValueError): pass


def _context(ma_bang_diem, ma_nd=None, admin=False):
    data = grade_dao.get_gradebook_context(ma_bang_diem)
    if not data: raise GradeServiceError('Không tìm thấy bảng điểm.')
    bang, assignment, lop, mon, hk, nam = data
    if lop.ma_nam_hoc != hk.ma_nam_hoc: raise GradeServiceError('Năm học lớp không khớp học kỳ.')
    if not grade_dao.is_subject_applied(lop.ma_khoi, mon.ma_mon): raise GradeServiceError('Môn học không áp dụng cho khối lớp này.')
    if ma_nd is not None and not admin and assignment.ma_nd != ma_nd: raise GradeServiceError('Bạn không được phân công bảng điểm này.')
    return data


def list_teacher_options(ma_nd): return grade_dao.get_teacher_assignments(ma_nd), grade_dao.get_semesters()


def get_gradebook_data(ma_phan_cong, ma_hk, ma_nd, admin=False):
    data = grade_dao.get_assignment_context(ma_phan_cong, ma_hk)
    if not data: raise GradeServiceError('Lớp, môn học hoặc học kỳ không hợp lệ.')
    assignment, lop, mon, hk, nam = data
    if lop.ma_nam_hoc != hk.ma_nam_hoc: raise GradeServiceError('Học kỳ không thuộc năm học của lớp.')
    if not grade_dao.is_subject_applied(lop.ma_khoi, mon.ma_mon): raise GradeServiceError('Môn học không áp dụng cho khối lớp này.')
    if not admin and assignment.ma_nd != ma_nd: raise GradeServiceError('Bạn không được phân công môn học này.')
    bang = grade_dao.get_gradebook(ma_phan_cong, ma_hk)
    students = grade_dao.get_students_in_class(lop.ma_lop)
    columns = grade_dao.get_grade_columns(bang.ma_bang_diem) if bang else []
    scores = grade_dao.get_scores_by_gradebook(bang.ma_bang_diem) if bang else []
    score_map = {f'{s.ma_hs}:{s.ma_cot_diem}': str(s.gia_tri) for s in scores}
    return {'gradebook': bang, 'assignment': assignment, 'class': lop, 'subject': mon, 'semester': hk,
            'school_year': nam, 'students': students, 'columns': columns, 'scores': score_map}


def _get_or_create_gradebook(ma_phan_cong, ma_hk):
    row = grade_dao.get_gradebook(ma_phan_cong, ma_hk)
    if row: return row
    data = grade_dao.get_assignment_context(ma_phan_cong, ma_hk)
    if not data: raise GradeServiceError('Không tìm thấy phân công hoặc học kỳ.')
    assignment, lop, mon, hk, nam = data
    if lop.ma_nam_hoc != hk.ma_nam_hoc or not grade_dao.is_subject_applied(lop.ma_khoi, mon.ma_mon):
        raise GradeServiceError('Lớp, môn học hoặc học kỳ không hợp lệ.')
    return grade_dao.create_gradebook(assignment, hk)


def add_column(ma_phan_cong, ma_hk, ma_nd, loai_diem):
    try:
        data = grade_dao.get_assignment_context(ma_phan_cong, ma_hk)
        if not data: raise GradeServiceError('Không tìm thấy phân công hoặc học kỳ.')
        assignment, lop, mon, hk, nam = data
        if assignment.ma_nd != ma_nd: raise GradeServiceError('Bạn không được phân công môn học này.')
        if lop.ma_nam_hoc != hk.ma_nam_hoc or not grade_dao.is_subject_applied(lop.ma_khoi, mon.ma_mon): raise GradeServiceError('Lớp, môn học hoặc học kỳ không hợp lệ.')
        bang = _get_or_create_gradebook(ma_phan_cong, ma_hk)
        if bang.trang_thai_khoa == 'KHOA': raise GradeServiceError('Bảng điểm đã khóa.')
        limits = {'15P': (5, 1), '1T': (3, 2), 'THI': (1, 3)}
        if loai_diem not in limits: raise GradeServiceError('Loại cột điểm không hợp lệ.')
        maximum, coefficient = limits[loai_diem]
        same = [c for c in grade_dao.get_grade_columns(bang.ma_bang_diem) if c.loai_diem == loai_diem]
        if len(same) >= maximum: raise GradeServiceError('Đã đạt số cột tối đa.')
        attempt = max([c.lan_thu for c in same], default=0) + 1
        grade_dao.create_grade_column(bang.ma_bang_diem, loai_diem, attempt, coefficient)
        if bang.trang_thai_luu == 'CHINH_THUC':
            bang.trang_thai_luu = 'TAM'
        grade_dao.save_changes()
        return bang.ma_bang_diem
    except Exception:
        grade_dao.rollback_changes(); raise


def save_scores(ma_bang_diem, ma_nd, entries, official=False):
    try:
        bang, assignment, lop, mon, hk, nam = _context(ma_bang_diem, ma_nd)
        if bang.trang_thai_khoa == 'KHOA': raise GradeServiceError('Bảng điểm đã khóa.')
        if bang.trang_thai_luu == 'CHINH_THUC' and bang.trang_thai_khoa == 'KHOA':
            raise GradeServiceError('Bảng điểm đã khóa.')
        students = grade_dao.get_students_in_class(lop.ma_lop)
        columns = grade_dao.get_grade_columns(ma_bang_diem)
        student_ids = {s.ma_hs for s in students}; column_ids = {c.ma_cot_diem for c in columns}; seen = set()
        for item in entries:
            try: hs_id, col_id = int(item['ma_hs']), int(item['ma_cot_diem'])
            except (KeyError, TypeError, ValueError): raise GradeServiceError('Dữ liệu học sinh hoặc cột điểm không hợp lệ.')
            if hs_id not in student_ids or col_id not in column_ids: raise GradeServiceError('Học sinh hoặc cột điểm không thuộc bảng điểm này.')
            if (hs_id, col_id) in seen: raise GradeServiceError('Dữ liệu có ô điểm bị lặp.')
            seen.add((hs_id, col_id)); value = validate_grade_score(item.get('gia_tri'), True)
            if value is None: continue
            old = grade_dao.get_score(col_id, hs_id)
            if old is None:
                old = Diem(ma_cot_diem=col_id, ma_hs=hs_id, gia_tri=value); grade_dao.add_score(old); db.session.flush()
                grade_dao.add_score_history(LichSuDiem(ma_diem=old.ma_diem, ma_nd=ma_nd, diem_cu=None, diem_moi=value))
            elif old.gia_tri != value:
                previous = old.gia_tri; old.gia_tri = value
                grade_dao.add_score_history(LichSuDiem(ma_diem=old.ma_diem, ma_nd=ma_nd, diem_cu=previous, diem_moi=value))
        if official:
            if not columns: raise GradeServiceError('Cần tạo cột điểm trước khi lưu chính thức.')
            for student in students:
                for column in columns:
                    if grade_dao.get_score(column.ma_cot_diem, student.ma_hs) is None:
                        raise GradeServiceError(f'Chưa nhập đủ điểm cho học sinh {student.ho_ten}.')
            bang.trang_thai_luu = 'CHINH_THUC'
        elif bang.trang_thai_luu == 'CHINH_THUC':
            # Bảng chính thức đã được ADMIN mở khóa: sau khi sửa, quay về trạng thái tạm.
            bang.trang_thai_luu = 'TAM'
        grade_dao.save_changes()
        return {'message': 'Lưu điểm thành công.', 'status': bang.trang_thai_luu}
    except (GradeValidationError, GradeServiceError): grade_dao.rollback_changes(); raise
    except Exception: grade_dao.rollback_changes(); raise


def _average_for_student(student_id, columns):
    """Tính ĐTB học kỳ khi đủ toàn bộ cột điểm."""
    if not columns:
        return None
    counts = {
        '15P': sum(1 for c in columns if c.loai_diem == '15P'),
        '1T': sum(1 for c in columns if c.loai_diem == '1T'),
        'THI': sum(1 for c in columns if c.loai_diem == 'THI'),
    }
    # BR-05: 1-5 cột 15 phút, 1-3 cột 1 tiết, đúng 1 cột thi.
    if not (1 <= counts['15P'] <= 5 and 1 <= counts['1T'] <= 3 and counts['THI'] == 1):
        return None
    total = Decimal('0')
    total_weight = Decimal('0')
    for column in columns:
        score = grade_dao.get_score(column.ma_cot_diem, student_id)
        if score is None:
            return None
        total += Decimal(score.gia_tri) * Decimal(column.he_so)
        total_weight += Decimal(column.he_so)
    if not total_weight:
        return None
    return (total / total_weight).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)


def get_report(ma_bang_diem):
    """Dữ liệu theo một bảng điểm, giữ nguyên cách xuất Excel UC07."""
    data = _context(ma_bang_diem, admin=True)
    bang, assignment, lop, mon, hk, nam = data
    students = grade_dao.get_students_in_class(lop.ma_lop)
    columns = grade_dao.get_grade_columns(ma_bang_diem)
    rows = []
    for student in students:
        total = Decimal('0')
        weights = Decimal('0')
        complete = bool(columns)
        for column in columns:
            score = grade_dao.get_score(column.ma_cot_diem, student.ma_hs)
            if score is None:
                complete = False
                break
            total += Decimal(score.gia_tri) * Decimal(column.he_so)
            weights += Decimal(column.he_so)
        average = (total / weights).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP) if complete and weights else None
        rows.append({'student': student, 'average': average, 'complete': average is not None})
    complete_rows = [row for row in rows if row['complete']]
    passed_rows = [row for row in complete_rows if row['average'] >= Decimal('5.0')]
    return {
        'context': data, 'columns': columns, 'rows': rows,
        'total': len(rows), 'complete': len(complete_rows),
        'incomplete': len(rows) - len(complete_rows),
        'passed': len(passed_rows), 'not_passed': len(complete_rows) - len(passed_rows),
    }


def get_report_options():
    return {
        'years': grade_dao.get_report_years(),
        'subjects': grade_dao.get_subjects(),
    }


def get_report_semesters(ma_nam_hoc):
    return grade_dao.get_report_semesters(ma_nam_hoc)


def get_class_report(ma_nam_hoc, ma_hk, ma_mon):
    """UC08: báo cáo so sánh theo môn, năm học, học kỳ và từng lớp."""
    from app.models import HocKy

    if not ma_nam_hoc or not ma_hk or not ma_mon:
        raise GradeServiceError('Vui lòng chọn năm học, học kỳ và môn học.')
    semester = db.session.get(HocKy, ma_hk)
    if not semester or semester.ma_nam_hoc != ma_nam_hoc:
        raise GradeServiceError('Học kỳ không thuộc năm học đã chọn.')

    today = date.today()
    if semester.ngay_bat_dau and today < semester.ngay_bat_dau:
        raise GradeServiceError('Học kỳ chưa bắt đầu, chưa thể lập báo cáo.')
    if semester.ngay_ket_thuc and semester.ngay_ket_thuc < today:
        report_date = semester.ngay_ket_thuc
        semester_finished = True
    else:
        report_date = today
        semester_finished = False

    classes = grade_dao.get_classes_for_subject(ma_nam_hoc, ma_mon)
    if not classes:
        raise GradeServiceError('Không có lớp nào áp dụng môn học trong năm học này.')

    result_rows = []
    for lop, khoi in classes:
        students = grade_dao.get_students_in_class_at_date(lop.ma_lop, report_date)
        assignment = grade_dao.get_assignment_for_class_subject(lop.ma_lop, ma_mon)
        bang = grade_dao.get_gradebook(assignment.ma_phan_cong, ma_hk) if assignment else None
        columns = grade_dao.get_grade_columns(bang.ma_bang_diem) if bang else []

        achieved = 0
        missing = 0
        for student in students:
            average = _average_for_student(student.ma_hs, columns) if bang else None
            if average is None:
                missing += 1
            elif average >= Decimal('5.0'):
                achieved += 1

        headcount = len(students)
        rate = None
        if headcount > 0 and missing == 0:
            rate = (Decimal(achieved) * Decimal('100') / Decimal(headcount)).quantize(
                Decimal('0.1'), rounding=ROUND_HALF_UP
            )

        is_locked = bool(bang and bang.trang_thai_khoa == 'KHOA')
        is_official = bool(semester_finished and is_locked and missing == 0 and headcount > 0)
        notes = []
        if not bang:
            notes.append('Chưa có bảng điểm')
        if headcount == 0:
            notes.append('Sĩ số bằng 0')
        if missing:
            notes.append(f'{missing} học sinh thiếu điểm')
        if not semester_finished:
            notes.append('Học kỳ chưa kết thúc - báo cáo tạm thời')
        if bang and not is_locked:
            notes.append('Bảng điểm chưa khóa - báo cáo tạm thời')
        if not semester.ngay_bat_dau or not semester.ngay_ket_thuc:
            notes.append('Chưa thiết lập đầy đủ ngày bắt đầu/kết thúc học kỳ')
        if is_official:
            status = 'CHÍNH THỨC'
        else:
            status = 'TẠM THỜI'
        result_rows.append({
            'class_id': lop.ma_lop,
            'class_name': lop.ten_lop,
            'headcount': headcount,
            'achieved': achieved,
            'missing': missing,
            'rate': rate,
            'notes': '; '.join(notes) if notes else 'Đủ dữ liệu',
            'status': status,
            'gradebook_id': bang.ma_bang_diem if bang else None,
            'save_status': bang.trang_thai_luu if bang else None,
            'lock_status': bang.trang_thai_khoa if bang else None,
        })

    return {
        'report_date': report_date,
        'semester': semester,
        'rows': result_rows,
        'total_classes': len(result_rows),
    }


def change_lock_status(ma_bang_diem, ma_nd, lock=True):
    """UC17: ADMIN khóa/mở khóa và lưu người thực hiện + thời điểm."""
    try:
        data = _context(ma_bang_diem, admin=True)
        bang, assignment, lop, mon, hk, nam = data
        if lock:
            if bang.trang_thai_khoa == 'KHOA':
                raise GradeServiceError('Bảng điểm hiện đã khóa.')
            if bang.trang_thai_luu != 'CHINH_THUC':
                raise GradeServiceError('Bảng điểm phải được lưu chính thức trước khi khóa.')
            columns = grade_dao.get_grade_columns(ma_bang_diem)
            counts = {
                '15P': sum(1 for c in columns if c.loai_diem == '15P'),
                '1T': sum(1 for c in columns if c.loai_diem == '1T'),
                'THI': sum(1 for c in columns if c.loai_diem == 'THI'),
            }
            if not (1 <= counts['15P'] <= 5 and 1 <= counts['1T'] <= 3 and counts['THI'] == 1):
                raise GradeServiceError('Chưa đủ cơ cấu cột điểm: cần 1-5 cột 15P, 1-3 cột 1T và đúng 1 cột thi.')
            students = grade_dao.get_students_in_class(lop.ma_lop)
            if not students:
                raise GradeServiceError('Lớp chưa có học sinh, không thể khóa bảng điểm.')
            for student in students:
                for column in columns:
                    if grade_dao.get_score(column.ma_cot_diem, student.ma_hs) is None:
                        raise GradeServiceError(f'Chưa đủ điểm của học sinh {student.ho_ten}.')
            bang.trang_thai_khoa = 'KHOA'
        else:
            if bang.trang_thai_khoa != 'KHOA':
                raise GradeServiceError('Bảng điểm hiện không bị khóa.')
            bang.trang_thai_khoa = 'MO'

        bang.ma_nd_cap_nhat_trang_thai = ma_nd
        bang.thoi_diem_cap_nhat_trang_thai = datetime.now()
        grade_dao.save_changes()
        return bang
    except Exception:
        grade_dao.rollback_changes()
        raise


def get_history(ma_bang_diem):
    _context(ma_bang_diem, admin=True)
    return grade_dao.get_score_history(ma_bang_diem)
