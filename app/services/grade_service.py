"""UC06/07/08/17 - quy tac diem, lich su va phan cong dong nhat."""
from datetime import date,datetime
from decimal import Decimal,ROUND_HALF_UP
from hashlib import sha256
from app.models import Diem,LichSuDiem,LichSuKhoaBangDiem,KetQuaMonHoc,YeuCauLuuDiem
import json
from uuid import UUID
from app.dao import grade_dao as dao, student_dao
from app.services.grade_validation import validate_grade_score,GradeValidationError
from app.services.common_service import assessment_date,require_user,CommonError
from app.services.transaction import write_transaction


class GradeServiceError(ValueError): pass
LIMITS={'15P':(5,1),'1T':(3,2),'THI':(1,3)}


def _user(id,role):
    try: return require_user(id,role)
    except CommonError as e: raise GradeServiceError(str(e)) from e

def _on(hk):
    try: return assessment_date(hk)
    except CommonError as e: raise GradeServiceError(str(e)) from e

def _assignment(pc,lop,mon,hk,actor=None,admin=False):
    if pc.ma_hk!=hk.ma_hk or lop.ma_nam_hoc!=hk.ma_nam_hoc: raise GradeServiceError('Năm học lớp không khớp học kỳ.')
    link=dao.common_dao.get_subject_link(lop.ma_khoi,mon.ma_mon,lop.ma_nam_hoc)
    if not link or link.trang_thai!='DANG_AP_DUNG' or link.ma_ap_dung!=pc.ma_ap_dung: raise GradeServiceError('Môn học không áp dụng cho khối và năm học này.')
    if actor is not None:
        _user(actor,'ADMIN' if admin else 'GIAO_VIEN')
        if not admin and pc.ma_nd!=actor: raise GradeServiceError('Bạn không được phân công bảng điểm này.')

def _context(id,actor=None,admin=False):
    row=dao.get_gradebook_context(id)
    if not row: raise GradeServiceError('Không tìm thấy bảng điểm.')
    book,pc,lop,mon,hk,nam=row; _assignment(pc,lop,mon,hk,actor,admin); return row

def _display_score(value):
    d=Decimal(value)
    return format(d.quantize(Decimal('0.1')) if d==d.quantize(Decimal('0.1')) else d,'f')

def _roster(lop,hk): return dao.get_students_in_class_at_date(lop.ma_lop,_on(hk))
def _roster_version(students): return sha256(','.join(map(str,sorted(s.ma_hs for s in students))).encode()).hexdigest()
def _check_version(book,version,students=None,roster_version=None):
    if version is not None and (type(version) is not int or version!=book.phien_ban): raise GradeServiceError('Bảng điểm đã thay đổi, hãy tải lại.')
    if roster_version is not None and roster_version!=_roster_version(students): raise GradeServiceError('Danh sách học sinh đã thay đổi, hãy tải lại.')
def _check_columns(cols):
    counts={kind:0 for kind in LIMITS}
    for c in cols:
        if c.loai_diem not in LIMITS or c.he_so!=LIMITS[c.loai_diem][1]: raise GradeServiceError('Cơ cấu cột điểm không hợp lệ.')
        counts[c.loai_diem]+=1
    if any(not 1<=counts[k]<=v[0] for k,v in LIMITS.items()): raise GradeServiceError('Chưa đủ cơ cấu cột điểm: cần 1–5 cột 15P, 1–3 cột 1T, đúng 1 cột thi.')

def list_teacher_options(ma_nd):
    _user(ma_nd,'GIAO_VIEN'); return dao.get_teacher_assignments(ma_nd),dao.get_semesters()

