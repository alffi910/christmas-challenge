/* ==========================================================================
   Christmas Challenge 2026 — Admin Analytics Canvas Charts & Countdown
   ========================================================================== */
(function () {
  // Sidebar mobile toggle & outside tap close
  const menuBtn = document.getElementById('adm-menu-toggle');
  const sidebar = document.getElementById('admin-sidebar');
  if (menuBtn && sidebar) {
    menuBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      sidebar.classList.toggle('open');
    });
    document.addEventListener('click', (e) => {
      if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && e.target !== menuBtn) {
        sidebar.classList.remove('open');
      }
    });
  }

  // Live Competition Countdown in Topbar & Overview
  const cdEl = document.getElementById('adm-live-countdown');
  const targetIso = document.body.dataset.closesAt;
  if (cdEl && targetIso) {
    const targetMs = new Date(targetIso).getTime();
    const tick = () => {
      const diff = Math.max(0, targetMs - Date.now());
      const d = Math.floor(diff / 86400000);
      const h = Math.floor((diff % 86400000) / 3600000);
      const m = Math.floor((diff % 3600000) / 60000);
      const s = Math.floor((diff % 60000) / 1000);
      cdEl.textContent = `${d}d ${String(h).padStart(2, '0')}h ${String(m).padStart(2, '0')}m ${String(s).padStart(2, '0')}s`;
      const bigCd = document.getElementById('overview-countdown');
      if (bigCd) bigCd.textContent = `${d}d ${String(h).padStart(2, '0')}h ${String(m).padStart(2, '0')}m`;
    };
    tick();
    setInterval(tick, 1000);
  }

  // Confirmation prompt for sensitive release actions (Publish / Release Now / Lock)
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-confirm]');
    if (!btn) return;
    const msg = btn.getAttribute('data-confirm');
    if (msg && !window.confirm(msg)) {
      e.preventDefault();
    }
  });

  // Analytics Charts
  const dataEl = document.getElementById('analytics-data');
  if (!dataEl) return;
  const payload = JSON.parse(dataEl.textContent || '{}');

  function setupCanvas(id) {
    const canvas = document.getElementById(id);
    if (!canvas) return null;
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const w = Math.max(300, Math.floor(rect.width));
    const h = Math.max(240, Math.floor(rect.height));
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    return { ctx, w, h };
  }

  function drawBarChart(canvasId, labels, values, barColor, suffix = '') {
    const box = setupCanvas(canvasId);
    if (!box) return;
    const { ctx, w, h } = box;
    ctx.clearRect(0, 0, w, h);

    const padL = 62, padR = 16, padT = 22, padB = 68;
    const cw = w - padL - padR;
    const ch = h - padT - padB;
    const rawMax = Math.max(1, ...values);
    const maxVal = Math.max(4, Math.ceil(rawMax / 4) * 4);

    // Grid lines
    ctx.strokeStyle = '#E2E8F0';
    ctx.fillStyle = '#64748B';
    ctx.font = '11px Plus Jakarta Sans, sans-serif';
    for (let i = 0; i <= 4; i++) {
      const y = padT + (ch / 4) * i;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(w - padR, y);
      ctx.stroke();
      const valLabel = Math.round(maxVal * (1 - i / 4));
      ctx.textAlign = 'right';
      ctx.fillText(String(valLabel) + suffix, padL - 6, y + 4);
    }

    const n = Math.max(1, labels.length);
    const slotW = cw / n;
    const barW = Math.min(36, slotW * 0.58);

    labels.forEach((lbl, idx) => {
      const val = values[idx] || 0;
      const barH = (val / maxVal) * ch;
      const x = padL + slotW * idx + (slotW - barW) / 2;
      const y = padT + ch - barH;

      ctx.fillStyle = typeof barColor === 'function' ? barColor(idx) : barColor;
      ctx.beginPath();
      ctx.roundRect(x, y, barW, barH, [6, 6, 0, 0]);
      ctx.fill();

      // Value above bar
      ctx.fillStyle = '#063B2D';
      ctx.font = 'bold 11px Plus Jakarta Sans, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(String(val) + suffix, x + barW / 2, Math.max(14, y - 5));

      // X label
      ctx.save();
      ctx.translate(x + barW / 2, padT + ch + 10);
      ctx.rotate(-0.35);
      ctx.fillStyle = '#334155';
      ctx.font = '10px Plus Jakarta Sans, sans-serif';
      ctx.textAlign = 'right';
      ctx.fillText(lbl, 0, 0);
      ctx.restore();
    });
  }

  function drawLineChart(canvasId, labels, values, lineColor) {
    const box = setupCanvas(canvasId);
    if (!box) return;
    const { ctx, w, h } = box;
    ctx.clearRect(0, 0, w, h);

    if (!labels.length) {
      ctx.fillStyle = '#64748B';
      ctx.font = '13px Plus Jakarta Sans, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('No activity recorded in this period yet.', w / 2, h / 2);
      return;
    }

    const padL = 44, padR = 20, padT = 22, padB = 42;
    const cw = w - padL - padR;
    const ch = h - padT - padB;
    const rawMax = Math.max(1, ...values);
    const maxVal = Math.max(4, Math.ceil(rawMax / 4) * 4);

    ctx.strokeStyle = '#E2E8F0';
    ctx.fillStyle = '#64748B';
    ctx.font = '11px Plus Jakarta Sans, sans-serif';
    for (let i = 0; i <= 4; i++) {
      const y = padT + (ch / 4) * i;
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(w - padR, y);
      ctx.stroke();
      ctx.textAlign = 'right';
      ctx.fillText(String(Math.round(maxVal * (1 - i / 4))), padL - 6, y + 4);
    }

    const pts = labels.map((_, idx) => {
      const x = labels.length === 1 ? padL + cw / 2 : padL + (cw / (labels.length - 1)) * idx;
      const y = padT + ch - ((values[idx] || 0) / maxVal) * ch;
      return { x, y, val: values[idx] || 0, lbl: labels[idx] };
    });

    ctx.strokeStyle = lineColor;
    ctx.lineWidth = 3;
    ctx.beginPath();
    pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
    ctx.stroke();

    pts.forEach((p) => {
      ctx.fillStyle = '#F5C451';
      ctx.strokeStyle = '#063B2D';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = '#334155';
      ctx.font = '10px Plus Jakarta Sans, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(p.lbl.slice(5), p.x, padT + ch + 18);
    });
  }

  function renderAllCharts() {
    drawBarChart('chart-players-game', payload.gameLabels || [], payload.playersPerGame || [], '#063B2D');
    drawBarChart('chart-attempts-game', payload.gameLabels || [], payload.attemptsPerGame || [], '#C62836');
    drawBarChart('chart-avg-game', payload.gameLabels || [], payload.avgScorePerGame || [], '#D99B26');
    drawBarChart('chart-completion-game', payload.gameLabels || [], payload.completionPctPerGame || [], '#0F766E', '%');
    drawLineChart('chart-daily-regs', payload.regDays || [], payload.regCounts || [], '#063B2D');
    drawLineChart('chart-daily-act', payload.actDays || [], payload.actCounts || [], '#C62836');
    drawBarChart('chart-score-dist', payload.distLabels || [], payload.distCounts || [], (i) => ['#94A3B8', '#0F766E', '#063B2D', '#C62836', '#D99B26'][i % 5]);
  }

  renderAllCharts();
  window.addEventListener('resize', renderAllCharts);
})();
