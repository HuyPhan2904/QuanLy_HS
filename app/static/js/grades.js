const $ = id => document.getElementById(id);
const csrf = document.querySelector('meta[name="csrf-token"]').content;
let current = null;
let busy = false;
async function api(url, body) {
    const response = await fetch(url, body ? {method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify(body)} : {});
    if (!response.headers.get('content-type')?.includes('application/json')) throw new Error('Phiên đăng nhập hết hạn hoặc không thể xử lý yêu cầu.');
    const data = await response.json();
    if (!response.ok || data.success === false) throw new Error(data.message || 'Không thể thực hiện yêu cầu.');
    return data;
}
function message(text) { $('message').textContent = text; }
function cell(row,tag,text) { const item=document.createElement(tag); item.textContent=text; row.appendChild(item); return item; }
function selected() { const option=$('assignment').selectedOptions[0]; if (!option?.value) throw new Error('Chọn phân công.'); return {ma_phan_cong:Number(option.value),ma_hk:Number(option.dataset.hk)}; }
function clear() { current=null; $('gradeTable').querySelector('thead').replaceChildren(); $('gradeTable').querySelector('tbody').replaceChildren(); for (const id of ['saveDraft','saveOfficial','addColumn','removeColumn','cancelEdit']) $(id).disabled=true; }
function render(data, scope) {
    current={...data,...scope};
    $('info').textContent=`${data.class_name} · ${data.subject_name} · ${data.semester_name} · ${data.school_year}`;
    $('status').textContent=`${data.save_status} / ${data.lock_status} · Phiên bản ${data.version}`;
    const head=$('gradeTable').querySelector('thead'), body=$('gradeTable').querySelector('tbody');
    head.replaceChildren(); body.replaceChildren(); $('removeType').replaceChildren();
    const header=document.createElement('tr'); ['Họ tên',...data.columns.map(c=>`${c.type} ${c.attempt}`),'Điểm lớp cũ (tham khảo)'].forEach(t=>cell(header,'th',t)); head.appendChild(header);
    data.columns.forEach(c=>{ if(c.type!=='THI') $('removeType').add(new Option(`${c.type} ${c.attempt}`,c.id)); });
    for (const student of data.students) {
        const row=document.createElement('tr'); cell(row,'td',student.name);
        for (const c of data.columns) {
            const td=cell(row,'td',''); const input=document.createElement('input'); input.type='number'; input.min='0'; input.max='10'; input.step='0.1'; input.className='input'; input.dataset.student=student.id; input.dataset.column=c.id;
            input.value=data.scores[`${student.id}:${c.id}`] ?? ''; input.disabled=data.lock_status==='KHOA'; td.appendChild(input);
        }
        cell(row,'td',(data.transfer_hints?.[student.id]||[]).map(h=>`${h.lop}: ${h.loai_diem} ${h.lan_thu}=${h.gia_tri}`).join('; ') || '—'); body.appendChild(row);
    }
    const disabled=data.lock_status==='KHOA' || !data.students.length;
    for (const id of ['saveDraft','saveOfficial']) $(id).disabled=disabled;
    $('addColumn').disabled=disabled; $('removeColumn').disabled=disabled||!$('removeType').options.length; $('cancelEdit').disabled=false;
}
async function load() { const scope=selected(); const data=await api(`/gradebooks/api/data?${new URLSearchParams(scope)}`); render(data,scope); }
async function run(fn) { if(busy)return; busy=true; $('assignment').disabled=true; $('load').disabled=true; try {await fn();} catch(e){message(e.message);} finally{busy=false;$('assignment').disabled=false;$('load').disabled=false;} }
$('assignment').addEventListener('change',clear);
$('load').addEventListener('click',()=>run(async()=>{clear();await load();message('Đã tải bảng điểm.');}));
$('cancelEdit').addEventListener('click',()=>run(async()=>{await load();message('Đã tải lại điểm đã lưu.');}));
function captureDraft() {
    for (const input of $('gradeTable').querySelectorAll('input')) current.scores[`${input.dataset.student}:${input.dataset.column}`]=input.value;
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
async function save(official) {if(!current)return; const inputs=[...$('gradeTable').querySelectorAll('input')]; if(inputs.some(i=>!i.checkValidity()))throw new Error('Có điểm không hợp lệ.');const data=await api('/gradebooks/api/save',{ma_bang_diem:current.gradebook_id,ma_phan_cong:current.ma_phan_cong,ma_hk:current.ma_hk,version:current.version,roster_version:current.roster_version,columns:current.columns,official,entries:inputs.map(i=>({ma_hs:Number(i.dataset.student),ma_cot_diem:Number(i.dataset.column),gia_tri:i.value}))});await load();message(data.message);}
$('saveDraft').addEventListener('click',()=>run(()=>save(false)));
$('saveOfficial').addEventListener('click',()=>run(()=>save(true)));