def get_gradebook_data(ma_phan_cong,ma_hk,ma_nd,admin=False):
    row=dao.get_assignment_context(ma_phan_cong,ma_hk)
    if not row: raise GradeServiceError('Lớp, môn học hoặc học kỳ không hợp lệ.')
    pc,lop,mon,hk,nam=row; _assignment(pc,lop,mon,hk,ma_nd,admin); students=_roster(lop,hk)
    book=dao.get_gradebook(ma_phan_cong,ma_hk); cols=dao.get_grade_columns(book.ma_bang_diem) if book else []
    scores=dao.get_scores_by_gradebook(book.ma_bang_diem) if book else []
    hints={str(s.ma_hs):[dict(lop=l.ten_lop,loai_diem=c.loai_diem,lan_thu=c.lan_thu,gia_tri=str(d.gia_tri)) for l,c,d in dao.transfer_scores(s.ma_hs,lop.ma_lop,mon.ma_mon,hk.ma_hk,nam.ma_nam_hoc,_on(hk))] for s in students}
    averages = {str(s.ma_hs): _average_for_student(s.ma_hs, cols) for s in students}
    return dict(averages=averages,gradebook=book,assignment=pc,**{'class':lop},subject=mon,semester=hk,school_year=nam,students=students,columns=cols,scores={f'{d.ma_hs}:{d.ma_cot_diem}':_display_score(d.gia_tri) for d in scores},roster_version=_roster_version(students),transfer_hints=hints)


def _get_or_create_gradebook(pc,hk):
    row=dao.get_gradebook(pc,hk)
    return row or dao.create_default_gradebook(pc,hk)


def add_column(pc,hk,actor,kind,version=None):
    with write_transaction():
        ctx=dao.get_assignment_context(pc,hk)
        if not ctx: raise GradeServiceError('Không tìm thấy phân công hoặc học kỳ.')
        p,lop,mon,sem,nam=ctx; _assignment(p,lop,mon,sem,actor); _on(sem)
        if kind not in LIMITS: raise GradeServiceError('Loại cột điểm không hợp lệ.')
        book=_get_or_create_gradebook(pc,hk); _check_version(book,version)
        if book.trang_thai_khoa=='KHOA': raise GradeServiceError('Bảng điểm đã khóa.')
        cols=[c for c in dao.get_grade_columns(book.ma_bang_diem) if c.loai_diem==kind]
        if len(cols)>=LIMITS[kind][0]: raise GradeServiceError('Đã đạt số cột tối đa.')
        used={c.lan_thu for c in cols}; attempt=next(i for i in range(1,LIMITS[kind][0]+1) if i not in used)
        dao.create_grade_column(book.ma_bang_diem,kind,attempt,LIMITS[kind][1]); book.trang_thai_luu='TAM'; book.phien_ban+=1
    return book.ma_bang_diem


def save_scores(id,actor,entries,official=False,version=None,roster_version=None):
    if type(official) is not bool or not isinstance(entries,list): raise GradeServiceError('Dữ liệu lưu điểm không hợp lệ.')
    with write_transaction():
        book,pc,lop,mon,hk,nam=_context(id,actor)
        if book.trang_thai_khoa=='KHOA': raise GradeServiceError('Bảng điểm đã khóa.')
        students=_roster(lop,hk); cols=dao.get_grade_columns(id); _check_version(book,version,students,roster_version); _check_columns(cols)
        if not students: raise GradeServiceError('Lớp chưa có học sinh.')
        _save_entries(book,students,cols,actor,entries,official)
    return {'message':'Lưu điểm thành công.','status':book.trang_thai_luu,'phien_ban':book.phien_ban}



def _strict_id(value):
    if type(value) is int and value>0: return value
    if isinstance(value,str) and value.isascii() and value.isdigit() and int(value)>0: return int(value)
    raise ValueError('ID khong hop le')


