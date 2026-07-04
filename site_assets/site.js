// QNA Workbook JavaScript - Toggle & Interactive Features

document.addEventListener('DOMContentLoaded', function() {
  // ===== TOGGLE ANSWER =====
  const toggleBtn = document.querySelector('.toggle-btn');
  const answerContent = document.querySelector('.answer-column .page-content');

  if (toggleBtn && answerContent) {
    toggleBtn.addEventListener('click', function() {
      const isHidden = answerContent.style.display === 'none' || answerContent.classList.contains('hidden-answer');

      if (isHidden) {
        answerContent.style.display = '';
        answerContent.classList.remove('hidden-answer');
        this.textContent = '×';
      } else {
        answerContent.style.display = 'none';
        answerContent.classList.add('hidden-answer');
        this.textContent = '+';
      }
    });
  }

  // ===== YEAR SELECTOR =====
  const yearSelector = document.querySelector('.year-selector');
  if (yearSelector) {
    yearSelector.addEventListener('change', function() {
      if (this.value) {
        window.location.href = this.value;
      }
    });
  }

  // ===== PAPER SELECTOR =====
  const paperSelector = document.querySelector('.paper-selector');
  if (paperSelector) {
    paperSelector.addEventListener('change', function() {
      if (this.value) {
        window.location.href = this.value;
      }
    });
  }

  // ===== QUESTION SELECTOR =====
  const questionSelector = document.querySelector('.question-selector');
  if (questionSelector) {
    questionSelector.addEventListener('change', function() {
      if (this.value) {
        window.location.href = this.value;
      }
    });
  }

  // ===== SEARCH FILTER =====
  const navSearch = document.querySelector('[data-nav-search]');
  const navContainer = document.querySelector('.nav-question-list');
  if (navSearch && navContainer) {
    navSearch.addEventListener('input', function() {
      const query = this.value.toLowerCase().trim();
      const items = navContainer.querySelectorAll('.nav-question-item');
      items.forEach(function(item) {
        const text = item.textContent.toLowerCase();
        item.style.display = (!query || text.includes(query)) ? '' : 'none';
      });
    });
  }

  // ===== HIGHLIGHT ACTIVE NAV ITEM =====
  const currentPath = window.location.pathname;
  const navItems = document.querySelectorAll('.nav-question-item');
  navItems.forEach(function(link) {
    if (link.getAttribute('href') && currentPath.endsWith(link.getAttribute('href'))) {
      link.classList.add('active');
    }
  });

  // ===== KEYBOARD SHORTCUTS =====
  document.addEventListener('keydown', function(e) {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

    // 'a' key to toggle answers
    if (e.key === 'a' && !e.ctrlKey && !e.metaKey) {
      const toggleBtn = document.querySelector('.toggle-btn');
      if (toggleBtn) {
        e.preventDefault();
        toggleBtn.click();
      }
    }
  });
});