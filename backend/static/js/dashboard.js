// =============================================
// Dashboard JS — index.html
// Loads stats, alerts, recent activity
// =============================================

(function () {
  'use strict';

  // Inject icons into DOM
  function initIcons() {
    const set = (id, svg) => { const el = document.getElementById(id); if (el) el.innerHTML = svg; };
    set('si-total', ICONS.folder);
    set('si-suspicious', ICONS.alert);
    set('si-normal', ICONS.check);
    set('si-clock', ICONS.clock);
    set('ic-alerts', ICONS.alert);
    set('ic-bolt', ICONS.bolt);
    set('ic-qa-upload', ICONS.upload);
    set('ic-qa-cpu', ICONS.cpu);
    set('ic-qa-table', ICONS.table);
    set('ic-qa-chain', ICONS.chain);
    set('ic-qa-export', ICONS.download);
    set('ic-recent', ICONS.clock);
  }

  async function loadDashboard() {
    try {
      const stats = await API.getStats();
      const el = (id) => document.getElementById(id);
      if (el('total-logs')) el('total-logs').textContent = stats.total || 0;
      if (el('suspicious-logs')) el('suspicious-logs').textContent = stats.suspicious || 0;
      if (el('normal-logs')) el('normal-logs').textContent = stats.normal || 0;

      if (el('last-activity')) {
        el('last-activity').textContent = stats.last_activity
          ? new Date(stats.last_activity).toLocaleString()
          : 'No activity';
      }

      const total = stats.total || 1;
      const suspPct = Math.round(((stats.suspicious || 0) / total) * 100);
      const normPct = Math.round(((stats.normal || 0) / total) * 100);
      if (el('susp-pct')) el('susp-pct').textContent = suspPct + '% of total';
      if (el('norm-pct')) el('norm-pct').textContent = normPct + '% of total';
    } catch (err) {
      console.error('Stats error:', err);
      Toast.warning('Could not load stats. Is the backend running?');
    }
  }

  async function loadAlerts() {
    try {
      const data = await API.getResults({ anomaly: 1, limit: 5 });
      const alertsEl = document.getElementById('alerts-list');
      if (!alertsEl) return;

      const logs = data.logs || [];
      if (logs.length === 0) {
        alertsEl.innerHTML = `<div class="empty-state">${ICONS.check}<h3>No suspicious activity</h3></div>`;
        return;
      }

      alertsEl.innerHTML = logs.map(log => `
        <div class="alert-item">
          <div class="alert-icon-wrap">${ICONS.alert}</div>
          <div class="alert-content">
            <h4>Suspicious Migration Detected</h4>
            <p>User <strong>${log.user_id}</strong> | Action: <strong>${log.action || 'N/A'}</strong> | Location: <strong>${log.location}</strong> | Size: <strong>${(log.file_size / 1024 / 1024).toFixed(2)} MB</strong></p>
          </div>
          <div class="alert-time">${new Date(log.timestamp).toLocaleString()}</div>
        </div>
      `).join('');
    } catch (err) { console.error('Alerts error:', err); }
  }

  async function loadRecentActivity() {
    try {
      const data = await API.getResults({ limit: 5 });
      const tbody = document.getElementById('activity-tbody');
      if (!tbody) return;

      const logs = data.logs || [];
      if (logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:30px">No logs yet. Upload a CSV to get started.</td></tr>';
        return;
      }

      tbody.innerHTML = logs.map(log => `
        <tr class="${log.anomaly ? 'anomaly' : ''}">
          <td><strong>${log.user_id}</strong></td>
          <td>${log.action || 'N/A'}</td>
          <td>${log.location}</td>
          <td>${(log.file_size / 1024 / 1024).toFixed(2)} MB</td>
          <td>${new Date(log.timestamp).toLocaleString()}</td>
          <td><span class="status-badge ${log.anomaly ? 'suspicious' : 'normal'}"><span class="status-dot-sm"></span>${log.anomaly ? 'Suspicious' : 'Normal'}</span></td>
        </tr>
      `).join('');
    } catch (err) { console.error('Activity error:', err); }
  }

  function initDetectionBtn() {
    const btn = document.getElementById('btn-run-detection');
    if (!btn) return;
    btn.addEventListener('click', async () => {
      btn.disabled = true;
      btn.innerHTML = '<div class="spinner"></div> Running AI...';
      try {
        const res = await API.runDetection();
        Toast.success('Detection complete! ' + (res.suspicious_count || 0) + ' suspicious found.');
        loadDashboard(); loadAlerts(); loadRecentActivity();
        if (typeof window.refreshCharts === 'function') window.refreshCharts();
      } catch (err) { Toast.error(err.message); }
      finally { btn.innerHTML = ICONS.cpu + ' Run AI Detection'; btn.disabled = false; }
    });
  }

  function initExportBtn() {
    const btn = document.getElementById('btn-export-data');
    if (!btn) return;
    btn.addEventListener('click', async () => {
      try {
        const data = await API.getResults({ limit: 10000 });
        const logs = data.logs || [];
        if (!logs.length) { Toast.info('No data to export.'); return; }
        
        const headers = ['user_id', 'action', 'location', 'file_size', 'timestamp', 'anomaly', 'anomaly_score'];
        const csvRows = [headers.join(',')];
        
        logs.forEach(log => {
          const row = headers.map(h => {
            let val = log[h];
            if (val === null || val === undefined) val = '';
            // Escape quotes
            val = String(val).replace(/"/g, '""');
            return `"${val}"`;
          });
          csvRows.push(row.join(','));
        });
        
        const blob = new Blob([csvRows.join('\\n')], { type: 'text/csv' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `cloud_security_export_${new Date().toISOString().slice(0,10)}.csv`;
        a.click();
        URL.revokeObjectURL(url);
        Toast.success('Data exported successfully.');
      } catch (err) {
        Toast.error('Export failed: ' + err.message);
      }
    });
  }

  window.addEventListener('DOMContentLoaded', () => {
    initIcons();
    loadDashboard(); loadAlerts(); loadRecentActivity(); initDetectionBtn(); initExportBtn();
    setInterval(() => { loadDashboard(); loadRecentActivity(); }, 30000);
  });
})();