def _save_entries(book,students,cols,actor,entries,official):
    student_ids={s.ma_hs for s in students}; col_ids={c.ma_cot_diem for c in cols}; seen=set()
    for item in entries:
        try:
            sid=_strict_id(item['ma_hs']); cid=_strict_id(item['ma_cot_diem'])
        except (KeyError,TypeError,ValueError): raise GradeServiceError('Mã học sinh hoặc cột điểm không hợp lệ.')
        if sid not in student_ids or cid not in col_ids: raise GradeServiceError('Học sinh hoặc cột điểm không thuộc bảng điểm này.')
        if (sid,cid) in seen: raise GradeServiceError('Dữ liệu có ô điểm bị lặp.')
        seen.add((sid,cid)); val=validate_grade_score(item.get('gia_tri'),True)
        # O trong khong xoa diem da luu; khong bien thanh 0.
        old=dao.get_score(cid,sid)
        if val is None:
            if old is not None:
                raise GradeServiceError('Ô đã có điểm: hãy nhập điểm sửa hợp lệ, không bỏ trống để xóa lịch sử.')
            continue
        if old is None:
            old=Diem(ma_cot_diem=cid,ma_hs=sid,gia_tri=val,ma_nd=actor); dao.add_score(old); dao.flush(); dao.add_score_history(LichSuDiem(ma_diem=old.ma_diem,ma_nd=actor,diem_cu=None,diem_moi=val))
        elif old.gia_tri!=val:
            previous=old.gia_tri; old.gia_tri=val; old.ma_nd=actor; old.nhap_luc=datetime.now(); dao.add_score_history(LichSuDiem(ma_diem=old.ma_diem,ma_nd=actor,diem_cu=previous,diem_moi=val))
    dao.flush()
    if official and any(_average_for_student(s.ma_hs,cols) is None for s in students): raise GradeServiceError('Chưa nhập đủ điểm cho tất cả học sinh.')
    dao.ensure_subject_results(book.ma_bang_diem, students)
    book.trang_thai_luu='CHINH_THUC' if official else 'TAM'; book.phien_ban+=1


def _average_for_student(sid, cols):
    return KetQuaMonHoc.tinh_trung_binh((c, dao.get_score(c.ma_cot_diem, sid)) for c in cols)


def get_report(id):
    row=_context(id); book,pc,lop,mon,hk,nam=row; students=_roster(lop,hk); cols=dao.get_grade_columns(id)
    rows=[]
    for s in students:
        avg=_average_for_student(s.ma_hs,cols); rows.append(dict(student=s,average=avg,complete=avg is not None))
    complete=sum(r['complete'] for r in rows); passed=sum(r['complete'] and r['average']>=5 for r in rows)
    return dict(context=row,columns=cols,rows=rows,total=len(rows),complete=complete,incomplete=len(rows)-complete,passed=passed,not_passed=complete-passed)

def get_report_options(): return dict(years=dao.get_report_years(),subjects=dao.get_subjects())
def get_report_semesters(year): return dao.get_report_semesters(year)

def get_class_report(year,hk_id,mon):
    if not year or not hk_id or not mon: raise GradeServiceError('Vui lòng chọn năm học, học kỳ và môn học.')
    hk=dao.get_semester(hk_id)
    if not hk or hk.ma_nam_hoc!=year: raise GradeServiceError('Học kỳ không thuộc năm học đã chọn.')
    on=_on(hk); classes=dao.get_classes_for_subject(year,mon)
    if not classes: raise GradeServiceError('Không có lớp nào áp dụng môn học trong năm học này.')
    rows=[]
    for l,k in classes:
        pc=dao.get_assignment_for_class_subject(l.ma_lop,mon,hk_id); book=dao.get_gradebook(pc.ma_phan_cong,hk_id) if pc else None
        students=_roster(l,hk); cols=dao.get_grade_columns(book.ma_bang_diem) if book else []; avgs=[_average_for_student(s.ma_hs,cols) for s in students]; n=len(students); missing=avgs.count(None); passed=sum(v is not None and v>=5 for v in avgs)
        unknown=dao.has_unknown_roster_dates(l.ma_lop,on)
        rate=(Decimal(passed)*100/n).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP) if n and not missing and not unknown else None
        official=bool(n and not missing and not unknown and date.today()>hk.ngay_ket_thuc and book and book.trang_thai_khoa=='KHOA'); notes=[]
        if not book: notes.append('Chưa có bảng điểm')
        if not n: notes.append('Sĩ số bằng 0')
        if missing: notes.append(f'{missing} học sinh thiếu điểm hoặc điểm cần đối chiếu')
        if unknown: notes.append('Chưa đối chiếu ngày hiệu lực của phân lớp cũ')
        if not official: notes.append('Báo cáo tạm thời')
        rows.append(dict(class_id=l.ma_lop,class_name=l.ten_lop,headcount=n,achieved=passed,missing=missing,rate=rate,notes='; '.join(notes) or 'Đủ dữ liệu',status='CHÍNH THỨC' if official else 'TẠM THỜI',gradebook_id=book.ma_bang_diem if book else None,save_status=book.trang_thai_luu if book else None,lock_status=book.trang_thai_khoa if book else None))
    return dict(report_date=on,semester=hk,rows=rows,total_classes=len(rows))


