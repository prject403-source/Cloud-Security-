// =============================================
// Blockchain JS - blockchain.html
// Load hashes, verify, copy + pagination
// =============================================

(function () {
  'use strict';

  const PAGE_SIZE = 12;
  let allHashes = [];
  let currentPage = 1;

  function initIcons() {
    const set = (id, svg) => {
      const el = document.getElementById(id);
      if (el) el.innerHTML = svg;
    };
    set('si-bc-total', ICONS.chain);
    set('si-bc-contract', ICONS.file);
    set('si-bc-network', ICONS.globe);
    set('ic-chain-list', ICONS.chain);
    set('ic-search-verify', ICONS.search);
    set('ic-info', ICONS.shield);
    set('ic-refresh-bc', ICONS.refresh);
  }

  function copyHash(hash) {
    navigator.clipboard.writeText(hash).then(() => Toast.success('Hash copied to clipboard!')).catch(() => {
      const el = document.createElement('textarea');
      el.value = hash;
      document.body.appendChild(el);
      el.select();
      document.execCommand('copy');
      document.body.removeChild(el);
      Toast.success('Hash copied!');
    });
  }

  function updateBlockchainStats(data) {
    const hashes = data.hashes || [];
    const el = (id) => document.getElementById(id);
    if (el('bc-total')) el('bc-total').textContent = hashes.length;
    if (el('bc-contract')) el('bc-contract').textContent = data.contract_address || 'SIMULATED-CHAIN-NODE';
    if (el('bc-network')) el('bc-network').textContent = data.network || 'Simulated Blockchain';

    const statusEl = document.getElementById('bc-status');
    if (statusEl) {
      statusEl.innerHTML = '<span class="status-badge normal"><span class="status-dot-sm"></span>Connected (Simulated Blockchain)</span>';
    }
  }

  function renderHashPage() {
    const container = document.getElementById('blockchain-list');
    if (!container) return;

    const start = (currentPage - 1) * PAGE_SIZE;
    const pageItems = allHashes.slice(start, start + PAGE_SIZE);

    if (!pageItems.length) {
      container.innerHTML = `<div class="empty-state">${ICONS.chain}<h3>No blockchain records yet</h3><p style="margin-top:6px;font-size:13px">Run AI detection to generate and store hashes.</p></div>`;
      updatePagination();
      return;
    }

    container.innerHTML = pageItems.map((h, i) => `
      <div class="hash-item" data-hash="${h.hash}">
        <div class="hash-icon-wrap">${ICONS.chain}</div>
        <div style="flex:1;min-width:0">
          <div class="hash-value">${h.hash}</div>
          <div class="hash-meta">Block #${h.index !== undefined ? h.index : (start + i)} | Prev: ${h.previous_hash || '-'} | ${h.timestamp ? new Date(h.timestamp).toLocaleString() : 'N/A'} | Tx: ${h.transaction_id || '-'}</div>
        </div>
        <div style="text-align:right;flex-shrink:0">
          <span style="color:var(--accent-cyan);font-size:11px;font-weight:600">#${start + i + 1}</span>
          <div style="font-size:10px;color:var(--text-muted);margin-top:2px">Click to copy</div>
        </div>
      </div>`).join('');

    container.querySelectorAll('.hash-item').forEach(item => {
      item.addEventListener('click', () => copyHash(item.getAttribute('data-hash')));
    });

    updatePagination();
  }

  function updatePagination() {
    const wrapper = document.getElementById('bc-pagination');
    const textEl = document.getElementById('bc-pagination-text');
    const prevBtn = document.getElementById('bc-prev-btn');
    const nextBtn = document.getElementById('bc-next-btn');

    if (!wrapper || !textEl || !prevBtn || !nextBtn) return;

    const total = allHashes.length;
    const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    const start = total ? ((currentPage - 1) * PAGE_SIZE) + 1 : 0;
    const end = Math.min(currentPage * PAGE_SIZE, total);

    wrapper.style.display = total > 0 ? 'flex' : 'none';
    textEl.textContent = `Showing ${start}-${end} of ${total} hashes (Page ${currentPage}/${totalPages})`;

    prevBtn.disabled = currentPage <= 1;
    nextBtn.disabled = currentPage >= totalPages;
  }

  function bindPagination() {
    const prevBtn = document.getElementById('bc-prev-btn');
    const nextBtn = document.getElementById('bc-next-btn');

    if (prevBtn) {
      prevBtn.addEventListener('click', () => {
        if (currentPage <= 1) return;
        currentPage -= 1;
        renderHashPage();
      });
    }

    if (nextBtn) {
      nextBtn.addEventListener('click', () => {
        const totalPages = Math.max(1, Math.ceil(allHashes.length / PAGE_SIZE));
        if (currentPage >= totalPages) return;
        currentPage += 1;
        renderHashPage();
      });
    }
  }

  async function loadBlockchainLogs() {
    const loadingEl = document.getElementById('bc-loading');
    const container = document.getElementById('blockchain-list');
    if (loadingEl) loadingEl.style.display = 'flex';

    try {
      const data = await API.getBlockchainLogs();
      allHashes = data.hashes || [];
      currentPage = 1;

      const countEl = document.getElementById('bc-count');
      if (countEl) countEl.textContent = allHashes.length;

      updateBlockchainStats(data);
      renderHashPage();
    } catch (err) {
      Toast.error('Failed to load blockchain logs: ' + err.message);
      if (container) {
        container.innerHTML = `<div class="empty-state">${ICONS.alert}<h3>Connection Error</h3><p style="margin-top:6px;font-size:13px;color:var(--text-muted)">${err.message}</p></div>`;
      }
    } finally {
      if (loadingEl) loadingEl.style.display = 'none';
    }
  }

  async function verifyHash() {
    const input = document.getElementById('verify-input');
    const resultEl = document.getElementById('verify-result');
    if (!input || !input.value.trim()) {
      Toast.warning('Please enter a hash to verify.');
      return;
    }

    const hash = input.value.trim();
    if (resultEl) {
      resultEl.innerHTML = '<div style="color:var(--text-muted);font-size:13px;margin-top:12px"><div class="spinner" style="display:inline-block;margin-right:8px"></div>Verifying...</div>';
    }

    try {
      const data = await API.verifyBlockchainHash(hash);
      if (!resultEl) return;

      resultEl.innerHTML = data.exists
        ? `<div style="padding:14px;background:var(--accent-green-light);border:1px solid rgba(34,197,94,.15);border-radius:var(--radius);margin-top:12px"><h4 style="color:var(--accent-green);font-size:13px;font-weight:700;margin-bottom:4px">Hash Verified</h4><p style="font-size:12px;color:var(--text-secondary)">Block #${data.block_number} | Transaction ${data.transaction_id}</p></div>`
        : `<div style="padding:14px;background:var(--accent-red-light);border:1px solid rgba(239,68,68,.15);border-radius:var(--radius);margin-top:12px"><h4 style="color:var(--accent-red);font-size:13px;font-weight:700;margin-bottom:4px">Hash Not Found</h4><p style="font-size:12px;color:var(--text-secondary)">This hash does not exist in the blockchain audit trail.</p></div>`;
    } catch (err) {
      if (resultEl) resultEl.innerHTML = `<div style="color:var(--accent-red);font-size:13px;margin-top:12px">Error: ${err.message}</div>`;
    }
  }

  window.loadBlockchainLogs = loadBlockchainLogs;
  window.verifyHash = verifyHash;

  window.addEventListener('DOMContentLoaded', () => {
    initIcons();
    bindPagination();
    loadBlockchainLogs();
  });
})();
