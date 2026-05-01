// =============================================
// API module - Cloud Security Dashboard
// Session-based auth with CSRF support
// =============================================

const BASE_URL = '/api/';

function getCookie(name) {
  const cookies = document.cookie ? document.cookie.split('; ') : [];
  for (const cookie of cookies) {
    const [key, value] = cookie.split('=');
    if (key === name) return decodeURIComponent(value);
  }
  return null;
}

async function apiFetch(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const headers = new Headers(options.headers || {});

  if (method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS' && !headers.has('X-CSRFToken')) {
    const csrfToken = getCookie('csrftoken');
    if (csrfToken) headers.set('X-CSRFToken', csrfToken);
  }

  const response = await fetch(BASE_URL + path, {
    credentials: 'same-origin',
    cache: 'no-store',
    ...options,
    headers,
  });

  if (response.status === 401 || response.status === 403) {
    const isLoginPage = window.location.pathname.startsWith('/login');
    if (!isLoginPage) {
      window.location.href = '/login/';
    }
  }

  return response;
}

const API = {
  async uploadLogs(file) {
    const formData = new FormData();
    formData.append('file', file);
    const res = await apiFetch('upload/', { method: 'POST', body: formData });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || `Upload failed (${res.status})`);
    }
    return res.json();
  },

  async runDetection() {
    const res = await apiFetch('detect/', { method: 'GET' });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || `Detection failed (${res.status})`);
    }
    return res.json();
  },

  async getResults(params = {}) {
    const qs = new URLSearchParams(params).toString();
    const res = await apiFetch('results/' + (qs ? '?' + qs : ''), { method: 'GET' });
    if (!res.ok) throw new Error(`Results fetch failed (${res.status})`);
    return res.json();
  },

  async getBlockchainLogs() {
    const res = await apiFetch('blockchain/', { method: 'GET' });
    if (!res.ok) throw new Error(`Blockchain fetch failed (${res.status})`);
    return res.json();
  },

  async verifyBlockchainHash(hash) {
    const res = await apiFetch('blockchain/verify/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ hash }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || `Verification failed (${res.status})`);
    }
    return res.json();
  },

  async getBlockchainStatus() {
    const res = await apiFetch('blockchain/status/', { method: 'GET' });
    if (!res.ok) throw new Error(`Blockchain status failed (${res.status})`);
    return res.json();
  },

  async getStats() {
    const res = await apiFetch('stats/', { method: 'GET' });
    if (!res.ok) throw new Error(`Stats fetch failed (${res.status})`);
    return res.json();
  },

  async login(username, password) {
    const res = await apiFetch('login/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || 'Invalid credentials');
    }
    return res.json();
  },

  async register(username, email, password) {
    const res = await apiFetch('register/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, email, password }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || 'Registration failed');
    }
    return res.json();
  },

  async logout() {
    const res = await apiFetch('logout/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || 'Logout failed');
    }
    return res.json();
  },

  async getSession() {
    const res = await apiFetch('session/', { method: 'GET' });
    if (!res.ok) throw new Error('Failed to read session state');
    return res.json();
  },
};

// =============================================
// Toast Notification System
// =============================================
const Toast = {
  container: null,
  init() {
    if (this.container) return;
    this.container = document.createElement('div');
    this.container.className = 'toast-container';
    document.body.appendChild(this.container);
  },
  show(message, type = 'info', duration = 3500) {
    if (!this.container) this.init();
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span style="font-weight:700;text-transform:uppercase;font-size:10px;letter-spacing:.5px;opacity:.7">${type}</span><span>${message}</span>`;
    this.container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100px)';
      toast.style.transition = 'all 0.3s';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  },
  success(msg) {
    this.show(msg, 'success');
  },
  error(msg) {
    this.show(msg, 'error', 5000);
  },
  info(msg) {
    this.show(msg, 'info');
  },
  warning(msg) {
    this.show(msg, 'warning');
  },
};

window.addEventListener('DOMContentLoaded', () => {
  Toast.init();
});
