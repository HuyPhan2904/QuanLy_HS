"""UC03/04/05/11/12/13. Quy dinh, ngay hieu luc va phan lop dung chung."""
import re
import hashlib
import json
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from app.dao import student_dao as dao
from app.models import HocSinh, Lop, PhanLop, ThongTinTiepNhan, KetQuaNamHoc, YeuCauPhanLop
from app.services.common_service import current_rules, allocation_date, require_user, CommonError
from app.services.transaction import write_transaction


class StudentServiceError(ValueError): pass
GENDERS=('NAM','NU','KHAC')
RULE_LABELS={'TUOI_TOI_THIEU':'Tuổi tối thiểu','TUOI_TOI_DA':'Tuổi tối đa','SI_SO_TOI_DA':'Sĩ số tối đa'}


def get_rules(on=None):
    try: return current_rules(on)
    except CommonError as e: raise StudentServiceError(str(e)) from e


def _date_for(year):
    try: return allocation_date(year)
    except CommonError as e: raise StudentServiceError(str(e)) from e


def calculate_age(birth,on_date=None):
    on_date=on_date or date.today()
    return on_date.year-birth.year-((on_date.month,on_date.day)<(birth.month,birth.day))


def _id(value):
    if isinstance(value,bool) or not str(value).isascii() or not str(value).isdigit() or not 0<int(value)<=2147483647:
        raise StudentServiceError('Mã dữ liệu không hợp lệ.')
    return int(value)


def _clean(form,student=None):
    name=' '.join((form.get('ho_ten') or '').split()); addr=(form.get('dia_chi') or '').strip()
    gender={'Nam':'NAM','Nữ':'NU'}.get(form.get('gioi_tinh'),form.get('gioi_tinh'))
    if not name or len(name)>100 or not addr or len(addr)>255 or gender not in GENDERS:
        raise StudentServiceError('Họ tên, giới tính hoặc địa chỉ không hợp lệ.')
    try: birth=date.fromisoformat(form.get('ngay_sinh',''))
    except (TypeError,ValueError): raise StudentServiceError('Ngày sinh không hợp lệ.')
    if birth>date.today(): raise StudentServiceError('Ngày sinh không được ở tương lai.')
    # Chi kiem tra tuoi tiep nhan khi tao moi/doi ngay sinh; khong chan sua HS da qua tuoi.
    if student is None or student.ngay_sinh!=birth:
        on=student.ngay_tiep_nhan if student else date.today()
        if on is None: raise StudentServiceError('Thiếu ngày tiếp nhận cũ; cần đối chiếu hồ sơ trước khi sửa ngày sinh.')
        rules=get_rules(on)
        if not HocSinh(ngay_sinh=birth).kiem_tra_tuoi(rules['TUOI_TOI_THIEU'], rules['TUOI_TOI_DA'], on):
            raise StudentServiceError('Tuổi tại ngày tiếp nhận không phù hợp quy định.')
    phone=(form.get('so_dien_thoai') or '').strip() or None; email=(form.get('email') or '').strip() or None
    if phone and not re.fullmatch(r'[0-9+\s.\-]{8,15}',phone): raise StudentServiceError('Số điện thoại không hợp lệ.')
    if email and (len(email)>100 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email)): raise StudentServiceError('Email không hợp lệ.')
    return dict(ho_ten=name,gioi_tinh=gender,ngay_sinh=birth,dia_chi=addr,so_dien_thoai=phone,email=email)


def _score(raw):
    try: v=Decimal(str(raw).replace(',','.'))
    except (InvalidOperation,ValueError): raise StudentServiceError('Điểm không hợp lệ.')
    if not v.is_finite() or not 0<=v<=10 or v.as_tuple().exponent < -1: raise StudentServiceError('Điểm từ 0 đến 10, tối đa một chữ số thập phân.')
    return v