def change_lock_status(id,actor,lock=True):
    if type(lock) is not bool: raise GradeServiceError('Trạng thái khóa không hợp lệ.')
    with write_transaction():
        book,pc,lop,mon,hk,nam=_context(id,actor,True)
        if lock:
            if book.trang_thai_khoa=='KHOA': raise GradeServiceError('Bảng điểm hiện đã khóa.')
            if book.trang_thai_luu!='CHINH_THUC': raise GradeServiceError('Bảng điểm phải được lưu chính thức trước khi khóa.')
            cols=dao.get_grade_columns(id); _check_columns(cols); students=_roster(lop,hk)
            if not students: raise GradeServiceError('Lớp chưa có học sinh, không thể khóa.')
            if dao.has_unknown_roster_dates(lop.ma_lop,_on(hk)): raise GradeServiceError('Cần đối chiếu ngày hiệu lực phân lớp cũ trước khi khóa.')
            if any(_average_for_student(s.ma_hs,cols) is None for s in students): raise GradeServiceError('Chưa đủ điểm hợp lệ.')
        elif book.trang_thai_khoa!='KHOA': raise GradeServiceError('Bảng điểm hiện không bị khóa.')
        book.khoa() if lock else book.mo_khoa()
        book.ma_nd_cap_nhat_trang_thai=actor; book.thoi_diem_cap_nhat_trang_thai=datetime.now(); book.phien_ban+=1
        dao.add_lock_history(LichSuKhoaBangDiem(ma_bang_diem=id,ma_nd=actor,trang_thai=book.trang_thai_khoa,thoi_diem=book.thoi_diem_cap_nhat_trang_thai))
    return book

def get_history(id): _context(id); return dao.get_score_history(id)


