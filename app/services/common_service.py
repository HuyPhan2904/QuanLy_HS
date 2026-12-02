from datetime import date, datetime, time
from app.dao import common_dao as dao


class CommonError(ValueError): pass


def current_rules(on_date=None):
    # Ngay tuong lai dung quy dinh da biet tai moc do; kiem tra lai khi xac nhan.
    moment = datetime.now() if on_date is None or on_date == date.today() else datetime.combine(on_date,time.max)
    row = dao.rule_at(moment)
    if row is None:
        raise CommonError('Chưa có quy định hiệu lực tại thời điểm này; cần đối chiếu dữ liệu.')
    return {k:getattr(row,k.lower()) for k in ('TUOI_TOI_THIEU','TUOI_TOI_DA','SI_SO_TOI_DA')}


def update_rules(values,actor):
    try:
        clean = {k.lower():int(str(values[k]).strip()) for k in ('TUOI_TOI_THIEU','TUOI_TOI_DA','SI_SO_TOI_DA')}
    except (ValueError,TypeError,KeyError):
        raise CommonError('Quy định phải là số nguyên.')
    if not 0 < clean['tuoi_toi_thieu'] <= clean['tuoi_toi_da'] <= 120 or not 0 < clean['si_so_toi_da'] <= 10000:
        raise CommonError('Giới hạn tuổi hoặc sĩ số không hợp lệ.')
    dao.add_rule(clean,datetime.now(),actor)
    return clean


def allocation_date(year):
    if not year or not year.ngay_bat_dau or not year.ngay_ket_thuc:
        raise CommonError('Chưa thiết lập đầy đủ ngày năm học.')
    if date.today()>year.ngay_ket_thuc:
        raise CommonError('Năm học đã kết thúc.')
    return max(date.today(),year.ngay_bat_dau)


def assessment_date(semester):
    if not semester.ngay_bat_dau or not semester.ngay_ket_thuc:
        raise CommonError('Chưa thiết lập ngày học kỳ.')
    if date.today()<semester.ngay_bat_dau:
        raise CommonError('Học kỳ chưa bắt đầu.')
    return min(date.today(),semester.ngay_ket_thuc)


def require_user(id,role):
    user=dao.get_user(id)
    if not user or not user.is_active or not user.has_role(role):
        raise CommonError('Tài khoản không có quyền thực hiện nghiệp vụ.')
    return user