def _intake_data(form):
    prior = None
    year=dao.get_year(_id(form.get('ma_nam_hoc'))); block=dao.get_block(_id(form.get('ma_khoi')))
    _date_for(year)
    if not block or block.ten_khoi not in ('10','11','12'): raise StudentServiceError('Khối không hợp lệ.')
    grade=int(block.ten_khoi); kind=1 if grade==10 else 2
    method=form.get('phuong_thuc'); old=(form.get('truong_cu') or '').strip()
    kw=dict(loai_tiep_nhan=kind,ngay_tiep_nhan=date.today(),ma_nam_hoc=year.ma_nam_hoc,ma_khoi=block.ma_khoi)
    if kind==1:
        if method not in ('THI_TUYEN','XET_HOC_BA'): raise StudentServiceError('Chọn phương thức tuyển sinh.')
        kw.update(phuong_thuc=method,diem_xet_tuyen=_score(form.get('diem_xet_tuyen')))
    else:
        if not old or len(old)>150: raise StudentServiceError('Nhập trường cũ.')
        kw.update(truong_cu=old)
        prev=dao.get_year(_id(form.get('ma_nam_hoc_truoc')))
        earlier = [n for n in dao.list_years() if n.ngay_ket_thuc and n.ngay_ket_thuc < year.ngay_bat_dau]
        if not prev or not earlier or prev.ma_nam_hoc != max(earlier, key=lambda n: n.ngay_ket_thuc).ma_nam_hoc:
            raise StudentServiceError('Chọn năm học liền trước năm tiếp nhận.')
        conduct=form.get('ket_qua_ren_luyen')
        if conduct not in ('TOT','KHA','DAT','CHUA_DAT'): raise StudentServiceError('Chọn kết quả rèn luyện năm trước.')
        average=_score(form.get('diem_tb_ca_nam'))
        if average<5 or conduct=='CHUA_DAT': raise StudentServiceError('Kết quả năm trước chưa đủ điều kiện lên khối đã chọn.')
        prior = dict(ma_nam_hoc=prev.ma_nam_hoc,khoi_hoc=grade-1,diem_tb_ca_nam=average,ket_qua_ren_luyen=conduct,ket_qua_len_lop='DUOC_LEN_LOP')
    return kw, prior


def create_student(form):
    with write_transaction():
        data=_clean(form)
        if dao.find_duplicate_student(data['ho_ten'],data['ngay_sinh']): raise StudentServiceError('Hồ sơ trùng họ tên và ngày sinh.')
        s=HocSinh(**data,ngay_tiep_nhan=date.today(),trang_thai='CHO_PHAN_LOP'); dao.add(s); dao.flush()
        intake, prior = _intake_data(form)
        s.thong_tin_tiep_nhan = ThongTinTiepNhan(**intake)
        if prior:
            dao.add(KetQuaNamHoc(ma_hs=s.ma_hs, **prior))
    return s


def preview_student(form):
    """UC03: kiểm tra và hiển thị, không thêm hay sửa bản ghi."""
    data = _clean(form)
    if dao.find_duplicate_student(data['ho_ten'], data['ngay_sinh']):
        raise StudentServiceError('Hồ sơ trùng họ tên và ngày sinh.')
    intake, prior = _intake_data(form)
    return {'student':data, 'intake':intake, 'prior':prior,
            'year':dao.get_year(intake['ma_nam_hoc']).ten_nam_hoc,
            'grade':dao.get_block(intake['ma_khoi']).ten_khoi,
            'previous_year':dao.get_year(prior['ma_nam_hoc']).ten_nam_hoc if prior else None}


def get_student_or_error(id):
    s=dao.get_student(id)
    if not s: raise StudentServiceError('Không tìm thấy học sinh.')
    return s


def update_student(id,form):
    with write_transaction():
        s=get_student_or_error(id); data=_clean(form,s)
        if dao.find_duplicate_student(data['ho_ten'],data['ngay_sinh'],id): raise StudentServiceError('Hồ sơ bị trùng.')
        for k,v in data.items(): setattr(s,k,v)