def annual_averages(class_id,actor):
    """UC07: danh sach lop HK2, diem TB cac mon HK1/HK2 tai lop cua HS o tung moc."""
    _user(actor,'GIAO_VIEN'); l=dao.get_class(class_id)
    if not l or not any(p.ma_lop==class_id for p,_,_ in dao.get_teacher_assignments(actor)): raise GradeServiceError('Bạn không được phân công lớp này.')
    sems=dao.get_report_semesters(l.ma_nam_hoc); hk={h.ten_hk:h for h in sems}
    if set(hk)!= {'HK1','HK2'}: raise GradeServiceError('Năm học chưa đủ hai học kỳ.')
    # Chua den HK2: su dung lop hien tai va de trong HK2.
    year=dao.common_dao.get_year(l.ma_nam_hoc); target=hk['HK2']; on=min(date.today(),target.ngay_ket_thuc) if target.ngay_ket_thuc else date.today()
    students=dao.get_students_in_class_at_date(class_id,on); rows=[]
    for s in students:
        values=[]; subjects_by_sem=[]
        for key in ('HK1','HK2'):
            h=hk[key]; avg=None; by_subject={}
            if h.ngay_bat_dau and h.ngay_ket_thuc and date.today()>=h.ngay_bat_dau:
                p=student_dao.get_placement_in_year(s.ma_hs,l.ma_nam_hoc,_on(h))
                if p:
                    own=dao.get_class(p.ma_lop); links=dao.get_applied_subjects(own.ma_khoi,l.ma_nam_hoc)
                    for link in links:
                        assignment=dao.get_assignment_for_class_subject(own.ma_lop,link.ma_mon,h.ma_hk); book=dao.get_gradebook(assignment.ma_phan_cong,h.ma_hk) if assignment else None
                        by_subject[link.ma_mon]=_average_for_student(s.ma_hs,dao.get_grade_columns(book.ma_bang_diem)) if book else None
                    if by_subject and all(v is not None for v in by_subject.values()): avg=(sum(by_subject.values())/len(by_subject)).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)
            values.append(avg); subjects_by_sem.append(by_subject)
        # BR-07: diem mon ca nam = (HK1 + 2 HK2)/3, lam tron; diem TB HK la trung binh cac mon.
        common=set(subjects_by_sem[0]) & set(subjects_by_sem[1]); yearly={m:((subjects_by_sem[0][m]+2*subjects_by_sem[1][m])/3).quantize(Decimal('0.1'),rounding=ROUND_HALF_UP) for m in common if subjects_by_sem[0][m] is not None and subjects_by_sem[1][m] is not None}
        rows.append(dict(student=s,lop=l.ten_lop,hk1=values[0],hk2=values[1],annual_subjects=yearly))
    return dict(year=year,rows=rows)


