// =============================================
// Upload JS — upload.html
// Drag & drop + file upload via API
// =============================================

(function () {
  'use strict';

  let selectedFile = null;

  function initIcons() {
    const set = (id, svg) => { const el = document.getElementById(id); if (el) el.innerHTML = svg; };
    set('ic-upload-title', ICONS.upload);
    set('upload-icon-cloud', ICONS.cloud);
    set('ic-upload-btn', ICONS.upload);
    set('ic-reset-btn', ICONS.refresh);
    set('ic-file-info', ICONS.file);
    set('ic-bolt-gen', ICONS.bolt);
  }

  function initUploadZone() {
    const zone = document.getElementById('upload-zone');
    const fileInput = document.getElementById('file-input');
    const uploadBtn = document.getElementById('upload-btn');

    if (!zone) return;
    zone.addEventListener('click', () => fileInput.click());
    zone.addEventListener('dragover', (e) => { e.preventDefault(); zone.classList.add('dragover'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));
    zone.addEventListener('drop', (e) => { e.preventDefault(); zone.classList.remove('dragover'); if (e.dataTransfer.files[0]) handleFileSelect(e.dataTransfer.files[0]); });
    fileInput.addEventListener('change', () => { if (fileInput.files[0]) handleFileSelect(fileInput.files[0]); });
    if (uploadBtn) uploadBtn.addEventListener('click', uploadFile);
  }

  function handleFileSelect(file) {
    if (!file.name.endsWith('.csv')) { Toast.error('Please select a valid CSV file.'); return; }
    selectedFile = file;
    const fileInfo = document.getElementById('file-info');
    const uploadBtn = document.getElementById('upload-btn');
    const zone = document.getElementById('upload-zone');

    if (fileInfo) {
      fileInfo.innerHTML = `
        <div style="display:flex;align-items:center;gap:12px;padding:14px;background:var(--accent-blue-light);border:1px solid rgba(37,99,235,.12);border-radius:var(--radius);margin-top:16px;">
          <div style="width:32px;height:32px;background:var(--accent-blue-light);border-radius:8px;display:flex;align-items:center;justify-content:center;color:var(--accent-blue)">${ICONS.file}</div>
          <div><div style="font-weight:600;font-size:13px;color:var(--text-primary)">${file.name}</div><div style="font-size:12px;color:var(--text-muted)">${(file.size / 1024).toFixed(1)} KB</div></div>
          <span style="margin-left:auto;color:var(--accent-green)">${ICONS.check}</span>
        </div>`;
    }
    if (uploadBtn) { uploadBtn.disabled = false; uploadBtn.style.opacity = '1'; }
    if (zone) { zone.style.borderColor = 'var(--accent-blue)'; zone.style.background = 'var(--accent-blue-light)'; }
  }

  async function uploadFile() {
    if (!selectedFile) { Toast.warning('Please select a file first.'); return; }
    const uploadBtn = document.getElementById('upload-btn');
    const progressEl = document.getElementById('upload-progress');
    const progressFill = document.getElementById('progress-fill');
    const progressPct = document.getElementById('progress-pct');

    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<div class="spinner"></div> Uploading...';
    if (progressEl) progressEl.style.display = 'block';

    let prog = 0;
    const interval = setInterval(() => { prog = Math.min(prog + 10, 80); if (progressFill) progressFill.style.width = prog + '%'; if (progressPct) progressPct.textContent = prog + '%'; }, 200);

    try {
      const result = await API.uploadLogs(selectedFile);
      clearInterval(interval);
      if (progressFill) progressFill.style.width = '100%';
      if (progressPct) progressPct.textContent = '100%';

      Toast.success(result.message || 'Logs uploaded successfully!');
      document.getElementById('upload-result').innerHTML = `
        <div style="margin-top:20px;padding:20px;background:var(--accent-green-light);border:1px solid rgba(34,197,94,.15);border-radius:var(--radius);">
          <h3 style="color:var(--accent-green);font-size:15px;margin-bottom:10px">Upload Successful</h3>
          <p style="font-size:13px;color:var(--text-secondary);margin-bottom:6px">Records imported: <strong>${result.count || 'N/A'}</strong></p>
          <p style="font-size:12px;color:var(--text-muted)">Run AI detection to analyze the logs.</p>
          <div style="display:flex;gap:10px;margin-top:14px">
            <button class="btn btn-primary" id="btn-post-detect">${ICONS.cpu} Run AI Detection</button>
            <a href="results.html" class="btn btn-secondary">${ICONS.table} View Results</a>
          </div>
        </div>`;
      const detectBtn = document.getElementById('btn-post-detect');
      if (detectBtn) detectBtn.addEventListener('click', runPostUploadDetection);
    } catch (err) {
      clearInterval(interval);
      Toast.error(err.message || 'Upload failed.');
      uploadBtn.innerHTML = ICONS.upload + ' Upload Logs'; uploadBtn.disabled = false;
      if (progressEl) progressEl.style.display = 'none';
    }
  }

  async function runPostUploadDetection() {
    const btn = document.getElementById('btn-post-detect');
    if (!btn) return;
    btn.disabled = true; btn.innerHTML = '<div class="spinner"></div> Analyzing...';
    try {
      const result = await API.runDetection();
      Toast.success('Detection complete! ' + (result.suspicious_count || 0) + ' suspicious found.');
      btn.innerHTML = ICONS.check + ' Detection Complete';
    } catch (err) {
      Toast.error(err.message || 'Detection failed.');
      btn.innerHTML = ICONS.cpu + ' Run AI Detection'; btn.disabled = false;
    }
  }

  window.addEventListener('DOMContentLoaded', () => { initIcons(); initUploadZone(); });
})();
