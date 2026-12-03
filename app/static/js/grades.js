const $ = id => document.getElementById(id);
const csrf = document.querySelector('meta[name="csrf-token"]').content;
const enumLabels = JSON.parse($('gradeTable').dataset.enumLabels);
const enumLabel = value => enumLabels[value] ?? value ?? '';
let current = null;
let busy = false;
const pendingKey = 'qlhs-last-grade-request';
const assignments = [...$('assignmentOptions').options];
function fillFilter(id, items, key, label, placeholder) {
    const unique = new Map(items.map(o=>[o.dataset[key],o.dataset[label]]));
    $(id).replaceChildren(new Option(placeholder,''));
    for (const [value,name] of unique) $(id).add(new Option(name,value));
}
function resetAssignments() {
    const filtered = assignments.filter(o=>o.dataset.year===$('yearSelect').value && o.dataset.hk===$('semesterSelect').value && o.dataset.class===$('classSelect').value);
    $('assignment').replaceChildren(new Option('Chọn môn học',''), ...filtered.map(o=>o.cloneNode(true)));
    clear();
}
function resetClasses() {
    fillFilter('classSelect',assignments.filter(o=>o.dataset.year===$('yearSelect').value&&o.dataset.hk===$('semesterSelect').value),'class','className','Chọn lớp');
    resetAssignments();
}
function resetSemesters() {
    fillFilter('semesterSelect',assignments.filter(o=>o.dataset.year===$('yearSelect').value),'hk','hkName','Chọn học kỳ');
    resetClasses();
}
let pending = sessionStorage.getItem(pendingKey);
function setPending(value) {
    pending = value;
    if (value) sessionStorage.setItem(pendingKey, value);
    else sessionStorage.removeItem(pendingKey);
    $('checkSave').disabled = !value;
}
async function api(url, body) {
    const response = await fetch(url, body ? {method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify(body)} : {});
    if (!response.headers.get('content-type')?.includes('application/json')) throw new Error('Phiên đăng nhập hết hạn hoặc không thể xử lý yêu cầu.');
    const data = await response.json();
    if (!response.ok || data.success === false) {
        const error = new Error(data.message || 'Không thể thực hiện yêu cầu.');
        error.status = response.status;
        throw error;
    }
    return data;
}
function message(text) { $('message').textContent = text; }
function cell(row,tag,text) { const item=document.createElement(tag); item.textContent=text; row.appendChild(item); return item; }
function selected() { const option=$('assignment').selectedOptions[0]; if (!option?.value) throw new Error('Chọn phân công.'); return {ma_phan_cong:Number(option.value),ma_hk:Number(option.dataset.hk)}; }
function clear() { current=null; $('gradeTable').querySelector('thead').replaceChildren(); $('gradeTable').querySelector('tbody').replaceChildren(); for (const id of ['saveDraft','saveOfficial','addColumn','removeColumn','cancelEdit']) $(id).disabled=true; }
function render(data, scope) {
    current={...data,...scope};
    $('info').textContent=`${data.class_name} · ${data.subject_name} · ${data.semester_name} · ${data.school_year}`;
    $('status').textContent=`${enumLabel(data.save_status)} / ${enumLabel(data.lock_status)} · Phiên bản ${data.version}`;
    const head=$('gradeTable').querySelector('thead'), body=$('gradeTable').querySelector('tbody');
    head.replaceChildren(); body.replaceChildren(); $('removeType').replaceChildren();
    const header=document.createElement('tr'); ['STT','Họ tên',...data.columns.map(c=>`${enumLabel(c.type)} ${c.attempt}`),'Điểm TB đã lưu','Đạt','Điểm lớp cũ / đối chiếu'].forEach(t=>cell(header,'th',t)); head.appendChild(header);
    data.columns.forEach(c=>{ if(c.type!=='THI') $('removeType').add(new Option(`${enumLabel(c.type)} ${c.attempt}`,c.id)); });
    for (const [index, student] of data.students.entries()) {
        const row=document.createElement('tr'); cell(row,'td',String(index+1)); cell(row,'td',student.name).append(Object.assign(document.createElement('small'), {className:'muted block', textContent:`Mã HS: ${student.id}`})); row.dataset.search = `${student.name} ${student.id}`;
        for (const c of data.columns) {
            const td=cell(row,'td',''); const input=document.createElement('input'); input.type='number'; input.min='0'; input.max='10'; input.step='0.1'; input.className='input'; input.dataset.student=student.id; input.dataset.column=c.id;
            input.value=data.scores[`${student.id}:${c.id}`] ?? ''; input.disabled=data.lock_status==='KHOA'; td.appendChild(input);
        }
        const average = data.averages?.[student.id];
        cell(row, 'td', average ?? '—');
        cell(row, 'td', average == null ? 'Chưa đủ điểm' : Number(average) >= 5 ? 'Đạt' : 'Chưa đạt');
        const hints = data.transfer_hints?.[student.id] || [];
        const hintCell = cell(row, 'td', hints.map(h=>`${h.lop}: ${enumLabel(h.loai_diem)} ${h.lan_thu}=${h.gia_tri}`).join('; ') || '—');
        if (hints.length && data.lock_status !== 'KHOA') {
            const label = document.createElement('label');
            const checkbox = document.createElement('input');
            checkbox.type = 'checkbox'; checkbox.dataset.reviewed = student.id;
            checkbox.checked = (data.reviewed_students || []).includes(student.id);
            label.append(checkbox, ' Đã đối chiếu các cột tương ứng');
            hintCell.append(document.createElement('br'), label);
        }
        body.appendChild(row);
    }
    const disabled=data.lock_status==='KHOA' || !data.students.length;
    for (const id of ['saveDraft','saveOfficial']) $(id).disabled=disabled;
    $('addColumn').disabled=disabled; $('removeColumn').disabled=disabled||!$('removeType').options.length; $('cancelEdit').disabled=false;
}
async function load() { const scope=selected(); const data=await api(`/gradebooks/api/data?${new URLSearchParams(scope)}`); render(data,scope); }
async function run(fn) { if(busy)return; busy=true; for (const id of ['yearSelect','semesterSelect','classSelect','assignment','load']) $(id).disabled=true; try {await fn();} catch(e){message(e.message);} finally{busy=false;for (const id of ['yearSelect','semesterSelect','classSelect','assignment','load']) $(id).disabled=false;} }
fillFilter('yearSelect',assignments,'year','yearName','Chọn năm học');
$('yearSelect').addEventListener('change',resetSemesters);
$('semesterSelect').addEventListener('change',resetClasses);
$('classSelect').addEventListener('change',resetAssignments);
$('assignment').addEventListener('change',clear);
$('load').addEventListener('click',()=>run(async()=>{clear();await load();message('Đã tải bảng điểm.');}));
$('cancelEdit').addEventListener('click',()=>run(async()=>{await load();message('Đã tải lại điểm đã lưu.');}));
function captureDraft() {
    current.reviewed_students = [...$('gradeTable').querySelectorAll('input[data-reviewed]:checked')].map(i=>Number(i.dataset.reviewed));
    for (const input of $('gradeTable').querySelectorAll('input[data-column]')) current.scores[`${input.dataset.student}:${input.dataset.column}`]=input.value;
}
function sortColumns(cols) {const rank={'15P':1,'1T':2,'THI':3};return cols.sort((a,b)=>rank[a.type]-rank[b.type]||a.attempt-b.attempt);}
$('addColumn').addEventListener('click',()=>{
    if(!current||busy)return;
    const kind=$('columnType').value, max={'15P':5,'1T':3,'THI':1}[kind], used=new Set(current.columns.filter(c=>c.type===kind).map(c=>c.attempt));
    let attempt=1;while(used.has(attempt))attempt++;
    if(attempt>max){message('Đã đủ số cột tối đa.');return;}
    captureDraft(); const id=Math.min(0,...current.columns.map(c=>c.id))-1;
    current.columns.push({id,type:kind,attempt,coefficient:{'15P':1,'1T':2,'THI':3}[kind]}); sortColumns(current.columns); render(current,selected());message('Đã thêm cột trong bản nháp; chưa lưu database.');
});
$('removeColumn').addEventListener('click',()=>{
    if(!current||busy)return;
    const id=Number($('removeType').value), col=current.columns.find(c=>c.id===id);
    if(!col)return;
    if(current.columns.filter(c=>c.type===col.type).length<=1){message('Phải giữ ít nhất một cột mỗi loại.');return;}
    captureDraft(); if(current.students.some(s=>current.scores[`${s.id}:${id}`]!==undefined&&current.scores[`${s.id}:${id}`]!=='')){message('Cột đang có điểm; không thể xóa.');return;}
    current.columns=current.columns.filter(c=>c.id!==id);render(current,selected());message('Đã bỏ cột khỏi bản nháp; chưa lưu database.');
});
async function checkLastSave() {
    if (!pending) return false;
    const result = await api(`/gradebooks/api/save-status?${new URLSearchParams({request_id:pending})}`);
    if (result.saved) {
        setPending(null);
        if (current) await load();
        message('Yêu cầu trước đã được lưu. Không cần gửi lại.');
        return true;
    }
    message('Chưa thấy biên nhận đã lưu. Kiểm tra lại hoặc tải bảng điểm trước khi thử lại.');
    return false;
}
async function save(official) {
    if (!current) return;
    if (pending) {
        if (await checkLastSave()) return;
        if (!confirm('Chưa thấy biên nhận. Tải lại bảng điểm để kiểm tra trước khi tạo yêu cầu mới?')) return;
        await load();
        setPending(null);
        message('Đã tải lại dữ liệu. Hãy kiểm tra và nhập lại những thay đổi chưa được lưu.');
        return;
    }
    const inputs = [...$('gradeTable').querySelectorAll('input[data-column]')];
    if (inputs.some(i=>!i.checkValidity())) throw new Error('Có điểm không hợp lệ.');
    captureDraft();
    const requestId = crypto.randomUUID();
    const payload = {ma_bang_diem:current.gradebook_id,ma_phan_cong:current.ma_phan_cong,
        ma_hk:current.ma_hk,version:current.version,roster_version:current.roster_version,
        columns:current.columns,official,request_id:requestId,reviewed_students:current.reviewed_students,
        entries:inputs.map(i=>({ma_hs:Number(i.dataset.student),ma_cot_diem:Number(i.dataset.column),gia_tri:i.value}))};
    setPending(requestId);
    try {
        const data = await api('/gradebooks/api/save',payload);
        setPending(null);
        await load(); message(data.message);
    } catch (error) {
        if (error.status === 400 || error.status === 403) { setPending(null); throw error; }
        message('Chưa xác định kết quả lưu. Mã yêu cầu: '+requestId+'. Nhấn Kiểm tra lần lưu trước.');
    }
}
$('saveDraft').addEventListener('click',()=>run(()=>save(false)));
$('saveOfficial').addEventListener('click',()=>run(()=>save(true)));
$('checkSave').addEventListener('click',()=>run(checkLastSave));
setPending(pending);