def list_students(keyword=None, current_classes=None):
    if current_classes is None:
        current_classes = dao.current_class_map(date.today())
    def status(student):
        if student.trang_thai not in ('CHO_PHAN_LOP', 'DANG_HOC'):
            return student.trang_thai
        return 'DANG_HOC' if student.ma_hs in current_classes else 'CHO_PHAN_LOP'
    return [(s, calculate_age(s.ngay_sinh) if s.ngay_sinh else None, status(s))
            for s in dao.search_students(keyword)]


def current_classes_for_display():
    return dao.current_class_map(date.today())


def delete_student(id):
    with write_transaction():
        s=get_student_or_error(id)
        if dao.student_has_placement(id) or dao.student_has_scores(id) or dao.all_results(id): raise StudentServiceError('Hồ sơ có dữ liệu liên quan, không thể xóa.')
        dao.delete(s)


def get_class_or_error(id):
    row=dao.get_class(id)
    if not row: raise StudentServiceError('Không tìm thấy lớp.')
    return row


def _name(raw):
    val=' '.join((raw or '').split())
    if not val or len(val)>30: raise StudentServiceError('Tên lớp từ 1 đến 30 ký tự.')
    return val


def create_class(form):
    with write_transaction():
        y=dao.get_year(_id(form.get('ma_nam_hoc'))); k=dao.get_block(_id(form.get('ma_khoi'))); _date_for(y)
        if not k: raise StudentServiceError('Khối không tồn tại.')
        name=_name(form.get('ten_lop'))
        if dao.find_class_by_name(name,y.ma_nam_hoc): raise StudentServiceError('Tên lớp đã tồn tại.')
        l=Lop(ten_lop=name,ma_nam_hoc=y.ma_nam_hoc,ma_khoi=k.ma_khoi); dao.add(l)
    return l


def rename_class(id,form):
    with write_transaction():
        l=get_class_or_error(id); _date_for(dao.get_year(l.ma_nam_hoc)); name=_name(form.get('ten_lop'))
        if dao.find_class_by_name(name,l.ma_nam_hoc,id): raise StudentServiceError('Tên lớp đã tồn tại.')
        l.ten_lop=name


def delete_class(id):
    with write_transaction():
        l=get_class_or_error(id); _date_for(dao.get_year(l.ma_nam_hoc))
        if len(dao.list_classes(l.ma_nam_hoc,l.ma_khoi))<=1: raise StudentServiceError('Mỗi khối phải còn ít nhất một lớp.')
        if dao.placements_for_class(id) or dao.class_has_assignments(id): raise StudentServiceError('Lớp có lịch sử hoặc phân công, không thể xóa.')
        dao.delete(l)


def list_classes_with_size(year=None,grade=None,on=None):
    rules=get_rules(on); years={y.ma_nam_hoc:y.ten_nam_hoc for y in dao.list_years()}; blocks={b.ma_khoi:b.ten_khoi for b in dao.list_blocks()}
    sizes=dao.class_size_map(year,on)
    return [dict(lop=l,nam_hoc=years.get(l.ma_nam_hoc),khoi=blocks.get(l.ma_khoi),si_so=sizes.get(l.ma_lop,0),cho_trong=max(0,rules['SI_SO_TOI_DA']-sizes.get(l.ma_lop,0))) for l in dao.list_classes(year,grade)],rules


def roster_date(year):
    if not year or not year.ngay_bat_dau or not year.ngay_ket_thuc:
        raise StudentServiceError('Chưa đủ ngày năm học; hãy đối chiếu lịch.')
    return min(max(date.today(), year.ngay_bat_dau), year.ngay_ket_thuc)


def _capacity_for_display(on):
    try:
        return get_rules(on)['SI_SO_TOI_DA']
    except StudentServiceError:
        return None


