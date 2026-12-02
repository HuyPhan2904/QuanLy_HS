(() => {
    'use strict';

    const $ = (id) => document.getElementById(id);
    const elements = {
        year: $('schoolYear'),
        semester: $('semester'),
        className: $('className'),
        subject: $('subject'),
        load: $('loadButton'),
        addColumn: $('addColumnButton'),
        columnType: $('columnType'),
        saveDraft: $('saveDraftButton'),
        saveOfficial: $('saveOfficialButton'),
        status: $('status'),
        info: $('gradebookInfo'),
        table: $('gradeTable'),
        semesterOptions: $('semesterOptions'),
        classOptions: $('classOptions'),
        assignmentOptions: $('assignmentOptions'),
    };

    if (Object.values(elements).some((element) => !element)) {
        console.error('UC06: Không tìm thấy một hoặc nhiều phần tử giao diện cần thiết.');
        return;
    }

    let currentGradebook = null;
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || '';

    function placeholder(label) {
        const option = document.createElement('option');
        option.value = '';
        option.textContent = label;
        return option;
    }

    function resetSelect(select, label) {
        select.replaceChildren(placeholder(label));
        select.value = '';
    }

    function addClonedOptions(target, source, predicate) {
        Array.from(source.options).forEach((option) => {
            if (predicate(option)) target.appendChild(option.cloneNode(true));
        });
    }

    function clearGradebook(message = 'Vui lòng chọn năm học, học kỳ, lớp và môn học.') {
        currentGradebook = null;
        elements.info.textContent = '';
        elements.status.textContent = message;
        elements.status.className = 'status';
        elements.table.querySelector('thead').innerHTML =
            '<tr><th>STT</th><th>Mã học sinh</th><th>Họ tên</th></tr>';
        elements.table.querySelector('tbody').innerHTML =
            '<tr><td colspan="3" class="empty-state">Chưa mở bảng điểm.</td></tr>';
        elements.load.disabled = !(
            elements.year.value && elements.semester.value &&
            elements.className.value && elements.subject.value
        );
        elements.addColumn.disabled = true;
        elements.saveDraft.disabled = true;
        elements.saveOfficial.disabled = true;
    }

    function showMessage(message, type = 'info') {
        elements.status.textContent = message;
        elements.status.className = `status${type === 'success' ? ' ok' : type === 'error' ? ' error' : ''}`;
    }

    async function api(url, options = {}) {
        const headers = { ...(options.headers || {}) };
        if (options.body) headers['Content-Type'] = 'application/json';
        if (csrfToken) headers['X-CSRFToken'] = csrfToken;

        const response = await fetch(url, { ...options, headers });
        const raw = await response.text();
        let data;
        try {
            data = raw ? JSON.parse(raw) : {};
        } catch (_error) {
            throw new Error(`Máy chủ trả về phản hồi không phải JSON (HTTP ${response.status}).`);
        }

        if (!response.ok || data.success === false) {
            throw new Error(data.message || `Yêu cầu thất bại (HTTP ${response.status}).`);
        }
        return data;
    }

    function updateSemesters() {
        resetSelect(elements.semester, '-- Chọn học kỳ --');
        if (elements.year.value) {
            addClonedOptions(
                elements.semester,
                elements.semesterOptions,
                (option) => option.dataset.year === elements.year.value
            );
        }
        elements.semester.disabled = elements.semester.options.length <= 1;
    }

    function updateClasses() {
        resetSelect(elements.className, '-- Chọn lớp --');
        if (elements.year.value) {
            addClonedOptions(
                elements.className,
                elements.classOptions,
                (option) => option.dataset.year === elements.year.value
            );
        }
        elements.className.disabled = elements.className.options.length <= 1;
    }

    function updateSubjects() {
        resetSelect(elements.subject, '-- Chọn môn học --');
        if (elements.year.value && elements.className.value) {
            addClonedOptions(
                elements.subject,
                elements.assignmentOptions,
                (option) => option.dataset.year === elements.year.value &&
                    option.dataset.class === elements.className.value
            );
        }
        elements.subject.disabled = elements.subject.options.length <= 1;
    }

    function updateLoadButton() {
        elements.load.disabled = !(
            elements.year.value && elements.semester.value &&
            elements.className.value && elements.subject.value
        );
    }

    function makeCell(text, tagName = 'td') {
        const cell = document.createElement(tagName);
        cell.textContent = text;
        return cell;
    }

    function renderGradebook(data) {
        currentGradebook = data;
        elements.info.textContent =
            `${data.class_name} · ${data.subject_name} · ${data.semester_name} · ${data.school_year}`;

        const head = elements.table.querySelector('thead');
        const body = elements.table.querySelector('tbody');
        head.replaceChildren();
        body.replaceChildren();

        const headerRow = document.createElement('tr');
        ['STT', 'Mã học sinh', 'Họ tên'].forEach((label) => {
            headerRow.appendChild(makeCell(label, 'th'));
        });
        data.columns.forEach((column) => {
            const typeLabel = column.type === '15P' ? '15 phút' :
                column.type === '1T' ? '1 tiết' : 'Thi';
            headerRow.appendChild(makeCell(`Điểm ${typeLabel} lần ${column.attempt}`, 'th'));
        });
        head.appendChild(headerRow);

        if (!data.students.length) {
            const row = document.createElement('tr');
            const cell = makeCell('Lớp hiện chưa có học sinh được phân vào.', 'td');
            cell.colSpan = Math.max(3, data.columns.length + 3);
            cell.className = 'empty-state';
            row.appendChild(cell);
            body.appendChild(row);
        } else {
            data.students.forEach((student, index) => {
                const row = document.createElement('tr');
                row.appendChild(makeCell(String(index + 1)));
                row.appendChild(makeCell(String(student.id)));
                row.appendChild(makeCell(student.name));

                data.columns.forEach((column) => {
                    const cell = document.createElement('td');
                    const input = document.createElement('input');
                    input.type = 'number';
                    input.min = '0';
                    input.max = '10';
                    input.step = '0.01';
                    input.inputMode = 'decimal';
                    input.setAttribute('aria-label', `Điểm ${student.name} - ${column.type} lần ${column.attempt}`);
                    input.dataset.student = student.id;
                    input.dataset.column = column.id;
                    const scoreKey = `${student.id}:${column.id}`;
                    input.value = Object.prototype.hasOwnProperty.call(data.scores, scoreKey)
                        ? data.scores[scoreKey]
                        : '';
                    input.disabled = data.lock_status === 'KHOA';
                    cell.appendChild(input);
                    row.appendChild(cell);
                });
                body.appendChild(row);
            });
        }

        const locked = data.lock_status === 'KHOA';
        const hasColumns = data.columns.length > 0;
        const hasStudents = data.students.length > 0;
        elements.addColumn.disabled = locked;
        elements.saveDraft.disabled = locked || !data.gradebook_id || !hasColumns || !hasStudents;
        elements.saveOfficial.disabled = locked || !data.gradebook_id || !hasColumns || !hasStudents;

        showMessage(
            `Trạng thái: ${data.save_status === 'CHINH_THUC' ? 'Chính thức' : 'Tạm'} / ` +
            `${locked ? 'Đã khóa' : 'Đang mở'}` +
            (hasColumns ? '' : ' · Chưa có cột điểm, hãy thêm cột trước khi nhập điểm.'),
            'success'
        );
    }

    async function loadGradebook() {
        if (!elements.load.disabled) {
            const params = new URLSearchParams({
                ma_phan_cong: elements.subject.value,
                ma_hk: elements.semester.value,
            });
            elements.load.disabled = true;
            try {
                const data = await api(`/gradebooks/api/data?${params.toString()}`);
                renderGradebook(data);
            } finally {
                updateLoadButton();
            }
        }
    }

    async function addColumn() {
        if (!elements.subject.value || !elements.semester.value) {
            showMessage('Hãy chọn đầy đủ lớp, môn học và học kỳ trước.', 'error');
            return;
        }
        elements.addColumn.disabled = true;
        try {
            await api('/gradebooks/api/columns', {
                method: 'POST',
                body: JSON.stringify({
                    ma_phan_cong: Number(elements.subject.value),
                    ma_hk: Number(elements.semester.value),
                    loai_diem: elements.columnType.value,
                }),
            });
            const params = new URLSearchParams({
                ma_phan_cong: elements.subject.value,
                ma_hk: elements.semester.value,
            });
            const data = await api(`/gradebooks/api/data?${params.toString()}`);
            renderGradebook(data);
            showMessage('Đã thêm cột điểm.', 'success');
        } catch (error) {
            showMessage(error.message, 'error');
            elements.addColumn.disabled = false;
        }
    }

    async function saveScores(official) {
        if (!currentGradebook?.gradebook_id) {
            showMessage('Hãy thêm ít nhất một cột điểm trước khi lưu.', 'error');
            return;
        }
        const inputs = Array.from(elements.table.querySelectorAll('tbody input'));
        const entries = inputs.map((input) => ({
            ma_hs: input.dataset.student,
            ma_cot_diem: input.dataset.column,
            gia_tri: input.value,
        }));

        elements.saveDraft.disabled = true;
        elements.saveOfficial.disabled = true;
        try {
            const result = await api('/gradebooks/api/save', {
                method: 'POST',
                body: JSON.stringify({
                    ma_bang_diem: currentGradebook.gradebook_id,
                    entries,
                    official,
                }),
            });
            const params = new URLSearchParams({
                ma_phan_cong: elements.subject.value,
                ma_hk: elements.semester.value,
            });
            const refreshed = await api(`/gradebooks/api/data?${params.toString()}`);
            renderGradebook(refreshed);
            showMessage(result.message || 'Lưu điểm thành công.', 'success');
        } catch (error) {
            showMessage(error.message, 'error');
            const locked = currentGradebook?.lock_status === 'KHOA';
            elements.saveDraft.disabled = locked || !currentGradebook?.gradebook_id || !currentGradebook?.columns.length;
            elements.saveOfficial.disabled = elements.saveDraft.disabled;
        }
    }

    elements.year.addEventListener('change', () => {
        updateSemesters();
        updateClasses();
        resetSelect(elements.subject, '-- Chọn môn học --');
        elements.subject.disabled = true;
        clearGradebook('Đã chọn năm học. Hãy tiếp tục chọn học kỳ, lớp và môn học.');
        updateLoadButton();
    });

    elements.semester.addEventListener('change', () => {
        clearGradebook('Đã chọn học kỳ. Hãy mở bảng điểm sau khi chọn lớp và môn học.');
        updateLoadButton();
    });

    elements.className.addEventListener('change', () => {
        updateSubjects();
        clearGradebook('Đã chọn lớp. Hãy chọn môn học.');
        updateLoadButton();
    });

    elements.subject.addEventListener('change', () => {
        clearGradebook('Đã chọn đủ thông tin. Nhấn “Mở bảng điểm” để tải dữ liệu.');
        updateLoadButton();
    });

    elements.load.addEventListener('click', async () => {
        try {
            await loadGradebook();
        } catch (error) {
            showMessage(error.message, 'error');
        }
    });

    elements.addColumn.addEventListener('click', addColumn);
    elements.saveDraft.addEventListener('click', () => saveScores(false));
    elements.saveOfficial.addEventListener('click', () => {
        if (window.confirm('Lưu bảng điểm chính thức? Hệ thống sẽ kiểm tra tất cả ô điểm trước khi lưu.')) {
            saveScores(true);
        }
    });

    if (elements.assignmentOptions.options.length === 0) {
        showMessage('Tài khoản hiện tại chưa có phân công giảng dạy để nhập điểm.', 'info');
    }
})();
