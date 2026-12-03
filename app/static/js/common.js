function normalizeText(value) {
    return String(value || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
        .toLowerCase().replace(/đ/g, 'd').trim();
}

document.querySelectorAll('.confirm-delete').forEach(form => form.addEventListener('submit', event => {
    if (!confirm('Bạn có chắc muốn xóa?')) event.preventDefault();
}));
const allStudents = document.getElementById('check-all');
if (allStudents) allStudents.addEventListener('change', () => {
    document.querySelectorAll('.student-check').forEach(input => { input.checked = allStudents.checked; });
});

document.querySelectorAll('[data-cascade]').forEach(form => {
    const selects = [...form.querySelectorAll('select[data-depends], select[data-search]')];
    const original = new Map(selects.map(select => [select, [...select.options].map(o => o.cloneNode(true))]));
    const searchInputs = new Set(selects.map(select => document.getElementById(select.dataset.search)).filter(Boolean));
    function refresh() {
        for (const select of selects) {
            const previous = select.value;
            const dependencies = (select.dataset.depends || '').split(' ').filter(Boolean);
            const ready = dependencies.every(id => document.getElementById(id).value);
            const search = document.getElementById(select.dataset.search);
            if (search) search.disabled = !ready;
            const term = normalizeText(search?.value);
            const source = original.get(select);
            const choices = ready ? source.filter(option => option.value &&
                dependencies.every(id => !option.hasAttribute('data-' + id) || option.getAttribute('data-' + id) === document.getElementById(id).value) &&
                (!select.dataset.exclude || option.value !== document.getElementById(select.dataset.exclude).value) &&
                (!term || normalizeText(option.textContent + ' ' + option.value).includes(term))) : [];
            const placeholder = source[0].cloneNode(true);
            placeholder.selected = true;
            if (ready && !choices.length) placeholder.textContent = 'Không có lựa chọn phù hợp';
            select.replaceChildren(placeholder, ...choices.map(option => {
                const copy = option.cloneNode(true); copy.selected = false; return copy;
            }));
            if (choices.some(option => option.value === previous)) select.value = previous;
            select.disabled = !ready || !choices.length;
        }
        form.querySelectorAll('button[type="submit"]').forEach(button => {
            button.disabled = [...form.querySelectorAll('select[required]')].some(select => !select.value);
        });
    }
    form.addEventListener('change', event => { if (event.target.matches('select')) {
        searchInputs.forEach(input => { if (event.target.dataset.search !== input.id) input.value = ''; });
        refresh();
    }});
    searchInputs.forEach(input => {
        input.addEventListener('input', refresh);
        input.addEventListener('keydown', event => { if (event.key === 'Enter') event.preventDefault(); });
    });
    refresh();
});

document.querySelectorAll('table[data-filter]').forEach(table => {
    const body = table.tBodies[0];
    if (!body) return;
    const create = (tag, className, content) => {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (content) node.textContent = content;
        return node;
    };
    const wrap = table.parentElement.matches('.table-wrap, .admin-table-wrap') ? table.parentElement : create('div', 'table-wrap');
    if (wrap !== table.parentElement) { table.before(wrap); wrap.append(table); }
    const bar = create('div', 'list-filters');
    const search = create('input', 'input'); search.type = 'search';
    search.placeholder = table.dataset.searchLabel || 'Tìm trong danh sách...';
    search.setAttribute('aria-label', search.placeholder);
    bar.append(search);
    const columns = table.dataset.filter.split(',').filter(Boolean).map(Number);
    const filters = columns.map(index => {
        const select = create('select', 'input');
        select.setAttribute('aria-label', Array.from(table.tHead?.rows[0]?.cells || []).at(index)?.textContent || 'Tiêu chí lọc');
        bar.append(select); return {index, select};
    });
    const reset = create('button', 'btn', 'Bỏ lọc'); reset.type = 'button'; bar.append(reset);
    wrap.before(bar);
    const footer = create('div', 'list-footer');
    const summary = create('span', 'note'); summary.setAttribute('aria-live', 'polite');
    const prev = create('button', 'btn', 'Trước'), next = create('button', 'btn', 'Sau');
    prev.type = next.type = 'button'; footer.append(summary, prev, next); wrap.after(footer);
    let page = 0;
    const pageSize = Number(table.dataset.pageSize || 25);
    const rows = () => [...body.rows].filter(row => !row.classList.contains('filter-empty') && row.cells.length > 1);
    const values = (row, index) => {
        const cell = row.cells[index < 0 ? row.cells.length + index : index];
        return cell ? (cell.dataset.filterValue ?? cell.textContent.trim()).split('|').map(x => x.trim()).filter(Boolean) : [];
    };
    const empty = create('tr', 'filter-empty'); const emptyCell = create('td', '', 'Không tìm thấy kết quả phù hợp.'); empty.append(emptyCell); empty.hidden = true;
    function updateChoices() {
        const data = rows();
        filters.forEach(({index,select}) => {
            const previous = select.value;
            const name = Array.from(table.tHead?.rows[0]?.cells || []).at(index)?.textContent.trim() || 'Tiêu chí';
            const unique = [...new Set(data.flatMap(row => values(row,index)))].sort((a,b) => a.localeCompare(b,'vi',{numeric:true}));
            select.setAttribute('aria-label', name);
            select.replaceChildren(new Option('Tất cả ' + name.toLowerCase(), ''), ...unique.map(value => new Option(value,value)));
            if (unique.includes(previous)) select.value = previous;
        });
    }
    function apply() {
        const data = rows();
        const terms = normalizeText(search.value).split(/\s+/).filter(Boolean);
        const matched = data.filter(row => {
            const haystack = normalizeText(row.dataset.search || [...row.cells].map(cell => cell.dataset.filterValue ?? cell.textContent).join(' '));
            return terms.every(term => haystack.includes(term)) && filters.every(({index,select}) => !select.value || values(row,index).includes(select.value));
        });
        const pages = Math.max(1,Math.ceil(matched.length/pageSize)); page = Math.min(page,pages-1);
        const visible = new Set(matched.slice(page*pageSize,(page+1)*pageSize));
        data.forEach(row => row.hidden = !visible.has(row));
        if (!empty.isConnected) body.append(empty);
        emptyCell.colSpan = Math.max(1,table.tHead?.rows[0]?.cells.length || 1);
        empty.hidden = !data.length || !!matched.length;
        summary.textContent = matched.length ? `${page*pageSize+1}–${Math.min((page+1)*pageSize,matched.length)} / ${matched.length} kết quả (tổng ${data.length})` : `0 / ${data.length} kết quả`;
        prev.disabled = page === 0; next.disabled = page+1 >= pages;
        bar.hidden = !data.length; footer.hidden = !data.length;
    }
    const restart = () => { page=0; apply(); };
    search.addEventListener('input', restart);
    search.addEventListener('keydown', event => { if(event.key==='Enter') event.preventDefault(); });
    filters.forEach(({select}) => select.addEventListener('change',restart));
    reset.addEventListener('click', () => { search.value=''; filters.forEach(({select})=>select.value=''); restart(); });
    prev.addEventListener('click',()=>{page--;apply();}); next.addEventListener('click',()=>{page++;apply();});
    if (table.querySelector('input[type="checkbox"]') || table.dataset.keepEdits !== undefined) {
        const note = create('p','note','Bộ lọc chỉ thay đổi phần hiển thị; các dòng đã chọn hoặc chỉnh sửa ở trang khác vẫn được giữ khi lưu.');
        bar.after(note);
    }
    updateChoices(); apply();
    new MutationObserver(records => {
        if (records.some(record => [...record.addedNodes,...record.removedNodes].some(node => node !== empty))) {
            updateChoices(); restart();
        }
    }).observe(body,{childList:true});
});


const intakeYear = document.getElementById('intake-year');
const priorYear = document.getElementById('intake-prior-year');
if (intakeYear && priorYear) {
    const original = [...priorYear.options].map(option => option.cloneNode(true));
    function refreshPriorYears() {
        const selected = priorYear.value;
        const start = intakeYear.selectedOptions[0]?.dataset.start;
        const options = original.filter(option => !option.value || !start || (option.dataset.end && option.dataset.end < start));
        priorYear.replaceChildren(...options.map(option => option.cloneNode(true)));
        priorYear.value = options.some(option => option.value === selected) ? selected : '';
    }
    intakeYear.addEventListener('change', refreshPriorYears);
    refreshPriorYears();
}

document.querySelectorAll('input[name="ngay_sinh"][type="text"]').forEach(input => {
    input.addEventListener('input', event => {
        if (event.inputType?.startsWith('delete')) return;
        const digits = input.value.replace(/[^0-9]/g, '').slice(0, 8);
        input.value = [digits.slice(0, 2), digits.slice(2, 4), digits.slice(4)].filter(Boolean).join('/');
    });
});