def get_class_detail(id):
    l = get_class_or_error(id)
    on = roster_date(dao.get_year(l.ma_nam_hoc))
    return l, dao.students_in_class(id, on), _capacity_for_display(on)


def allocation_result(year, grade, on=None):
    y = dao.get_year(year)
    if not y or not dao.get_block(grade):
        raise StudentServiceError('Năm học hoặc khối không tồn tại.')
    on = on or roster_date(y)
    if not y.ngay_bat_dau or not y.ngay_ket_thuc or not y.ngay_bat_dau <= on <= y.ngay_ket_thuc:
        raise StudentServiceError('Ngày xem danh sách không thuộc năm học.')
    return {'on':on, 'year':y.ten_nam_hoc, 'grade':dao.get_block(grade).ten_khoi,
            'rows':[{'lop':l,'students':dao.students_in_class(l.ma_lop,on)} for l in dao.list_classes(year,grade)]}



def eligible_students(year,grade):
    y=dao.get_year(year); b=dao.get_block(grade); _date_for(y)
    if not b: raise StudentServiceError('Khối không tồn tại.')
    previous=[x for x in dao.list_years() if x.ngay_ket_thuc and x.ngay_ket_thuc<y.ngay_bat_dau]
    prev=max(previous,key=lambda x:x.ngay_ket_thuc) if previous else None
    out=[]
    for s in dao.search_students():
        if s.trang_thai in ('THOI_HOC','CHUYEN_TRUONG','TOT_NGHIEP','TAM_NGHI') or dao.placements_in_year(s.ma_hs,year): continue
        t=s.thong_tin_tiep_nhan
        if t and t.ma_nam_hoc==year and t.ma_khoi==grade: out.append(s); continue
        result=dao.get_result(s.ma_hs,prev.ma_nam_hoc) if prev else None
        if result and result.ket_qua_len_lop in ('DUOC_LEN_LOP','KHONG_DUOC_LEN_LOP') and result.khoi_hoc+int(result.ket_qua_len_lop=='DUOC_LEN_LOP')==int(b.ten_khoi): out.append(s)
    return out


def _peak_load(lop,on):
    # Kiem tra ca cac phan lop tuong lai da luu, khong chi ngay hien tai.
    placements=dao.placements_for_class(lop.ma_lop)
    points={on}|{p.tu_ngay for p in placements if p.tu_ngay and p.tu_ngay>=on}
    return max((len({p.ma_hs for p in placements if (p.tu_ngay is None or p.tu_ngay<=d) and (p.den_ngay is None or p.den_ngay>=d)}) for d in points),default=0)


def propose_allocation(year,grade,student_ids,class_ids=None):
    on=_date_for(dao.get_year(year)); rules=get_rules(on); capacity=rules['SI_SO_TOI_DA']
    classes=[l for l in dao.list_classes(year,grade) if not class_ids or l.ma_lop in class_ids]
    if not classes: raise StudentServiceError('Chưa có lớp phù hợp. Hãy thiết lập lớp.')
    students=[s for s in eligible_students(year,grade) if s.ma_hs in student_ids]
    if not students or len(students)!=len(set(student_ids)): raise StudentServiceError('Học sinh đã chọn không còn đủ điều kiện.')
    students.sort(key=lambda s:(s.ho_ten.casefold().split()[-1],s.ho_ten.casefold(),s.ma_hs))
    loads={l.ma_lop:_peak_load(l,on) for l in classes}; initial=dict(loads); assigned=[]; unassigned=[]
    for s in students:
        available=[l for l in classes if loads[l.ma_lop]<capacity]
        if not available: unassigned.append(s); continue
        l=min(available,key=lambda x:(loads[x.ma_lop],x.ten_lop,x.ma_lop)); loads[l.ma_lop]+=1; assigned.append((s,l))
    snapshot=dict(year=year,grade=grade,on=on.isoformat(),capacity=capacity,students=sorted(set(student_ids)),classes=sorted(initial),loads=initial,pairs=[[s.ma_hs,l.ma_lop] for s,l in assigned])
    version=hashlib.sha256(json.dumps(snapshot,sort_keys=True).encode()).hexdigest()
    return dict(assigned=assigned,unassigned=unassigned,load={l:loads[l.ma_lop] for l in classes},capacity=capacity,snapshot=snapshot,version=version)


