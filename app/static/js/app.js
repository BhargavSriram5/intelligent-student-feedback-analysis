/**
 * Global application utilities: character counters, rating widgets,
 * toasts, and responsive navigation.
 */

document.addEventListener('DOMContentLoaded', () => {
  // 1. Character Counter for Textarea
  const feedbackInput = document.getElementById('feedback-text');
  const charCounter = document.getElementById('char-count');
  const submitBtn = document.getElementById('submit-btn');

  if (feedbackInput && charCounter) {
    const minChars = 15;
    const maxChars = 1000;

    const updateCounter = () => {
      const len = feedbackInput.value.trim().length;
      charCounter.textContent = `${len} / ${maxChars} chars`;

      if (len < minChars) {
        charCounter.style.color = 'var(--negative-text)';
        if (submitBtn) submitBtn.disabled = true;
      } else if (len > maxChars) {
        charCounter.style.color = 'var(--negative-text)';
        if (submitBtn) submitBtn.disabled = true;
      } else {
        charCounter.style.color = 'var(--text-muted)';
        if (submitBtn) submitBtn.disabled = false;
      }
    };

    feedbackInput.addEventListener('input', updateCounter);
    updateCounter();
  }

  // 2. Auto-dismiss alerts after 5 seconds
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      alert.style.transition = 'opacity 0.4s ease';
      alert.style.opacity = '0';
      setTimeout(() => alert.remove(), 400);
    }, 5000);
  });

  // 3. Mobile sidebar toggle
  const sidebarToggle = document.getElementById('sidebar-toggle');
  const sidebar = document.querySelector('.sidebar');
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener('click', () => {
      sidebar.classList.toggle('open');
    });
  }
});

/**
 * Surface temporary non-intrusive toast alert.
 */
function showToast(message, type = 'info') {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;

  if (type === 'success') {
    toast.style.borderLeftColor = 'var(--positive)';
  } else if (type === 'danger') {
    toast.style.borderLeftColor = 'var(--negative)';
  }

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    setTimeout(() => toast.remove(), 300);
  }, 4500);
}
