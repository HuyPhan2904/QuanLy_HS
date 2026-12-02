document.querySelectorAll('.confirm-delete').forEach(form => form.addEventListener('submit', event => {
    if (!confirm('Bạn có chắc muốn xóa?')) event.preventDefault();
}));
const allStudents = document.getElementById('check-all');
if (allStudents) allStudents.addEventListener('change', () => {
    document.querySelectorAll('.student-check').forEach(input => { input.checked = allStudents.checked; });
});