def confirm_allocation(snapshot,version,request_id,actor,pairs=None):
    pairs=snapshot['pairs'] if pairs is None else pairs
    digest=hashlib.sha256(json.dumps([snapshot,version,pairs],sort_keys=True).encode()).hexdigest()
    with write_transaction():
        try: require_user(actor,'GIAO_VU')
        except CommonError as error: raise StudentServiceError(str(error)) from error
        old=dao.get_request(request_id)
        if old:
            if old.ma_nd!=actor or old.noi_dung_hash!=digest: raise StudentServiceError('Mã yêu cầu đã được dùng cho nội dung khác.')
            return old.so_hoc_sinh
        result=propose_allocation(snapshot['year'],snapshot['grade'],snapshot['students'],snapshot['classes'])
        if result['version']!=version: raise StudentServiceError('Dữ liệu thay đổi. Hãy tạo đề xuất mới.')
        if not pairs or len({tuple(p) for p in pairs})!=len(pairs) or any(p not in snapshot['pairs'] for p in pairs): raise StudentServiceError('Danh sách xác nhận không hợp lệ.')
        on=date.fromisoformat(snapshot['on'])
        for sid,lid in pairs:
            dao.add(PhanLop(ma_hs=sid,ma_lop=lid,tu_ngay=on))
            if on<=date.today(): dao.get_student(sid).trang_thai='DANG_HOC'
        dao.add(YeuCauPhanLop(ma_yeu_cau=request_id,ma_nd=actor,noi_dung_hash=digest,so_hoc_sinh=len(pairs),
                             ma_nam_hoc=snapshot['year'],ma_khoi=snapshot['grade'],ngay_hieu_luc=on))
    return len(pairs)


def move_options():
    """Chi cung cap lua chon hien tai; move_student van kiem tra lai khi luu."""
    on = date.today()
    years = [y for y in dao.list_years() if y.ngay_bat_dau and y.ngay_ket_thuc
             and y.ngay_bat_dau <= on <= y.ngay_ket_thuc]
    classes, students = [], []
    capacity = get_rules(on)['SI_SO_TOI_DA'] if years else 0
    for year in years:
        sizes = dao.class_size_map(year.ma_nam_hoc, on)
        for lop in dao.list_classes(year.ma_nam_hoc):
            classes.append(dict(lop=lop, size=sizes.get(lop.ma_lop, 0),
                                capacity=capacity,
                                available=_peak_load(lop, on) < capacity))
        for student, class_id in dao.move_candidates(year.ma_nam_hoc, on):
            students.append(dict(student=student, class_id=class_id))
    return dict(years=years, blocks=dao.list_blocks(), classes=classes, students=students)


