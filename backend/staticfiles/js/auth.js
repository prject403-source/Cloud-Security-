// =============================================
// Auth JS - login/register/logout, sidebar, session UX
// =============================================

(function () {
  'use strict';

  function initTheme() {
    if (localStorage.getItem('theme') === 'dark') {
      document.documentElement.classList.add('dark-mode');
    }
    if (localStorage.getItem('animations') === 'off') {
      document.documentElement.style.setProperty('--duration', '0s');
    }
  }

  function currentPageId() {
    const path = window.location.pathname;
    if (path === '/' || path === '') return 'dashboard';
    if (path.startsWith('/upload')) return 'upload';
    if (path.startsWith('/results')) return 'results';
    if (path.startsWith('/blockchain')) return 'blockchain';
    if (path.startsWith('/settings')) return 'settings';
    if (path.startsWith('/login')) return 'login';
    return 'dashboard';
  }

  function initSidebar() {
    const sidebar = document.getElementById('sidebar');
    if (sidebar && typeof renderSidebar === 'function') {
      sidebar.innerHTML = renderSidebar(currentPageId());
    }
  }

  function initUserInfo() {
    const name = localStorage.getItem('username') || 'User';
    const nameEl = document.getElementById('user-name');
    const avatarEl = document.getElementById('user-avatar');
    if (nameEl) nameEl.textContent = name;
    if (avatarEl) avatarEl.textContent = name[0].toUpperCase();
  }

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

  function setAuthError(message) {
    const errEl = document.getElementById('auth-error');
    if (!errEl) return;
    errEl.textContent = message;
    errEl.style.display = message ? 'block' : 'none';
  }

  function getNextPath() {
    const params = new URLSearchParams(window.location.search);
    const next = params.get('next') || '/';
    if (!next.startsWith('/') || next.startsWith('//')) return '/';
    return next;
  }

  async function loginUser() {
    const btn = document.getElementById('login-btn');
    const username = (document.getElementById('login-username')?.value || '').trim();
    const password = document.getElementById('login-password')?.value || '';

    if (!username || !password) {
      setAuthError('Username and password are required.');
      return;
    }

    if (btn) {
      btn.disabled = true;
      btn.innerHTML = '<div class="spinner"></div> Signing in...';
    }
    setAuthError('');

    try {
      const result = await API.login(username, password);
      localStorage.setItem('username', result.username || username);
      if (result.email) localStorage.setItem('user_email', result.email);
      window.location.href = getNextPath();
    } catch (err) {
      setAuthError(err.message || 'Login failed.');
      if (btn) {
        btn.disabled = false;
        btn.textContent = 'Login';
      }
    }
  }

  async function registerUser() {
    const btn = document.getElementById('register-btn');
    const username = (document.getElementById('register-username')?.value || '').trim();
    const email = (document.getElementById('register-email')?.value || '').trim();
    const password = document.getElementById('register-password')?.value || '';

    if (!username || !email || !password) {
      setAuthError('Username, email, and password are required.');
      return;
    }

    if (btn) {
      btn.disabled = true;
      btn.innerHTML = '<div class="spinner"></div> Creating account...';
    }
    setAuthError('');

    try {
      const result = await API.register(username, email, password);
      localStorage.setItem('username', result.username || username);
      localStorage.setItem('user_email', result.email || email);
      window.location.href = getNextPath();
    } catch (err) {
      setAuthError(err.message || 'Registration failed.');
      if (btn) {
        btn.disabled = false;
        btn.textContent = 'Register';
      }
    }
  }

  async function logoutUser() {
    try {
      await API.logout();
    } catch (err) {
      // Proceed with local cleanup even if server already expired session.
    }

    localStorage.removeItem('username');
    localStorage.removeItem('user_email');
    window.location.href = '/login/';
  }

  function bindLogout() {
    const navBtn = document.getElementById('nav-logout');
    if (navBtn) {
      navBtn.addEventListener('click', async (e) => {
        e.preventDefault();
        await logoutUser();
      });
    }

    const settingsBtn = document.getElementById('btn-logout-settings');
    if (settingsBtn) {
      settingsBtn.addEventListener('click', async () => {
        await logoutUser();
      });
    }
  }

  function toggleAuthForms(showRegister) {
    const loginWrap = document.getElementById('login-form-wrap');
    const registerWrap = document.getElementById('register-form-wrap');
    if (!loginWrap || !registerWrap) return;
    loginWrap.style.display = showRegister ? 'none' : 'block';
    registerWrap.style.display = showRegister ? 'block' : 'none';
    setAuthError('');
  }

  function initLoginPage() {
    if (currentPageId() !== 'login') return;

    const loginBtn = document.getElementById('login-btn');
    const registerBtn = document.getElementById('register-btn');
    const showRegister = document.getElementById('show-register');
    const showLogin = document.getElementById('show-login');

    if (loginBtn) loginBtn.addEventListener('click', loginUser);
    if (registerBtn) registerBtn.addEventListener('click', registerUser);
    if (showRegister) {
      showRegister.addEventListener('click', (e) => {
        e.preventDefault();
        toggleAuthForms(true);
      });
    }
    if (showLogin) {
      showLogin.addEventListener('click', (e) => {
        e.preventDefault();
        toggleAuthForms(false);
      });
    }

    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter') return;
      if (document.getElementById('register-form-wrap')?.style.display === 'block') {
        registerUser();
      } else {
        loginUser();
      }
    });

    API.getSession()
      .then((session) => {
        if (session && session.authenticated === true) {
          window.location.href = getNextPath();
        }
      })
      .catch(() => {
        // No-op on login page.
      });
  }

  function syncSessionProfile() {
    if (currentPageId() === 'login') return;

    API.getSession()
      .then((session) => {
        if (session.authenticated) {
          localStorage.setItem('username', session.username || 'User');
          if (session.email) localStorage.setItem('user_email', session.email);
          initUserInfo();
        }
      })
      .catch(() => {
        // Redirect handled by apiFetch on 401/403.
      });
  }

  window.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initSidebar();
    initUserInfo();
    bindLogout();
    initMobileMenu();
    initLoginPage();
    syncSessionProfile();
  });

  window.registerUser = registerUser;
  window.loginUser = loginUser;
  window.logoutUser = logoutUser;
})();
