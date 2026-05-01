// =============================================
// API Module — Cloud Security Dashboard
// Base URL: http://127.0.0.1:8000/api/
// =============================================

const BASE_URL = 'http://127.0.0.1:8000/api/';

const API = {
  url(path) { return BASE_URL + path; },

  headers(includeContentType = true) {
    const h = {};
    const token = localStorage.getItem('auth_token');
    if (token) h['Authorization'] = `Token ${token}`;
    if (includeContentType) h['Content-Type'] = 'application/json';
    return h;
  },

  async uploadLogs(file) {
    const formData = new FormData();
    formData.append('file', file);
    const token = localStorage.getItem('auth_token');
    const headers = {};
    if (token) headers['Authorization'] = `Token ${token}`;
    const res = await fetch(this.url('upload/'), { method:'POST', headers, body:formData });
    if (!res.ok) { const err = await res.json().catch(()=>({})); throw new Error(err.error || `Upload failed (${res.status})`); }
    return res.json();
  },

  async runDetection() {
    const res = await fetch(this.url('detect/'), { method:'GET', headers:this.headers(false) });
    if (!res.ok) { const err = await res.json().catch(()=>({})); throw new Error(err.error || `Detection failed (${res.status})`); }
    return res.json();
  },

  async getResults(params = {}) {
    const qs = new URLSearchParams(params).toString();
    const res = await fetch(this.url('results/') + (qs ? '?'+qs : ''), { method:'GET', headers:this.headers(false) });
    if (!res.ok) throw new Error(`Results fetch failed (${res.status})`);
    return res.json();
  },

  async getBlockchainLogs() {
    const res = await fetch(this.url('blockchain/'), { method:'GET', headers:this.headers(false) });
    if (!res.ok) throw new Error(`Blockchain fetch failed (${res.status})`);
    return res.json();
  },

  async getStats() {
    const res = await fetch(this.url('stats/'), { method:'GET', headers:this.headers(false) });
    if (!res.ok) throw new Error(`Stats fetch failed (${res.status})`);
    return res.json();
  },

  async login(username, password) {
    const res = await fetch(this.url('auth/login/'), { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({username, password}) });
    if (!res.ok) { const err = await res.json().catch(()=>({})); throw new Error(err.error || 'Invalid credentials'); }
    return res.json();
  },
};

// =============================================
// Toast Notification System (no emojis)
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
  success(msg) { this.show(msg, 'success'); },
  error(msg) { this.show(msg, 'error', 5000); },
  info(msg) { this.show(msg, 'info'); },
  warning(msg) { this.show(msg, 'warning'); },
};

// =============================================
// Auth Guard
// =============================================
function requireAuth() {
  const token = localStorage.getItem('auth_token');
  const currentPage = window.location.pathname.split('/').pop() || 'index.html';
  if (!token && currentPage !== 'login.html') {
    window.location.href = 'login.html';
  }
}

window.addEventListener('DOMContentLoaded', () => {
  const page = window.location.pathname.split('/').pop() || 'index.html';
  if (page !== 'login.html') requireAuth();
  Toast.init();
});
