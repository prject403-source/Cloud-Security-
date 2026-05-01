// =============================================
// Charts JS — Dashboard Pie & Line Charts
// Fetches data from /api/results/ and renders
// using Chart.js with light-theme styling
// =============================================

(function () {
  'use strict';

  // ── Color palette (matches light theme) ──
  const COLORS = {
    normal:       '#22c55e',
    normalLight:  'rgba(34, 197, 94, 0.12)',
    suspicious:   '#ef4444',
    suspiciousLight: 'rgba(239, 68, 68, 0.12)',
    blue:         '#2563eb',
    blueLight:    'rgba(37, 99, 235, 0.10)',
    purple:       '#7c3aed',
    purpleLight:  'rgba(124, 58, 237, 0.10)',
    gridLine:     'rgba(148, 163, 184, 0.12)',
    textMuted:    '#94a3b8',
    textPrimary:  '#0f172a',
    white:        '#ffffff',
    border:       '#e2e8f0',
  };

  // ── Chart.js global defaults for light theme ──
  Chart.defaults.font.family = "'Inter', system-ui, -apple-system, sans-serif";
  Chart.defaults.font.size = 12;
  Chart.defaults.color = COLORS.textMuted;
  Chart.defaults.plugins.tooltip.backgroundColor = COLORS.textPrimary;
  Chart.defaults.plugins.tooltip.titleFont = { weight: '600', size: 13 };
  Chart.defaults.plugins.tooltip.bodyFont = { size: 12 };
  Chart.defaults.plugins.tooltip.padding = 12;
  Chart.defaults.plugins.tooltip.cornerRadius = 10;
  Chart.defaults.plugins.tooltip.displayColors = true;
  Chart.defaults.plugins.tooltip.boxPadding = 4;

  // ── Chart instances ──
  let pieChart = null;
  let lineChart = null;

  // ── Inject chart icons ──
  function initChartIcons() {
    const set = (id, svg) => { const el = document.getElementById(id); if (el) el.innerHTML = svg; };
    if (typeof ICONS !== 'undefined') {
      set('ic-pie', ICONS.chart || ICONS.folder || '');
      set('ic-line', ICONS.clock || '');
    }
  }

  // =============================================
  // PIE CHART — Normal vs Suspicious
  // =============================================

  function buildPieChart(normalCount, suspiciousCount) {
    const ctx = document.getElementById('pieChart');
    if (!ctx) return;

    const total = normalCount + suspiciousCount;
    const normalPct = total > 0 ? ((normalCount / total) * 100).toFixed(1) : 0;
    const suspPct = total > 0 ? ((suspiciousCount / total) * 100).toFixed(1) : 0;

    // Update badge
    const badge = document.getElementById('chart-pie-total');
    if (badge) badge.textContent = `${total} total`;

    // Destroy previous instance
    if (pieChart) { pieChart.destroy(); pieChart = null; }

    // Custom center text plugin
    const centerTextPlugin = {
      id: 'centerText',
      afterDraw(chart) {
        const { width, height, ctx: context } = chart;
        context.save();
        const fontSize = Math.min(width, height) / 7;
        context.font = `800 ${fontSize}px Inter, system-ui, sans-serif`;
        context.fillStyle = COLORS.textPrimary;
        context.textAlign = 'center';
        context.textBaseline = 'middle';
        context.fillText(total.toString(), width / 2, height / 2 - fontSize * 0.35);
        context.font = `500 ${fontSize * 0.45}px Inter, system-ui, sans-serif`;
        context.fillStyle = COLORS.textMuted;
        context.fillText('TOTAL LOGS', width / 2, height / 2 + fontSize * 0.55);
        context.restore();
      }
    };

    pieChart = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Normal', 'Suspicious'],
        datasets: [{
          data: [normalCount, suspiciousCount],
          backgroundColor: [COLORS.normal, COLORS.suspicious],
          borderColor: [COLORS.white, COLORS.white],
          borderWidth: 3,
          hoverBorderColor: [COLORS.white, COLORS.white],
          hoverBorderWidth: 4,
          hoverOffset: 8,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '68%',
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label(context) {
                const pct = total > 0
                  ? ((context.parsed / total) * 100).toFixed(1)
                  : 0;
                return ` ${context.label}: ${context.parsed} (${pct}%)`;
              }
            }
          }
        },
        animation: {
          animateRotate: true,
          duration: 900,
          easing: 'easeOutQuart',
        },
      },
      plugins: [centerTextPlugin],
    });

    // Build custom legend
    const legendEl = document.getElementById('pie-legend');
    if (legendEl) {
      legendEl.innerHTML = `
        <div class="legend-item">
          <span class="legend-dot" style="background:${COLORS.normal}"></span>
          <span class="legend-label">Normal</span>
          <span class="legend-value">${normalCount}</span>
          <span class="legend-pct">${normalPct}%</span>
        </div>
        <div class="legend-item">
          <span class="legend-dot" style="background:${COLORS.suspicious}"></span>
          <span class="legend-label">Suspicious</span>
          <span class="legend-value">${suspiciousCount}</span>
          <span class="legend-pct">${suspPct}%</span>
        </div>
      `;
    }
  }

  // =============================================
  // LINE CHART — Logs Over Time
  // =============================================

  function buildLineChart(logs) {
    const ctx = document.getElementById('lineChart');
    if (!ctx) return;

    // Group logs by date
    const dateMap = {};         // date -> { total, suspicious }
    logs.forEach(log => {
      const d = new Date(log.timestamp);
      const key = d.toISOString().slice(0, 10);  // YYYY-MM-DD
      if (!dateMap[key]) dateMap[key] = { total: 0, suspicious: 0 };
      dateMap[key].total++;
      if (log.anomaly) dateMap[key].suspicious++;
    });

    // Sort dates
    const sortedDates = Object.keys(dateMap).sort();
    const totalData = sortedDates.map(d => dateMap[d].total);
    const suspData = sortedDates.map(d => dateMap[d].suspicious);

    // Readable labels (e.g. "Jun 15")
    const labels = sortedDates.map(d => {
      const dt = new Date(d + 'T00:00:00');
      return dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    });

    // Update badge with date range
    const rangeBadge = document.getElementById('chart-line-range');
    if (rangeBadge && labels.length > 0) {
      rangeBadge.textContent = labels.length > 1
        ? `${labels[0]} – ${labels[labels.length - 1]}`
        : labels[0];
    }

    // Destroy previous
    if (lineChart) { lineChart.destroy(); lineChart = null; }

    lineChart = new Chart(ctx, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [
          {
            label: 'Total Logs',
            data: totalData,
            borderColor: COLORS.blue,
            backgroundColor: createGradient(ctx, COLORS.blue, 0.15),
            borderWidth: 2.5,
            fill: true,
            tension: 0.4,
            pointRadius: 4,
            pointHoverRadius: 7,
            pointBackgroundColor: COLORS.white,
            pointBorderColor: COLORS.blue,
            pointBorderWidth: 2,
            pointHoverBackgroundColor: COLORS.blue,
            pointHoverBorderColor: COLORS.white,
            pointHoverBorderWidth: 3,
          },
          {
            label: 'Suspicious',
            data: suspData,
            borderColor: COLORS.suspicious,
            backgroundColor: createGradient(ctx, COLORS.suspicious, 0.10),
            borderWidth: 2.5,
            fill: true,
            tension: 0.4,
            pointRadius: 4,
            pointHoverRadius: 7,
            pointBackgroundColor: COLORS.white,
            pointBorderColor: COLORS.suspicious,
            pointBorderWidth: 2,
            pointHoverBackgroundColor: COLORS.suspicious,
            pointHoverBorderColor: COLORS.white,
            pointHoverBorderWidth: 3,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: 'index',
          intersect: false,
        },
        plugins: {
          legend: {
            display: true,
            position: 'top',
            align: 'end',
            labels: {
              usePointStyle: true,
              pointStyle: 'circle',
              padding: 16,
              font: { size: 12, weight: '600' },
              color: COLORS.textMuted,
            },
          },
          tooltip: {
            callbacks: {
              title(items) {
                return items[0]?.label || '';
              },
            },
          },
        },
        scales: {
          x: {
            grid: {
              display: false,
            },
            ticks: {
              font: { size: 11, weight: '500' },
              color: COLORS.textMuted,
              maxRotation: 0,
            },
            border: {
              display: false,
            },
          },
          y: {
            beginAtZero: true,
            grid: {
              color: COLORS.gridLine,
              drawBorder: false,
            },
            ticks: {
              font: { size: 11, weight: '500' },
              color: COLORS.textMuted,
              stepSize: 1,
              padding: 8,
            },
            border: {
              display: false,
            },
          },
        },
        animation: {
          duration: 1000,
          easing: 'easeOutQuart',
        },
      },
    });
  }

  // ── Gradient helper ──
  function hexToRgba(hex, opacity) {
    if (!hex.startsWith('#')) return hex;
    const r = parseInt(hex.slice(1, 3), 16) || 0;
    const g = parseInt(hex.slice(3, 5), 16) || 0;
    const b = parseInt(hex.slice(5, 7), 16) || 0;
    return `rgba(${r}, ${g}, ${b}, ${opacity})`;
  }

  function createGradient(canvas, color, opacity) {
    if (!canvas) return color;
    try {
      const context = canvas.getContext ? canvas.getContext('2d') : null;
      if (!context) return color;
      const gradient = context.createLinearGradient(0, 0, 0, 280);
      gradient.addColorStop(0, hexToRgba(color, opacity));
      gradient.addColorStop(1, hexToRgba(color, 0));
      return gradient;
    } catch (e) {
      return color;
    }
  }

  // =============================================
  // DATA FETCHING
  // =============================================

  async function loadCharts() {
    if (typeof Chart === 'undefined') {
      console.warn("Chart.js is not loaded. Cannot render charts.");
      return;
    }
    
    // Add loading class if defined in CSS
    const pieWrap = document.querySelector('.pie-chart-wrap');
    const lineWrap = document.querySelector('.line-chart-wrap');
    if (pieWrap) pieWrap.classList.add('loading');
    if (lineWrap) lineWrap.classList.add('loading');

    try {
      const data = await API.getResults({});
      const logs = data.logs || [];

      let normalCount = 0;
      let suspiciousCount = 0;
      logs.forEach(log => {
        if (log.anomaly) suspiciousCount++;
        else normalCount++;
      });

      buildPieChart(normalCount, suspiciousCount);
      buildLineChart(logs);
    } catch (err) {
      console.error('Chart load error:', err);
      try {
        const stats = await API.getStats();
        buildPieChart(stats.normal || 0, stats.suspicious || 0);
      } catch (e2) {
        console.error('Stats fallback failed:', e2);
      }
    } finally {
      if (pieWrap) pieWrap.classList.remove('loading');
      if (lineWrap) lineWrap.classList.remove('loading');
    }
  }

  // =============================================
  // INIT
  // =============================================

  window.addEventListener('DOMContentLoaded', () => {
    initChartIcons();
    // Small delay so main dashboard loads first
    setTimeout(loadCharts, 200);
  });

  // Expose for refresh from dashboard.js
  window.refreshCharts = loadCharts;
})();