def move_student(sid,lid):
    with write_transaction():
        s=get_student_or_error(sid); new=get_class_or_error(lid); year=dao.get_year(new.ma_nam_hoc); on=_date_for(year)
        if on!=date.today(): raise StudentServiceError('Chỉ chuyển lớp trong năm học đang diễn ra.')
        old=dao.get_placement_in_year(sid,new.ma_nam_hoc,on)
        if not old or old.ma_lop==lid: raise StudentServiceError('Học sinh chưa có lớp hoặc đã ở lớp đích.')
        prev=get_class_or_error(old.ma_lop)
        if prev.ma_khoi!=new.ma_khoi: raise StudentServiceError('Chỉ chuyển lớp cùng khối.')
        if old.tu_ngay and old.tu_ngay>=on: raise StudentServiceError('Không chuyển hai lần trong cùng ngày; cần xác nhận điều chỉnh hồ sơ.')
        if any(p.tu_ngay and p.tu_ngay>on for p in dao.placements_in_year(sid,new.ma_nam_hoc)): raise StudentServiceError('Đã có lịch phân lớp tương lai.')
        if _peak_load(new,on)>=get_rules(on)['SI_SO_TOI_DA']: raise StudentServiceError('Lớp đích đã đủ sĩ số.')
        if old.tu_ngay is None:
            raise StudentServiceError('Cần đối chiếu ngày phân lớp cũ trước khi chuyển.')
        old.ket_thuc_phan_lop(on-timedelta(days=1))
        dao.add(PhanLop(ma_hs=sid,ma_lop=lid,tu_ngay=on)); s.trang_thai='DANG_HOC'
    return s,prev,new


def record_year_result(sid,form):
    """Nhap ket qua da duoc nha truong xac nhan, khong tu suy dien diem."""
    with write_transaction():
        s=get_student_or_error(sid); y=dao.get_year(_id(form.get('ma_nam_hoc')))
        if not y or not y.ngay_ket_thuc or y.ngay_ket_thuc>=date.today(): raise StudentServiceError('Chỉ xác nhận năm học đã kết thúc.')
        p=dao.get_placement_in_year(sid,y.ma_nam_hoc,y.ngay_ket_thuc)
        if not p: raise StudentServiceError('Không xác định được lớp cuối năm.')
        grade=int(dao.get_block(dao.get_class(p.ma_lop).ma_khoi).ten_khoi); score=_score(form.get('diem_tb_ca_nam')); conduct=form.get('ket_qua_ren_luyen')
        if conduct not in ('TOT','KHA','DAT','CHUA_DAT'): raise StudentServiceError('Kết quả rèn luyện không hợp lệ.')
        if dao.get_result(sid,y.ma_nam_hoc): raise StudentServiceError('Kết quả đã được xác nhận; cần đối chiếu trước khi sửa.')
        passed=score>=5 and conduct!='CHUA_DAT'
        dao.add(KetQuaNamHoc(ma_hs=sid,ma_nam_hoc=y.ma_nam_hoc,khoi_hoc=grade,diem_tb_ca_nam=score,ket_qua_ren_luyen=conduct,ket_qua_len_lop='DUOC_LEN_LOP' if passed else 'KHONG_DUOC_LEN_LOP'))
        if grade==12 and passed: s.trang_thai='TOT_NGHIEP'


def list_years(): return dao.list_years()
def list_blocks(): return dao.list_blocks()
def list_classes(): return dao.list_classes()
def search_students(): return dao.search_students()
def get_allocation_date(year): return _date_for(dao.get_year(year))
def allocation_saved(request_id):
    return dao.get_request(request_id) is not None


def allocation_status(request_id, actor):
    from uuid import UUID
    try:
        require_user(actor, 'GIAO_VU')
        request_id = str(UUID(request_id))
    except (CommonError, ValueError, TypeError, AttributeError) as error:
        raise StudentServiceError('Mã yêu cầu không hợp lệ hoặc không đủ quyền.') from error
    row = dao.get_request(request_id)
    if row and row.ma_nd == actor:
        return {'saved':True, 'count':row.so_hoc_sinh, 'year':row.ma_nam_hoc, 'grade':row.ma_khoi, 'on':row.ngay_hieu_luc}
    return {'saved':False, 'count':None}


def effective_status(student,on=None):
    """Trang thai cho phan lop/di hoc suy ra theo ngay; trang thai hanh chinh giu nguyen."""
    if student.trang_thai not in ('CHO_PHAN_LOP','DANG_HOC'): return student.trang_thai
    return 'DANG_HOC' if dao.current_placement(student.ma_hs,on or date.today()) else 'CHO_PHAN_LOP'


