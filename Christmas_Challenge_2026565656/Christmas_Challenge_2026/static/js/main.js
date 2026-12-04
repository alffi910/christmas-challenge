/* ==========================================================================
   Christmas Challenge 2026 — Core Interactive Effects, Snowfall, Music & UI
   ========================================================================== */
(function () {
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const csrfToken = document.body.dataset.csrf || '';

  // ------------------------------------------------------------------------
  // 1. CONTINUOUS SNOWFALL CANVAS (Optimized for Desktop & Mobile)
  // ------------------------------------------------------------------------
  const snowCanvas = document.getElementById('snow-canvas');
  if (snowCanvas && !prefersReducedMotion) {
    const ctx = snowCanvas.getContext('2d');
    let w = (snowCanvas.width = window.innerWidth);
    let h = (snowCanvas.height = window.innerHeight);
    const count = w < 640 ? 38 : 82;

    const flakes = Array.from({ length: count }, () => ({
      x: Math.random() * w,
      y: Math.random() * h,
      r: Math.random() * 2.6 + 1.1,
      vy: Math.random() * 1.15 + 0.45,
      vx: (Math.random() - 0.5) * 0.55,
      alpha: Math.random() * 0.55 + 0.35,
      sway: Math.random() * Math.PI * 2,
    }));

    window.addEventListener('resize', () => {
      w = snowCanvas.width = window.innerWidth;
      h = snowCanvas.height = window.innerHeight;
    });

    function tickSnow() {
      ctx.clearRect(0, 0, w, h);
      for (const f of flakes) {
        f.sway += 0.015;
        f.y += f.vy;
        f.x += f.vx + Math.sin(f.sway) * 0.35;
        if (f.y > h + 8) {
          f.y = -8;
          f.x = Math.random() * w;
        }
        if (f.x > w + 8) f.x = -8;
        if (f.x < -8) f.x = w + 8;

        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255, 253, 247, ${f.alpha})`;
        ctx.fill();
      }
      requestAnimationFrame(tickSnow);
    }
    requestAnimationFrame(tickSnow);
  }

  // ------------------------------------------------------------------------
  // 2. CONFETTI & FIRST-PLACE CELEBRATION ENGINE
  // ------------------------------------------------------------------------
  const confettiCanvas = document.getElementById('confetti-canvas');
  let particles = [];
  let confettiRunning = false;

  function renderConfetti() {
    if (!confettiCanvas) return;
    const ctx = confettiCanvas.getContext('2d');
    const w = (confettiCanvas.width = window.innerWidth);
    const h = (confettiCanvas.height = window.innerHeight);
    ctx.clearRect(0, 0, w, h);

    particles = particles.filter((p) => p.life > 0 && p.y < h + 40);
    for (const p of particles) {
      p.x += p.vx;
      p.y += p.vy;
      p.vy += 0.16;
      p.vx *= 0.99;
      p.rot += p.vRot;
      p.life -= 1;

      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rot);
      ctx.globalAlpha = Math.min(1, p.life / 35);
      ctx.fillStyle = p.color;
      ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.62);
      ctx.restore();
    }

    if (particles.length > 0) {
      requestAnimationFrame(renderConfetti);
    } else {
      confettiRunning = false;
      ctx.clearRect(0, 0, w, h);
    }
  }

  function launchConfetti(count = 110, originY = 0.35) {
    if (!confettiCanvas || prefersReducedMotion) return;
    const colors = ['#F5C451', '#C62836', '#FFFDF7', '#34D399', '#FFE49E'];
    const w = window.innerWidth;
    const h = window.innerHeight;
    for (let i = 0; i < count; i++) {
      const angle = Math.random() * Math.PI * 2;
      const speed = Math.random() * 8 + 3;
      particles.push({
        x: w * (0.2 + Math.random() * 0.6),
        y: h * originY,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed - 4.5,
        size: Math.random() * 8 + 5,
        color: colors[i % colors.length],
        rot: Math.random() * Math.PI,
        vRot: (Math.random() - 0.5) * 0.25,
        life: Math.floor(Math.random() * 80 + 75),
      });
    }
    if (!confettiRunning) {
      confettiRunning = true;
      requestAnimationFrame(renderConfetti);
    }
  }

  function launchFirstPlaceCelebration() {
    launchConfetti(140, 0.25);
    setTimeout(() => launchConfetti(100, 0.45), 450);
  }

  window.ChristmasFX = { launchConfetti, launchFirstPlaceCelebration };

  // Auto-trigger celebrations on Result, Leaderboard, and Dashboard
  const resultStage = document.querySelector('.result-stage');
  if (resultStage) {
    if (resultStage.dataset.firstPlace === '1') {
      setTimeout(launchFirstPlaceCelebration, 250);
    } else if (resultStage.dataset.celebrate === '1') {
      setTimeout(() => launchConfetti(110, 0.35), 220);
    }
  }
  const firstBannerHolder = document.querySelector('[data-first-place="1"]');
  if (firstBannerHolder && !resultStage) {
    setTimeout(() => launchConfetti(90, 0.25), 350);
  }

  // ------------------------------------------------------------------------
  // 3. INTERACTIVE GIFT-OPENING MODAL
  // ------------------------------------------------------------------------
  const giftModal = document.getElementById('gift-modal');
  const giftBoxStage = document.getElementById('gift-box-stage');
  const giftText = document.getElementById('gift-modal-text');

  document.querySelectorAll('[data-open-gift]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!giftModal) return;
      if (giftText) giftText.textContent = btn.getAttribute('data-open-gift') || '';
      giftModal.hidden = false;
      if (giftBoxStage) {
        giftBoxStage.classList.remove('open');
        setTimeout(() => {
          giftBoxStage.classList.add('open');
          launchConfetti(85, 0.45);
        }, 120);
      }
    });
  });

  document.querySelectorAll('[data-close-gift]').forEach((el) => {
    el.addEventListener('click', () => {
      if (giftModal) giftModal.hidden = true;
    });
  });

  // ------------------------------------------------------------------------
  // 4. COUNTDOWN TIMER
  // ------------------------------------------------------------------------
  const cdWrap = document.querySelector('[data-countdown-target]');
  if (cdWrap) {
    const targetMs = new Date(cdWrap.dataset.countdownTarget).getTime();
    const elD = document.getElementById('cd-days');
    const elH = document.getElementById('cd-hours');
    const elM = document.getElementById('cd-mins');
    const elS = document.getElementById('cd-secs');

    function updateCountdown() {
      const diff = Math.max(0, targetMs - Date.now());
      const days = Math.floor(diff / 86400000);
      const hours = Math.floor((diff % 86400000) / 3600000);
      const mins = Math.floor((diff % 3600000) / 60000);
      const secs = Math.floor((diff % 60000) / 1000);
      if (elD) elD.textContent = String(days).padStart(2, '0');
      if (elH) elH.textContent = String(hours).padStart(2, '0');
      if (elM) elM.textContent = String(mins).padStart(2, '0');
      if (elS) elS.textContent = String(secs).padStart(2, '0');
    }
    updateCountdown();
    setInterval(updateCountdown, 1000);
  }

  // ------------------------------------------------------------------------
  // 5. CHRISTMAS MUSIC BOX (Web Audio API — Respects Autoplay & Preferences)
  // ------------------------------------------------------------------------
  const musicBtn = document.getElementById('music-toggle');
  const PREF_KEY = 'xmas_music_enabled_2026';
  let audioCtx = null;
  let musicPlaying = false;
  let noteTimer = null;
  let stepIndex = 0;

  // Jingle Bells melody (freq Hz, beats)
  const melody = [
    [659.25, 1], [659.25, 1], [659.25, 2],
    [659.25, 1], [659.25, 1], [659.25, 2],
    [659.25, 1], [783.99, 1], [523.25, 1.5], [587.33, 0.5], [659.25, 4],
    [698.46, 1], [698.46, 1], [698.46, 1.5], [698.46, 0.5],
    [698.46, 1], [659.25, 1], [659.25, 1], [659.25, 0.5], [659.25, 0.5],
    [659.25, 1], [587.33, 1], [587.33, 1], [659.25, 1], [587.33, 2], [783.99, 2],
  ];

  function playMusicBoxNote(freq, durSec) {
    if (!audioCtx || audioCtx.state !== 'running') return;
    const now = audioCtx.currentTime;
    const osc = audioCtx.createOscillator();
    const sub = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = 'sine';
    sub.type = 'triangle';
    osc.frequency.setValueAtTime(freq, now);
    sub.frequency.setValueAtTime(freq * 0.5, now);

    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.exponentialRampToValueAtTime(0.055, now + 0.025);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + durSec * 0.95);

    osc.connect(gain);
    sub.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start(now);
    sub.start(now);
    osc.stop(now + durSec);
    sub.stop(now + durSec);
  }

  function scheduleNextNote() {
    if (!musicPlaying) return;
    const [freq, beats] = melody[stepIndex % melody.length];
    const dur = beats * 0.34;
    playMusicBoxNote(freq, dur);
    stepIndex += 1;
    noteTimer = setTimeout(scheduleNextNote, dur * 1000);
  }

  function updateMusicButtonUI(isOn) {
    if (!musicBtn) return;
    musicBtn.setAttribute('aria-pressed', isOn ? 'true' : 'false');
    const icon = musicBtn.querySelector('.music-icon');
    const label = musicBtn.querySelector('.music-label');
    if (icon) icon.textContent = isOn ? '🔊' : '🔇';
    if (label) label.textContent = isOn ? 'Playing' : 'Music';
  }

  function startMusic() {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return;
    if (!audioCtx) audioCtx = new AudioContextClass();
    audioCtx.resume().then(() => {
      musicPlaying = true;
      localStorage.setItem(PREF_KEY, '1');
      updateMusicButtonUI(true);
      clearTimeout(noteTimer);
      scheduleNextNote();
    }).catch(() => {});
  }

  function stopMusic() {
    musicPlaying = false;
    clearTimeout(noteTimer);
    localStorage.setItem(PREF_KEY, '0');
    updateMusicButtonUI(false);
  }

  if (musicBtn) {
    musicBtn.addEventListener('click', () => {
      if (musicPlaying) stopMusic();
      else startMusic();
    });

    // Respect autoplay: only resume on first user gesture if user previously opted in
    if (localStorage.getItem(PREF_KEY) === '1') {
      const resumeOnGesture = () => {
        if (!musicPlaying && localStorage.getItem(PREF_KEY) === '1') {
          startMusic();
        }
        window.removeEventListener('pointerdown', resumeOnGesture);
        window.removeEventListener('keydown', resumeOnGesture);
      };
      window.addEventListener('pointerdown', resumeOnGesture, { once: true });
      window.addEventListener('keydown', resumeOnGesture, { once: true });
    }
  }

  // ------------------------------------------------------------------------
  // 6. MOBILE NAVIGATION, FLASH TOASTS, FILTERS, PROGRESS & AVATAR SWITCHER
  // ------------------------------------------------------------------------
  const navToggle = document.getElementById('nav-toggle');
  const mainNav = document.getElementById('main-nav');
  if (navToggle && mainNav) {
    navToggle.addEventListener('click', () => {
      const open = mainNav.classList.toggle('open');
      navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  document.querySelectorAll('.flash-close').forEach((btn) => {
    btn.addEventListener('click', () => btn.closest('.flash-toast')?.remove());
  });

  // Challenge category filters
  const filterPills = document.querySelectorAll('.filter-pill');
  const gridCards = document.querySelectorAll('#filterable-grid .challenge-card');
  filterPills.forEach((pill) => {
    pill.addEventListener('click', () => {
      filterPills.forEach((p) => p.classList.remove('active'));
      pill.classList.add('active');
      const target = pill.dataset.filter;
      gridCards.forEach((card) => {
        card.style.display = target === 'all' || card.dataset.group === target ? 'flex' : 'none';
      });
    });
  });

  // Dashboard animated progress bar
  document.querySelectorAll('.xp-progress-fill[data-target-width]').forEach((bar) => {
    const pct = bar.dataset.targetWidth || '0';
    requestAnimationFrame(() => {
      setTimeout(() => {
        bar.style.width = `${pct}%`;
      }, 120);
    });
  });

  // Dashboard avatar switcher
  const avatarChoices = document.querySelectorAll('.avatar-choice');
  const dashAvatar = document.getElementById('dash-avatar');
  const avatarStatus = document.getElementById('avatar-save-status');
  avatarChoices.forEach((btn) => {
    btn.addEventListener('click', async () => {
      const avatarId = btn.dataset.avatarId;
      avatarChoices.forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (dashAvatar) {
        dashAvatar.textContent = btn.dataset.avatarBadge;
        dashAvatar.style.background = btn.dataset.avatarBg;
      }
      if (avatarStatus) avatarStatus.textContent = 'Saving...';
      try {
        const res = await fetch('/dashboard/avatar', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': csrfToken,
          },
          body: JSON.stringify({ avatar_id: avatarId }),
        });
        if (res.ok && avatarStatus) {
          avatarStatus.textContent = '✓ Saved!';
        }
      } catch (err) {
        if (avatarStatus) avatarStatus.textContent = 'Could not save';
      }
    });
  });

  // Arena elapsed timer & Quiz progress bar
  const arenaTimerEl = document.getElementById('arena-timer');
  const quizForm = document.getElementById('quiz-form');
  const quizDurationInput = document.getElementById('quiz-duration');
  const startTs = Date.now();

  if (arenaTimerEl) {
    setInterval(() => {
      const elapsed = Math.floor((Date.now() - startTs) / 1000);
      const mins = String(Math.floor(elapsed / 60)).padStart(2, '0');
      const secs = String(elapsed % 60).padStart(2, '0');
      arenaTimerEl.textContent = `${mins}:${secs}`;
      if (quizDurationInput) quizDurationInput.value = String(elapsed);
    }, 1000);
  }

  if (quizForm) {
    const fieldsets = quizForm.querySelectorAll('.quiz-card');
    const progressFill = document.getElementById('quiz-progress-fill');
    const updateQuizProgress = () => {
      let answered = 0;
      fieldsets.forEach((fs) => {
        if (fs.querySelector('input:checked')) answered += 1;
      });
      if (progressFill && fieldsets.length) {
        progressFill.style.width = `${Math.round((answered / fieldsets.length) * 100)}%`;
      }
    };
    quizForm.addEventListener('change', updateQuizProgress);
  }
})();
