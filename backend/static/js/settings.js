// =============================================
// Settings JS — settings.html
// Profile save, dark mode toggle, notifications
// =============================================

(function () {
  'use strict';

  function initIcons() {
    const set = (id, svg) => { const el = document.getElementById(id); if (el) el.innerHTML = svg; };
    set('ic-user-profile', ICONS.user);
    set('ic-shield-role', ICONS.shield);
    set('ic-save-btn', ICONS.save);
    set('ic-sparkles', ICONS.sparkles);
    set('si-theme', ICONS.moon);
    set('si-anim', ICONS.sparkles);
    set('ic-bell-notif', ICONS.bell);
    set('si-alert-notif', ICONS.alert);
    set('si-refresh-notif', ICONS.refresh);
    set('ic-gear-sys', ICONS.settings);
    set('ic-alert-danger', ICONS.alert);
  }

  function initSettings() {
    const name = localStorage.getItem('username') || 'Admin';
    const el = (id) => document.getElementById(id);

    if (el('settings-display-name')) el('settings-display-name').value = name;
    if (el('settings-email')) el('settings-email').value = localStorage.getItem('user_email') || 'admin@cloudsecure.ai';
    if (el('profile-name')) el('profile-name').textContent = name;
    if (el('profile-avatar')) el('profile-avatar').textContent = name[0].toUpperCase();

    // Save profile
    const saveBtn = el('btn-save-profile');
    if (saveBtn) {
      saveBtn.addEventListener('click', () => {
        const newName = el('settings-display-name')?.value.trim();
        const newEmail = el('settings-email')?.value.trim();
        if (newName) {
          localStorage.setItem('username', newName);
          if (el('profile-name')) el('profile-name').textContent = newName;
          if (el('profile-avatar')) el('profile-avatar').textContent = newName[0].toUpperCase();
          if (el('user-name')) el('user-name').textContent = newName;
          if (el('user-avatar')) el('user-avatar').textContent = newName[0].toUpperCase();
        }
        if (newEmail) localStorage.setItem('user_email', newEmail);
        Toast.success('Profile updated successfully!');
      });
    }

    // Dark mode toggle
    const themeToggle = el('toggle-dark-mode');
    if (themeToggle) {
      themeToggle.checked = localStorage.getItem('theme') === 'dark';
      themeToggle.addEventListener('change', () => {
        const isDark = themeToggle.checked;
        document.documentElement.classList.toggle('dark-mode', isDark);
        localStorage.setItem('theme', isDark ? 'dark' : 'light');
        Toast.info(isDark ? 'Dark mode enabled' : 'Light mode enabled');
        if (typeof window.refreshCharts === 'function') window.refreshCharts();
      });
    }

    // Animations toggle
    const animToggle = el('toggle-animations');
    if (animToggle) {
      animToggle.checked = localStorage.getItem('animations') !== 'off';
      animToggle.addEventListener('change', () => {
        document.documentElement.style.setProperty('--duration', animToggle.checked ? '0.2s' : '0s');
        localStorage.setItem('animations', animToggle.checked ? 'on' : 'off');
        Toast.info(animToggle.checked ? 'Animations enabled' : 'Animations disabled');
      });
    }

    // Alert toggle
    const alertToggle = el('toggle-alerts');
    if (alertToggle) {
      alertToggle.checked = localStorage.getItem('alerts') !== 'off';
      alertToggle.addEventListener('change', () => {
        localStorage.setItem('alerts', alertToggle.checked ? 'on' : 'off');
        Toast.info(alertToggle.checked ? 'Alerts enabled' : 'Alerts disabled');
      });
    }

    // Auto-refresh toggle
    const refreshToggle = el('toggle-auto-refresh');
    if (refreshToggle) {
      refreshToggle.checked = localStorage.getItem('autoRefresh') !== 'off';
      refreshToggle.addEventListener('change', () => {
        localStorage.setItem('autoRefresh', refreshToggle.checked ? 'on' : 'off');
        Toast.info(refreshToggle.checked ? 'Auto-refresh enabled' : 'Auto-refresh disabled');
      });
    }

    // Logout
    const logoutBtn = el('btn-logout-settings');
    if (logoutBtn) {
      logoutBtn.addEventListener('click', () => {
        localStorage.removeItem('auth_token');
        localStorage.removeItem('username');
        window.location.href = 'login.html';
      });
    }
  }

  window.addEventListener('DOMContentLoaded', () => { initIcons(); initSettings(); });
})();
