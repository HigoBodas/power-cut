// Simple SPA navigation — show/hide screen containers
(function() {
  function showScreen(screenId) {
    document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
    const target = document.getElementById(screenId);
    if (target) target.classList.add('active');
  }

  // Task rows navigate to their target screen
  document.querySelectorAll('.task-row[data-target]').forEach(row => {
    row.addEventListener('click', () => {
      if (row.classList.contains('disabled')) return;
      showScreen(row.dataset.target);
    });
  });

  // Back buttons
  document.querySelectorAll('.back-button[data-target]').forEach(btn => {
    btn.addEventListener('click', () => showScreen(btn.dataset.target));
  });

  // Primary buttons that navigate (validate, analyze)
  document.querySelectorAll('.btn-primary[data-target]').forEach(btn => {
    btn.addEventListener('click', () => showScreen(btn.dataset.target));
  });

  // Expose for other scripts
  window.showScreen = showScreen;
})();
