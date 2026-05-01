// =============================================
// Results JS — results.html
// Table rendering, filters, search, pagination, CSV export
// =============================================

let currentFilter = 'all';
let currentPage = 1;
const PAGE_SIZE = 20;
let allLogs = [];

function initResultIcons() {
  const set = (id, svg) => { const el = document.getElementById(id); if (el) el.innerHTML = svg; };
  set('ic-download', ICONS.download);
  set('ic-cpu-detect', ICONS.cpu);
}

async function loadResults() {
  const loadingEl = document.getElementById('results-loading');
  if (loadingEl) loadingEl.style.display = 'flex';
  try {
    const data = await API.getResults();
    allLogs = data.logs || [];
    renderTable();
    updateSummary();
  } catch (err) {
    Toast.error('Failed to load results: ' + err.message);
    const tbody = document.getElementById('results-tbody');
    if (tbody) tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:var(--accent-red);padding:40px">Could not connect to backend.</td></tr>`;
  } finally { if (loadingEl) loadingEl.style.display = 'none'; }
}

function renderTable() {
  const tbody = document.getElementById('results-tbody');
  if (!tbody) return;

  let filtered = allLogs;
  if (currentFilter === 'suspicious') filtered = allLogs.filter(l => l.anomaly);
  if (currentFilter === 'normal') filtered = allLogs.filter(l => !l.anomaly);

  const searchVal = (document.getElementById('search-input')?.value || '').toLowerCase();
  if (searchVal) {
    filtered = filtered.filter(l =>
      (l.user_id || '').toLowerCase().includes(searchVal) ||
      (l.action || '').toLowerCase().includes(searchVal) ||
      (l.location || '').toLowerCase().includes(searchVal)
    );
  }

  const countEl = document.getElementById('results-count');
  if (countEl) countEl.textContent = filtered.length + ' logs';

  const start = (currentPage - 1) * PAGE_SIZE;
  const paged = filtered.slice(start, start + PAGE_SIZE);

  if (paged.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8"><div class="empty-state">${ICONS.search}<h3>No logs found</h3></div></td></tr>`;
    return;
  }

  tbody.innerHTML = paged.map((log, i) => `
    <tr class="${log.anomaly ? 'anomaly' : ''}">
      <td>${start + i + 1}</td>
      <td><strong>${log.user_id}</strong></td>
      <td>${log.action || 'N/A'}</td>
      <td>${log.location}</td>
      <td>${(log.file_size / 1024 / 1024).toFixed(2)} MB</td>
      <td>${new Date(log.timestamp).toLocaleString()}</td>
      <td><span class="status-badge ${log.anomaly ? 'suspicious' : 'normal'}"><span class="status-dot-sm"></span>${log.anomaly ? 'Suspicious' : 'Normal'}</span></td>
      <td style="font-family:monospace;font-size:11px;color:var(--text-muted);max-width:100px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${log.hash_value || ''}">${log.hash_value ? log.hash_value.substring(0, 16) + '...' : '—'}</td>
    </tr>`).join('');

  const totalPages = Math.ceil(filtered.length / PAGE_SIZE);
  renderPagination(totalPages, filtered.length);
}

function renderPagination(totalPages, total) {
  const el = document.getElementById('pagination');
  if (!el || totalPages <= 1) { if (el) el.innerHTML = ''; return; }
  el.innerHTML = `<div style="display:flex;align-items:center;gap:8px">
    <button class="btn btn-secondary" onclick="changePage(${currentPage - 1})" ${currentPage === 1 ? 'disabled' : ''}>Prev</button>
    <span style="color:var(--text-muted);font-size:13px">Page ${currentPage} of ${totalPages} (${total} logs)</span>
    <button class="btn btn-secondary" onclick="changePage(${currentPage + 1})" ${currentPage === totalPages ? 'disabled' : ''}>Next</button>
  </div>`;
}

function changePage(page) { if (page < 1) return; currentPage = page; renderTable(); }

function updateSummary() {
  const total = allLogs.length;
  const suspicious = allLogs.filter(l => l.anomaly).length;
  const el = document.getElementById('results-summary');
  if (el) el.innerHTML = `<span class="card-badge badge-blue">${total} Total</span><span class="card-badge badge-red">${suspicious} Suspicious</span><span class="card-badge badge-green">${total - suspicious} Normal</span>`;
}

function setFilter(filter) {
  currentFilter = filter; currentPage = 1;
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  const btn = document.getElementById('filter-' + filter);
  if (btn) btn.classList.add('active');
  renderTable();
}

function exportCSV() {
  try {
    let filtered = allLogs;
    if (currentFilter === 'suspicious') filtered = allLogs.filter(l => l.anomaly);
    if (currentFilter === 'normal') filtered = allLogs.filter(l => !l.anomaly);
    const headers = ['ID', 'User', 'Action', 'Location', 'File Size (MB)', 'Timestamp', 'Status', 'Hash'];
    const rows = filtered.map(l => [l.id, l.user_id, l.action, l.location, (l.file_size/1024/1024).toFixed(2), new Date(l.timestamp).toLocaleString(), l.anomaly?'Suspicious':'Normal', l.hash_value||'']);
    const csv = [headers,...rows].map(r => r.map(v => `"${v}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = `results_${new Date().toISOString().split('T')[0]}.csv`; a.click();
    URL.revokeObjectURL(url);
    Toast.success('CSV exported successfully!');
  } catch (err) { Toast.error('Export failed: ' + err.message); }
}

window.addEventListener('DOMContentLoaded', () => {
  initResultIcons();
  loadResults();
  const searchInput = document.getElementById('search-input');
  if (searchInput) searchInput.addEventListener('input', () => { currentPage = 1; renderTable(); });
  const params = new URLSearchParams(window.location.search);
  if (params.get('filter') === 'suspicious') setFilter('suspicious');
  const detectBtn = document.getElementById('btn-run-detection');
  if (detectBtn) {
    detectBtn.addEventListener('click', async () => {
      detectBtn.disabled = true; detectBtn.innerHTML = '<div class="spinner"></div> Running...';
      try { const res = await API.runDetection(); Toast.success('Detection complete! ' + (res.suspicious_count || 0) + ' suspicious found.'); loadResults(); }
      catch (err) { Toast.error(err.message); }
      finally { detectBtn.innerHTML = ICONS.cpu + ' Run Detection'; detectBtn.disabled = false; }
    });
  }
});
