const $ = id=>document.getElementById(id);
const csrf=document.querySelector('meta[name="csrf-token"]').content;
let chart=null;
async function api(url,body) { const r=await fetch(url,body?{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrf},body:JSON.stringify(body)}:{}); if(!r.headers.get('content-type')?.includes('application/json')) throw new Error('Phiên đăng nhập hết hạn hoặc có lỗi.');const d=await r.json();if(!r.ok||d.success===false)throw new Error(d.message||'Không thể tải báo cáo.');return d; }
function message(t){$('message').textContent=t;}
function fill(select,rows,label){select.replaceChildren(new Option(label,''));rows.forEach(x=>select.add(new Option(x.name,x.id)));}
function cell(tr,v){const td=document.createElement('td');td.textContent=v;tr.appendChild(td);return td;}
function clear(){ $('reportBody').replaceChildren();$('reportDate').textContent='';if(chart){chart.destroy();chart=null;} }
async function runReport(){
    clear();const year=$('yearSelect').value,semester=$('semesterSelect').value,subject=$('subjectSelect').value;if(!year||!semester||!subject)throw new Error('Chọn đủ năm học, học kỳ và môn học.');
    const d=await api(`/reports/api/data?${new URLSearchParams({ma_nam_hoc:year,ma_hk:semester,ma_mon:subject})}`);
    $('reportDate').textContent=`Mốc thống kê: ${d.report_date}`;
    d.rows.forEach((r,i)=>{const tr=document.createElement('tr');[i+1,r.class_name,r.headcount,r.achieved,r.rate===null?'—':`${r.rate}%`,r.missing,`${r.status} · ${r.notes}`].forEach(v=>cell(tr,v));tr.cells[6].dataset.filterValue=r.status;const td=cell(tr,'');if(r.gradebook_id){const btn=document.createElement('button');btn.className='btn';btn.textContent=r.lock_status==='KHOA'?'Mở khóa':'Khóa';btn.addEventListener('click',async()=>{btn.disabled=true;try{await api('/reports/api/lock',{ma_bang_diem:r.gradebook_id,lock:r.lock_status!=='KHOA'});await runReport();}catch(e){message(e.message);btn.disabled=false;}});td.appendChild(btn);}$('reportBody').appendChild(tr);});
    message('Đã tải báo cáo.');try{const rows=d.rows.filter(r=>r.rate!==null);if(rows.length){chart=new Chart($('passChart'),{type:'bar',data:{labels:rows.map(r=>r.class_name),datasets:[{label:'Tỷ lệ đạt (%)',data:rows.map(r=>Number(r.rate))}]},options:{scales:{y:{min:0,max:100}}}});}}catch(e){message('Đã tải bảng; biểu đồ không khả dụng.');}
}
$('yearSelect').addEventListener('change',async()=>{clear();$('semesterSelect').disabled=true;fill($('semesterSelect'),[],'Chọn học kỳ');try{if($('yearSelect').value){const d=await api(`/reports/api/semesters?ma_nam_hoc=${$('yearSelect').value}`);fill($('semesterSelect'),d.semesters,'Chọn học kỳ');$('semesterSelect').disabled=false;}}catch(e){message(e.message);}});
$('runReport').addEventListener('click',async()=>{$('runReport').disabled=true;try{await runReport();}catch(e){message(e.message);}finally{$('runReport').disabled=false;}});
(async()=>{try{const d=await api('/reports/api/options');fill($('yearSelect'),d.years,'Chọn năm học');fill($('subjectSelect'),d.subjects,'Chọn môn');}catch(e){message(e.message);}})();
