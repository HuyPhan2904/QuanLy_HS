const byId = (id) => document.getElementById(id);
const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
let chart = null;

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken, ...(options.headers || {}) }
  });
  const data = await response.json();
  if (!response.ok || data.success === false) throw new Error(data.message || 'Không thể thực hiện yêu cầu.');
  return data;
}

function showMessage(message, isError = true) {
  byId('message').textContent = message || '';
  byId('message').style.color = isError ? '#a33c2f' : '#267044';
}

function addOptions(select, rows, labelField) {
  rows.forEach((row) => select.add(new Option(row[labelField], row.id)));
}

async function loadInitialOptions() {
  try {
    const data = await requestJson('/reports/api/options');
    addOptions(byId('yearSelect'), data.years, 'name');
    addOptions(byId('subjectSelect'), data.subjects, 'name');
  } catch (error) {
    showMessage(error.message);
  }
}

byId('yearSelect').addEventListener('change', async () => {
  const yearId = byId('yearSelect').value;
  const semester = byId('semesterSelect');
  semester.innerHTML = '<option value="">-- Chọn học kỳ --</option>';
  semester.disabled = true;
  if (!yearId) return;
  try {
    const data = await requestJson(`/reports/api/semesters?ma_nam_hoc=${yearId}`);
    addOptions(semester, data.semesters, 'name');
    semester.disabled = false;
  } catch (error) {
    showMessage(error.message);
  }
});

function drawChart(rows) {
  const validRows = rows.filter((row) => row.rate !== null);
  if (chart) chart.destroy();
  if (typeof Chart === 'undefined') return; // Nếu CDN lỗi, bảng số liệu vẫn hiển thị.
  chart = new Chart(byId('passChart'), {
    type: 'bar',
    data: {
      labels: validRows.map((row) => row.class_name),
      datasets: [{ label: 'Tỷ lệ đạt (%)', data: validRows.map((row) => Number(row.rate)) }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true, max: 100, title: { display: true, text: 'Tỷ lệ đạt (%)' } } }
    }
  });
}

function renderRows(rows) {
  const body = byId('reportBody');
  body.innerHTML = '';
  if (!rows.length) {
    body.innerHTML = '<tr><td colspan="8" class="empty">Không có lớp áp dụng môn học này.</td></tr>';
    drawChart([]);
    return;
  }

  rows.forEach((row, index) => {
    const tr = document.createElement('tr');
    const values = [index + 1, row.class_name, row.headcount, row.achieved,
      row.rate === null ? '—' : `${row.rate}%`, row.missing, `${row.notes} · ${row.status}`];
    values.forEach((value) => {
      const td = document.createElement('td');
      td.textContent = value;
      tr.appendChild(td);
    });

    const actionCell = document.createElement('td');
    if (row.gradebook_id) {
      const button = document.createElement('button');
      button.className = 'lock-button';
      button.textContent = row.lock_status === 'KHOA' ? 'Mở khóa' : 'Khóa';
      button.addEventListener('click', () => changeLock(row.gradebook_id, row.lock_status !== 'KHOA'));
      actionCell.appendChild(button);
    } else {
      actionCell.textContent = 'Chưa có bảng điểm';
    }
    tr.appendChild(actionCell);
    body.appendChild(tr);
  });
  drawChart(rows);
}

async function loadReport() {
  const yearId = byId('yearSelect').value;
  const semesterId = byId('semesterSelect').value;
  const subjectId = byId('subjectSelect').value;
  if (!yearId || !semesterId || !subjectId) {
    showMessage('Vui lòng chọn đủ năm học, học kỳ và môn học.');
    return;
  }
  try {
    showMessage('Đang lấy dữ liệu báo cáo...', false);
    const url = `/reports/api/data?ma_nam_hoc=${yearId}&ma_hk=${semesterId}&ma_mon=${subjectId}`;
    const data = await requestJson(url);
    byId('reportDate').textContent = `Ngày thống kê: ${data.report_date} · Tổng số lớp: ${data.total_classes}`;
    renderRows(data.rows);
    showMessage('Đã tải báo cáo.', false);
  } catch (error) {
    showMessage(error.message);
  }
}

async function changeLock(gradebookId, lock) {
  const question = lock ? 'Bạn chắc chắn muốn khóa bảng điểm này?' : 'Bạn chắc chắn muốn mở khóa bảng điểm này?';
  if (!window.confirm(question)) return;
  try {
    const result = await requestJson('/reports/api/lock', {
      method: 'POST',
      body: JSON.stringify({ ma_bang_diem: gradebookId, lock })
    });
    showMessage(`${result.message} Người thực hiện: ${result.actor_id}; thời gian: ${result.changed_at}`, false);
    await loadReport();
  } catch (error) {
    showMessage(error.message);
  }
}

byId('runReport').addEventListener('click', loadReport);
loadInitialOptions();