def save_gradebook_layout(pc_id,hk_id,actor,version,roster_version,layout,entries,official=False,request_id=None,reviewed_students=None):
    """Luu cung luc co cau cot va diem. UI chi giu ban nhap truoc khi xac nhan."""
    if not isinstance(layout,list) or not isinstance(entries,list) or type(official) is not bool or not 3<=len(layout)<=9:
        raise GradeServiceError('Cơ cấu cột hoặc dữ liệu điểm không hợp lệ.')
    digest = None
    if request_id is not None:
        request_id = _request_uuid(request_id)
        digest = sha256(json.dumps([pc_id, hk_id, version, roster_version, layout, entries, official, reviewed_students], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    draft=[]; keys=set(); ids=set()
    for c in layout:
        if not isinstance(c,dict) or type(c.get('id')) is not int or c['id']==0 or type(c.get('attempt')) is not int:
            raise GradeServiceError('Cột điểm không hợp lệ.')
        kind=c.get('type'); attempt=c['attempt']; key=(kind,attempt)
        if not isinstance(kind,str) or kind not in LIMITS or not 1<=attempt<=LIMITS[kind][0] or key in keys or c['id'] in ids:
            raise GradeServiceError('Cơ cấu hoặc số lần kiểm tra không hợp lệ.')
        keys.add(key); ids.add(c['id']); draft.append((c['id'],kind,attempt))
    counts={kind:sum(k==kind for _,k,_ in draft) for kind in LIMITS}
    if any(not 1<=counts[k]<=v[0] for k,v in LIMITS.items()): raise GradeServiceError('Chưa đủ cơ cấu cột điểm.')
    with write_transaction():
        ctx=dao.get_assignment_context(pc_id,hk_id)
        if not ctx: raise GradeServiceError('Không tìm thấy phân công.')
        pc,lop,mon,hk,nam=ctx; _assignment(pc,lop,mon,hk,actor)
        if request_id:
            existing = dao.get_save_request(request_id)
            if existing:
                if existing.ma_nd != actor or existing.noi_dung_hash != digest:
                    raise GradeServiceError('Mã yêu cầu đã được sử dụng cho nội dung khác.')
                return _receipt(existing)
        students=_roster(lop,hk)
        if not students or roster_version!=_roster_version(students): raise GradeServiceError('Danh sách học sinh đã thay đổi hoặc trống, hãy tải lại.')
        # Chỉ yêu cầu xác nhận đối chiếu khi nhập điểm cho HS có điểm lớp cũ.
        if reviewed_students is not None:
            if not isinstance(reviewed_students, list) or any(type(i) is not int for i in reviewed_students):
                raise GradeServiceError('Danh sách đối chiếu điểm không hợp lệ.')
            try:
                entered = {_strict_id(e['ma_hs']) for e in entries if isinstance(e, dict) and e.get('gia_tri') not in (None, '')}
            except (ValueError, KeyError, TypeError):
                raise GradeServiceError('Dữ liệu điểm không hợp lệ.')
            required = {sid for sid in entered if dao.transfer_scores(sid, lop.ma_lop, mon.ma_mon, hk.ma_hk, nam.ma_nam_hoc, _on(hk))}
            if not required.issubset(set(reviewed_students)):
                raise GradeServiceError('Hãy xác nhận đã đối chiếu điểm lớp cũ trước khi nhập lại.')
        book=dao.get_gradebook(pc_id,hk_id)
        if book:
            _check_version(book,version)
            if book.trang_thai_khoa=='KHOA': raise GradeServiceError('Bảng điểm đã khóa.')
        elif version!=0:
            raise GradeServiceError('Bảng điểm đã thay đổi, hãy tải lại.')
        else:
            book=dao.create_gradebook(pc,hk)
        old={c.ma_cot_diem:c for c in dao.get_grade_columns(book.ma_bang_diem)}
        keep={cid for cid,kind,attempt in draft if cid>0}
        if any(cid not in old for cid in keep): raise GradeServiceError('Cột điểm không thuộc bảng điểm này.')
        for cid,kind,attempt in draft:
            if cid>0 and (old[cid].loai_diem!=kind or old[cid].lan_thu!=attempt): raise GradeServiceError('Không được thay loại hoặc lần thứ của cột đã lưu.')
        for cid in set(old)-keep:
            if dao.get_column_score_count(cid): raise GradeServiceError('Không được xóa cột đã có điểm.')
            dao.delete(old[cid])
        dao.flush()
        mapping={cid:cid for cid in keep}
        for cid,kind,attempt in draft:
            if cid<0: mapping[cid]=dao.create_grade_column(book.ma_bang_diem,kind,attempt,LIMITS[kind][1]).ma_cot_diem
        try:
            translated=[]
            for item in entries:
                if not isinstance(item,dict) or type(item.get('ma_cot_diem')) is not int: raise ValueError('ID')
                translated.append(dict(item,ma_cot_diem=mapping[item['ma_cot_diem']]))
        except (KeyError,TypeError,ValueError): raise GradeServiceError('Ô điểm không thuộc cơ cấu cột đã chọn.')
        cols=dao.get_grade_columns(book.ma_bang_diem); _check_columns(cols)
        _save_entries(book,students,cols,actor,translated,official)
        if request_id:
            dao.flush()
            receipt = YeuCauLuuDiem(ma_yeu_cau=request_id, ma_nd=actor, ma_bang_diem=book.ma_bang_diem,
                                     noi_dung_hash=digest, phien_ban=book.phien_ban, trang_thai_luu=book.trang_thai_luu)
            dao.add_save_request(receipt)
    return {'message':'Đã lưu cơ cấu cột và điểm.','status':book.trang_thai_luu,'phien_ban':book.phien_ban,'gradebook_id':book.ma_bang_diem}


def _request_uuid(value):
    try:
        if not isinstance(value, str):
            raise ValueError()
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise GradeServiceError('Mã yêu cầu không hợp lệ.')


def _receipt(row):
    return {'message':'Yêu cầu đã được lưu.', 'status':row.trang_thai_luu,
            'phien_ban':row.phien_ban, 'gradebook_id':row.ma_bang_diem, 'saved':True}


def save_request_status(actor, request_id):
    _user(actor, 'GIAO_VIEN')
    row = dao.get_save_request(_request_uuid(request_id))
    return _receipt(row) if row and row.ma_nd == actor else {'saved':False}

