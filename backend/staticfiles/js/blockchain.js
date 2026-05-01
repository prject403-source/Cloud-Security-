// =============================================
// Blockchain JS — blockchain.html
// Load hashes, verify, copy
// =============================================

(function () {
  'use strict';

  function initIcons() {
    const set = (id, svg) => { const el = document.getElementById(id); if (el) el.innerHTML = svg; };
    set('si-bc-total', ICONS.chain);
    set('si-bc-contract', ICONS.file);
    set('si-bc-network', ICONS.globe);
    set('ic-chain-list', ICONS.chain);
    set('ic-search-verify', ICONS.search);
    set('ic-info', ICONS.shield);
    set('ic-refresh-bc', ICONS.refresh);
  }

  async function loadBlockchainLogs() {
    const container = document.getElementById('blockchain-list');
    const loadingEl = document.getElementById('bc-loading');
    if (loadingEl) loadingEl.style.display = 'flex';

    try {
      const data = await API.getBlockchainLogs();
      const hashes = data.hashes || [];
      const countEl = document.getElementById('bc-count');
      if (countEl) countEl.textContent = hashes.length;

      const statusEl = document.getElementById('bc-status');
      if (statusEl) {
        statusEl.innerHTML = data.blockchain_connected
          ? '<span class="status-badge normal"><span class="status-dot-sm"></span>Blockchain Connected</span>'
          : '<span class="status-badge suspicious"><span class="status-dot-sm"></span>Offline (DB Mode)</span>';
      }

      if (!container) return;
      if (hashes.length === 0) {
        container.innerHTML = `<div class="empty-state">${ICONS.chain}<h3>No blockchain records yet</h3><p style="margin-top:6px;font-size:13px">Run AI detection to generate and store hashes.</p></div>`;
        return;
      }

      container.innerHTML = hashes.map((h, i) => `
        <div class="hash-item" data-hash="${h.hash}">
          <div class="hash-icon-wrap">${ICONS.chain}</div>
          <div style="flex:1;min-width:0">
            <div class="hash-value">${h.hash}</div>
            <div class="hash-meta">Block #${h.index !== undefined ? h.index : i} | ${h.timestamp ? new Date(h.timestamp).toLocaleString() : 'N/A'}${h.user_id ? ' | User: ' + h.user_id : ''}${h.action ? ' | ' + h.action : ''}</div>
          </div>
          <div style="text-align:right;flex-shrink:0">
            <span style="color:var(--accent-cyan);font-size:11px;font-weight:600">#${i + 1}</span>
            <div style="font-size:10px;color:var(--text-muted);margin-top:2px">Click to copy</div>
          </div>
        </div>`).join('');

      container.querySelectorAll('.hash-item').forEach(item => {
        item.addEventListener('click', () => copyHash(item.getAttribute('data-hash')));
      });

      updateBlockchainStats(data);
    } catch (err) {
      Toast.error('Failed to load blockchain logs: ' + err.message);
      if (container) container.innerHTML = `<div class="empty-state">${ICONS.alert}<h3>Connection Error</h3><p style="margin-top:6px;font-size:13px;color:var(--text-muted)">${err.message}</p></div>`;
    } finally { if (loadingEl) loadingEl.style.display = 'none'; }
  }

  function updateBlockchainStats(data) {
    const hashes = data.hashes || [];
    const el = (id) => document.getElementById(id);
    if (el('bc-total')) el('bc-total').textContent = hashes.length;
    if (el('bc-contract')) el('bc-contract').textContent = data.contract_address ? data.contract_address.substring(0, 10) + '...' : 'N/A (DB Mode)';
    if (el('bc-network')) el('bc-network').textContent = data.network || 'Local / DB';
  }

  function copyHash(hash) {
    navigator.clipboard.writeText(hash).then(() => Toast.success('Hash copied to clipboard!')).catch(() => {
      const el = document.createElement('textarea'); el.value = hash; document.body.appendChild(el); el.select(); document.execCommand('copy'); document.body.removeChild(el);
      Toast.success('Hash copied!');
    });
  }

  window.loadBlockchainLogs = loadBlockchainLogs;

  window.verifyHash = async function () {
    const input = document.getElementById('verify-input');
    const resultEl = document.getElementById('verify-result');
    if (!input || !input.value.trim()) { Toast.warning('Please enter a hash to verify.'); return; }
    const hash = input.value.trim();
    if (resultEl) resultEl.innerHTML = '<div style="color:var(--text-muted);font-size:13px;margin-top:12px"><div class="spinner" style="display:inline-block;margin-right:8px"></div>Verifying...</div>';

    try {
      const data = await API.getBlockchainLogs();
      const found = (data.hashes || []).find(h => h.hash === hash);
      resultEl.innerHTML = found
        ? `<div style="padding:14px;background:var(--accent-green-light);border:1px solid rgba(34,197,94,.15);border-radius:var(--radius);margin-top:12px"><h4 style="color:var(--accent-green);font-size:13px;font-weight:700;margin-bottom:4px">Hash Verified</h4><p style="font-size:12px;color:var(--text-secondary)">This hash exists in the audit trail.</p></div>`
        : `<div style="padding:14px;background:var(--accent-red-light);border:1px solid rgba(239,68,68,.15);border-radius:var(--radius);margin-top:12px"><h4 style="color:var(--accent-red);font-size:13px;font-weight:700;margin-bottom:4px">Hash Not Found</h4><p style="font-size:12px;color:var(--text-secondary)">This hash does not exist in the blockchain audit trail.</p></div>`;
    } catch (err) { if (resultEl) resultEl.innerHTML = `<div style="color:var(--accent-red);font-size:13px;margin-top:12px">Error: ${err.message}</div>`; }
  };

  window.addEventListener('DOMContentLoaded', () => { initIcons(); loadBlockchainLogs(); });
})();
