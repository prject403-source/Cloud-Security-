// =============================================
// Auth JS — Handles login/logout, user session, sidebar render, mobile menu
// Used across ALL pages
// =============================================

(function () {
  'use strict';

  // ── Detect current page ──
  function currentPageId() {
    const page = window.location.pathname.split('/').pop() || 'index.html';
    const map = {
      'index.html': 'dashboard', 'upload.html': 'upload', 'results.html': 'results',
      'blockchain.html': 'blockchain', 'settings.html': 'settings',
    };
    return map[page] || 'dashboard';
  }

  // ── Render sidebar with icons ──
  function initSidebar() {
    const sidebar = document.getElementById('sidebar');
    if (sidebar && typeof renderSidebar === 'function') {
      sidebar.innerHTML = renderSidebar(currentPageId());
    }
  }

  // ── Set user info ──
  function initUserInfo() {
    const name = localStorage.getItem('username') || 'Admin';
    const nameEl = document.getElementById('user-name');
    const avatarEl = document.getElementById('user-avatar');
    if (nameEl) nameEl.textContent = name;
    if (avatarEl) avatarEl.textContent = name[0].toUpperCase();
  }

  // ── Logout ──
  function logout() {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('username');
    window.location.href = 'login.html';
  }

  function bindLogout() {
    const btn = document.getElementById('nav-logout');
    if (btn) btn.addEventListener('click', (e) => { e.preventDefault(); logout(); });
  }

  // ── Mobile sidebar ──
  function initMobileMenu() {
    const toggle = document.getElementById('menu-toggle');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebar-overlay');
    if (toggle && sidebar) {
      toggle.innerHTML = typeof ICONS !== 'undefined' ? ICONS.menu : '&#9776;';
      toggle.addEventListener('click', () => {
        sidebar.classList.toggle('open');
        if (overlay) overlay.classList.toggle('active');
      });
    }
    if (overlay && sidebar) {
      overlay.addEventListener('click', () => {
        sidebar.classList.remove('open');
        overlay.classList.remove('active');
      });
    }
  }

  // ── Login page ──
  function initLoginPage() {
    const page = window.location.pathname.split('/').pop() || 'index.html';
    if (page !== 'login.html') return;
    if (localStorage.getItem('auth_token')) { window.location.href = 'index.html'; return; }

    const loginBtn = document.getElementById('login-btn');
    const emailInput = document.getElementById('email-input');
    const passwordInput = document.getElementById('password-input');
    const errEl = document.getElementById('login-error');
    if (!loginBtn) return;

    async function doLogin() {
      const email = emailInput ? emailInput.value.trim() : '';
      const password = passwordInput ? passwordInput.value : '';
      if (!email || !password) {
        if (errEl) { errEl.textContent = 'Please enter username and password.'; errEl.style.display = 'block'; }
        return;
      }
      loginBtn.disabled = true;
      loginBtn.innerHTML = '<div class="spinner"></div> Signing in...';
      if (errEl) errEl.style.display = 'none';

      try {
        const result = await API.login(email, password);
        localStorage.setItem('auth_token', result.token);
        localStorage.setItem('username', result.username || email.split('@')[0]);
        Toast.success('Welcome back, ' + (result.username || email) + '!');
        setTimeout(() => window.location.href = 'index.html', 600);
      } catch (err) {
        // Demo fallback
        if (email === 'admin' && password === 'admin123') {
          localStorage.setItem('auth_token', 'demo_token_' + Date.now());
          localStorage.setItem('username', 'Admin');
          Toast.success('Welcome back, Admin!');
          setTimeout(() => window.location.href = 'index.html', 600);
        } else {
          if (errEl) { errEl.textContent = err.message || 'Login failed.'; errEl.style.display = 'block'; }
          loginBtn.innerHTML = 'Sign In'; loginBtn.disabled = false;
        }
      }
    }

    loginBtn.addEventListener('click', doLogin);
    document.addEventListener('keydown', (e) => { if (e.key === 'Enter') doLogin(); });
  }

  // ── Init ──
  window.addEventListener('DOMContentLoaded', () => {
    initSidebar();
    initUserInfo();
    bindLogout();
    initMobileMenu();
    initLoginPage();
  });

  window.logout = logout;
})();