def legacy_student_data(sid):
    return get_student_or_error(sid),dao.all_placements(sid)


def reconcile_intake(sid,form):
    """Chi bo sung pham vi/ngay thieu tu ho so da doi chieu, khong gia lap ket qua."""
    if form.get('verified')!='yes': raise StudentServiceError('Cần xác nhận đã đối chiếu hồ sơ thực tế.')
    with write_transaction():
        s=get_student_or_error(sid); t=s.thong_tin_tiep_nhan
        if t and t.ma_nam_hoc and t.ma_khoi and s.ngay_tiep_nhan: raise StudentServiceError('Hồ sơ đã đủ phạm vi tiếp nhận.')
        y=dao.get_year(_id(form.get('ma_nam_hoc'))); k=dao.get_block(_id(form.get('ma_khoi')))
        if not y or not k or k.ten_khoi not in ('10','11','12'): raise StudentServiceError('Năm học hoặc khối không hợp lệ.')
        try: on=date.fromisoformat(form.get('ngay_tiep_nhan',''))
        except (ValueError,TypeError): raise StudentServiceError('Ngày tiếp nhận không hợp lệ.')
        if on>date.today() or (y.ngay_ket_thuc and on>y.ngay_ket_thuc): raise StudentServiceError('Ngày tiếp nhận không thuộc phạm vi hồ sơ.')
        if (s.ngay_tiep_nhan and s.ngay_tiep_nhan!=on) or (t and t.ngay_tiep_nhan!=on): raise StudentServiceError('Không được thay đổi ngày tiếp nhận đã lưu.')
        if t is None:
            # Khong tu tao diem xet tuyen/diem nam truoc; ghi phan thong tin da duoc xac nhan.
            t=ThongTinTiepNhan(loai_tiep_nhan=1 if k.ten_khoi=='10' else 2,ngay_tiep_nhan=on); s.thong_tin_tiep_nhan=t
        if (t.ma_nam_hoc and t.ma_nam_hoc!=y.ma_nam_hoc) or (t.ma_khoi and t.ma_khoi!=k.ma_khoi): raise StudentServiceError('Không ghi đè phạm vi tiếp nhận đã lưu.')
        t.ma_nam_hoc=y.ma_nam_hoc; t.ma_khoi=k.ma_khoi; s.ngay_tiep_nhan=on


def reconcile_placement(sid,form):
    if form.get('verified')!='yes': raise StudentServiceError('Cần xác nhận ngày hiệu lực theo hồ sơ thực tế.')
    with write_transaction():
        p=dao.get_placement(_id(form.get('ma_phan_lop')))
        if not p or p.ma_hs!=sid or p.tu_ngay is not None: raise StudentServiceError('Chỉ bổ sung ngày bắt đầu còn thiếu.')
        l=dao.get_class(p.ma_lop); y=dao.get_year(l.ma_nam_hoc)
        try: on=date.fromisoformat(form.get('tu_ngay',''))
        except (ValueError,TypeError): raise StudentServiceError('Ngày hiệu lực không hợp lệ.')
        if not y.ngay_bat_dau or not y.ngay_ket_thuc or not y.ngay_bat_dau<=on<=y.ngay_ket_thuc or (p.den_ngay and on>p.den_ngay): raise StudentServiceError('Ngày phải nằm trong năm học và khoảng phân lớp.')
        for other in dao.placements_in_year(sid,y.ma_nam_hoc):
            if other.ma_phan_lop!=p.ma_phan_lop and (other.den_ngay is None or other.den_ngay>=on) and (p.den_ngay is None or other.tu_ngay is None or other.tu_ngay<=p.den_ngay): raise StudentServiceError('Khoảng phân lớp trùng. Cần đối chiếu trước khi bổ sung.')
        p.tu_ngay=on
