/* ==========================================================================
   Christmas Challenge 2026 — 3 Arcade Games & 4 Malayalam Cinema Games
   ========================================================================== */
(function () {
  const stage = document.getElementById('interactive-game-stage');
  if (!stage) return;

  const gameType = stage.dataset.gameType;
  const handledTypes = [
    'hill_rider',
    'santa_jump',
    'gift_breaker',
    'cinema_actor',
    'cinema_movie',
    'cinema_scene',
    'cinema_blur',
  ];
  if (!handledTypes.includes(gameType)) return;

  const maxPoints = parseInt(stage.dataset.maxPoints || '100', 10);
  const attemptToken = stage.dataset.attemptToken || '';
  const submitUrl = stage.dataset.submitUrl;
  const answerUrl = stage.dataset.answerUrl;
  const csrfToken = document.body.dataset.csrf || '';
  const gameConfig = JSON.parse(document.getElementById('game-config-data')?.textContent || '{}');
  const cinemaItems = JSON.parse(document.getElementById('cinema-questions-data')?.textContent || '[]');
  const startTime = Date.now();
  let submitted = false;

  function playSfx(freq, ms = 140, type = 'triangle') {
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!window.__gameAudioCtx) window.__gameAudioCtx = new Ctx();
      const ctx = window.__gameAudioCtx;
      if (ctx.state === 'suspended') ctx.resume();
      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, now);
      gain.gain.setValueAtTime(0.001, now);
      gain.gain.exponentialRampToValueAtTime(0.09, now + 0.015);
      gain.gain.exponentialRampToValueAtTime(0.001, now + ms / 1000);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + ms / 1000);
    } catch (e) {}
  }

  async function submitTelemetry(payload) {
    if (submitted) return;
    submitted = true;
    const durationSeconds = Math.max(1, Math.floor((Date.now() - startTime) / 1000));
    if (window.ChristmasFX) window.ChristmasFX.launchConfetti(110, 0.35);

    stage.innerHTML = `
      <div class="puzzle-box" style="padding:36px 12px;">
        <span class="eyebrow">VALIDATING RUN ON NORTH POLE SERVER</span>
        <h2 style="font-family:var(--font-display);margin:8px 0;">Saving Your Official Score...</h2>
        <p style="color:var(--snow-muted);">${payload.summary || 'Submitting telemetry...'}</p>
      </div>
    `;

    try {
      const res = await fetch(submitUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRF-Token': csrfToken,
        },
        body: JSON.stringify({
          ...payload,
          duration_seconds: durationSeconds,
          attempt_token: attemptToken,
        }),
      });
      const data = await res.json();
      if (data.ok && data.result_url) {
        setTimeout(() => {
          window.location.href = data.result_url;
        }, 650);
        return;
      }
    } catch (err) {
      console.error(err);
    }
    stage.innerHTML += `<p style="text-align:center;"><a class="btn btn-gold" href="/challenges">Return to Challenges</a></p>`;
  }

  // ========================================================================
  // ARCADE 1: CHRISTMAS HILL RIDER
  // ========================================================================
  function initHillRider() {
    const targetDist = parseInt(gameConfig.target_distance || 1200, 10);
    const fuelDrain = parseFloat(gameConfig.fuel_drain || 4.2);

    stage.innerHTML = `
      <div class="mini-game-topbar">
        <div><strong>Drive Santa's 4x4 Sleigh-Buggy to the 1,200m Finish Arch!</strong></div>
        <div class="mini-stat-row">
          <span class="mini-pill">Dist: <strong id="hr-dist">0</strong> / ${targetDist}m</span>
          <span class="mini-pill">Fuel: <strong id="hr-fuel">100%</strong></span>
          <span class="mini-pill">Gifts: <strong id="hr-gifts">0</strong></span>
          <span class="mini-pill">Coins: <strong id="hr-coins">0</strong></span>
        </div>
      </div>
      <div class="arcade-canvas-wrap">
        <canvas id="hr-canvas" width="760" height="390" class="arcade-canvas"></canvas>
      </div>
      <div class="arcade-controls-bar">
        <div class="touch-pad">
          <button type="button" class="btn btn-glass touch-btn" id="hr-brake">◀ Brake</button>
          <button type="button" class="btn btn-gold touch-btn" id="hr-jump">Jump ⤒</button>
          <button type="button" class="btn btn-glass touch-btn" id="hr-gas">Gas ▶</button>
        </div>
        <div class="arcade-util-btns">
          <button type="button" class="btn btn-outline-gold btn-sm" id="hr-pause">⏸ Pause</button>
          <button type="button" class="btn btn-glass btn-sm" id="hr-restart">↻ Restart</button>
          <button type="button" class="btn btn-gold btn-sm" id="hr-finish">Submit Run</button>
        </div>
      </div>
      <p class="arcade-tip">Keyboard: <strong>→ / D</strong> Gas • <strong>← / A</strong> Brake • <strong>Space / ↑</strong> Jump • Collect ⛽ Fuel, 🎁 Gifts &amp; 🪙 Coins!</p>
    `;

    const canvas = document.getElementById('hr-canvas');
    const ctx = canvas.getContext('2d');
    const distEl = document.getElementById('hr-dist');
    const fuelEl = document.getElementById('hr-fuel');
    const giftsEl = document.getElementById('hr-gifts');
    const coinsEl = document.getElementById('hr-coins');
    const pauseBtn = document.getElementById('hr-pause');

    const keys = { gas: false, brake: false, jump: false };
    let paused = false;
    let gameOver = false;
    let finishedCourse = false;
    let car, items, obstacles, animId, endTimer = null, coyote = 0;

    // Smooth deterministic snowy hill height function
    function terrainY(worldX) {
      if (worldX < 180) return 300;
      const x = worldX - 180;
      const h =
        295 -
        Math.sin(x * 0.0055) * 42 -
        Math.sin(x * 0.013) * 20 -
        Math.cos(x * 0.0028) * 24;
      return Math.max(155, Math.min(345, h));
    }

    function terrainSlope(worldX) {
      return Math.atan2(terrainY(worldX + 8) - terrainY(worldX - 8), 16);
    }

    function resetGame() {
      if (endTimer) {
        clearTimeout(endTimer);
        endTimer = null;
      }
      coyote = 0;
      car = { x: 80, y: 260, vx: 0, vy: 0, angle: 0, grounded: false, fuel: 100, gifts: 0, coins: 0, wheelRot: 0 };
      paused = false;
      gameOver = false;
      finishedCourse = false;
      pauseBtn.textContent = '⏸ Pause';

      items = [];
      obstacles = [];
      for (let m = 75; m < targetDist - 35; m += 48) {
        const wx = 80 + m * 6;
        const ty = terrainY(wx);
        if (m % 192 === 0 || m === 225) {
          items.push({ x: wx, y: ty - 28, type: 'fuel', taken: false });
        } else if (m % 96 === 0) {
          items.push({ x: wx, y: ty - 30, type: 'gift', taken: false });
        } else {
          items.push({ x: wx, y: ty - 26, type: 'coin', taken: false });
        }
        if (m > 120 && m % 170 === 0) {
          obstacles.push({ x: wx + 90, y: terrainY(wx + 90), hit: false });
        }
      }
    }
    resetGame();

    function bindHold(btnId, keyName) {
      const btn = document.getElementById(btnId);
      const on = (e) => { e.preventDefault(); keys[keyName] = true; };
      const off = () => { keys[keyName] = false; };
      btn.addEventListener('pointerdown', on);
      btn.addEventListener('pointerup', off);
      btn.addEventListener('pointerleave', off);
      btn.addEventListener('pointercancel', off);
    }
    bindHold('hr-gas', 'gas');
    bindHold('hr-brake', 'brake');
    bindHold('hr-jump', 'jump');

    const onKeyDown = (e) => {
      if (['ArrowRight', 'ArrowLeft', 'ArrowUp', 'Space', ' '].includes(e.key)) e.preventDefault();
      if (e.key === 'ArrowRight' || e.key === 'd' || e.key === 'D') keys.gas = true;
      if (e.key === 'ArrowLeft' || e.key === 'a' || e.key === 'A') keys.brake = true;
      if (e.key === ' ' || e.key === 'ArrowUp' || e.key === 'w' || e.key === 'W') keys.jump = true;
    };
    const onKeyUp = (e) => {
      if (e.key === 'ArrowRight' || e.key === 'd' || e.key === 'D') keys.gas = false;
      if (e.key === 'ArrowLeft' || e.key === 'a' || e.key === 'A') keys.brake = false;
      if (e.key === ' ' || e.key === 'ArrowUp' || e.key === 'w' || e.key === 'W') keys.jump = false;
    };
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);

    pauseBtn.addEventListener('click', () => {
      if (gameOver) return;
      paused = !paused;
      pauseBtn.textContent = paused ? '▶ Resume' : '⏸ Pause';
    });
    document.getElementById('hr-restart').addEventListener('click', resetGame);

    function finishRun() {
      const distM = Math.min(targetDist, Math.max(0, Math.round((car.x - 80) / 6)));
      cancelAnimationFrame(animId);
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      submitTelemetry({
        distance_m: distM,
        gifts_collected: car.gifts,
        coins_collected: car.coins,
        finished_course: finishedCourse,
        summary: `Hill Rider: ${distM}m travelled, ${car.gifts} gifts & ${car.coins} coins collected!`,
      });
    }
    document.getElementById('hr-finish').addEventListener('click', finishRun);

    let lastTs = 0;
    function loop(ts) {
      animId = requestAnimationFrame(loop);
      const dt = lastTs ? Math.min(0.035, (ts - lastTs) / 1000) : 0.016;
      lastTs = ts;

      if (!paused && !gameOver) {
        const step = dt * 60; // Normalized to 60fps baseline for 60Hz/120Hz/144Hz parity
        // Physics
        if (keys.gas && car.fuel > 0) {
          car.vx += 0.24 * step;
          car.fuel = Math.max(0, car.fuel - fuelDrain * dt);
        }
        if (keys.brake) {
          car.vx -= 0.20 * step;
        }
        if (keys.jump && (car.grounded || coyote > 0)) {
          car.vy = -8.6;
          car.grounded = false;
          coyote = 0;
          playSfx(440, 110);
        }

        car.vx *= Math.pow(0.985, step);
        car.vx = Math.max(-4.5, Math.min(9.5, car.vx));
        car.vy += 0.42 * step;
        car.x = Math.max(40, car.x + car.vx * step);
        car.y += car.vy * step;
        car.wheelRot += car.vx * 0.25 * step;

        const groundY = terrainY(car.x) - 18;
        const slope = terrainSlope(car.x);
        if (car.y >= groundY) {
          car.y = groundY;
          car.vy = 0;
          car.grounded = true;
          coyote = 6;
          car.angle += (slope - car.angle) * Math.min(1, 0.28 * step);
        } else {
          car.grounded = false;
          coyote = Math.max(0, coyote - step);
          if (keys.gas) car.angle -= 0.025 * step;
          if (keys.brake) car.angle += 0.025 * step;
        }

        // Gentle idle drain
        car.fuel = Math.max(0, car.fuel - 0.8 * dt);

        // Collectibles
        for (const it of items) {
          if (!it.taken && Math.hypot(it.x - car.x, it.y - car.y) < 34) {
            it.taken = true;
            if (it.type === 'fuel') {
              car.fuel = Math.min(100, car.fuel + 38);
              playSfx(587, 140);
            } else if (it.type === 'gift') {
              car.gifts += 1;
              playSfx(784, 140);
            } else {
              car.coins += 1;
              playSfx(880, 90);
            }
          }
        }

        // Obstacles
        for (const ob of obstacles) {
          if (!ob.hit && Math.hypot(ob.x - car.x, ob.y - 14 - car.y) < 30) {
            ob.hit = true;
            car.vx *= 0.35;
            car.vy = -4.2;
            car.fuel = Math.max(0, car.fuel - 8);
            playSfx(180, 180);
          }
        }

        const distM = Math.max(0, Math.round((car.x - 80) / 6));
        distEl.textContent = String(Math.min(targetDist, distM));
        fuelEl.textContent = `${Math.round(car.fuel)}%`;
        giftsEl.textContent = String(car.gifts);
        coinsEl.textContent = String(car.coins);

        if (distM >= targetDist) {
          finishedCourse = true;
          gameOver = true;
          playSfx(1046, 250);
          endTimer = setTimeout(finishRun, 900);
        } else if (car.fuel <= 0 && Math.abs(car.vx) < 0.25) {
          gameOver = true;
          endTimer = setTimeout(finishRun, 900);
        }
      }

      // Render Scene
      const camX = car.x - 180;
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Night sky & stars
      const sky = ctx.createLinearGradient(0, 0, 0, canvas.height);
      sky.addColorStop(0, '#021510');
      sky.addColorStop(1, '#084232');
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.fillStyle = 'rgba(255,253,247,0.75)';
      for (let i = 0; i < 24; i++) {
        const sx = ((i * 173 - camX * 0.15) % canvas.width + canvas.width) % canvas.width;
        const sy = 25 + (i * 37) % 140;
        ctx.fillRect(sx, sy, 2.5, 2.5);
      }

      // Snowy Hills Terrain
      ctx.beginPath();
      ctx.moveTo(0, canvas.height);
      for (let sx = 0; sx <= canvas.width; sx += 10) {
        ctx.lineTo(sx, terrainY(camX + sx));
      }
      ctx.lineTo(canvas.width, canvas.height);
      ctx.closePath();
      ctx.fillStyle = '#0D5C45';
      ctx.fill();

      ctx.beginPath();
      for (let sx = 0; sx <= canvas.width; sx += 10) {
        const py = terrainY(camX + sx);
        if (sx === 0) ctx.moveTo(sx, py);
        else ctx.lineTo(sx, py);
      }
      ctx.strokeStyle = '#FFFDF7';
      ctx.lineWidth = 5;
      ctx.stroke();

      // Finish Arch
      const finishScreenX = 80 + targetDist * 6 - camX;
      if (finishScreenX > -40 && finishScreenX < canvas.width + 60) {
        const fy = terrainY(80 + targetDist * 6);
        ctx.fillStyle = '#F5C451';
        ctx.fillRect(finishScreenX - 6, fy - 95, 12, 95);
        ctx.fillStyle = '#C62836';
        ctx.fillRect(finishScreenX - 40, fy - 102, 80, 26);
        ctx.fillStyle = '#FFFDF7';
        ctx.font = 'bold 12px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('FINISH 🏁', finishScreenX, fy - 85);
      }

      // Draw Items & Obstacles
      ctx.font = '22px sans-serif';
      ctx.textAlign = 'center';
      for (const it of items) {
        if (it.taken) continue;
        const sx = it.x - camX;
        if (sx < -30 || sx > canvas.width + 30) continue;
        ctx.fillText(it.type === 'fuel' ? '⛽' : it.type === 'gift' ? '🎁' : '🪙', sx, it.y);
      }
      for (const ob of obstacles) {
        const sx = ob.x - camX;
        if (sx < -30 || sx > canvas.width + 30) continue;
        ctx.fillText('⛄', sx, ob.y - 6);
      }

      // Draw Santa Sleigh-Buggy
      ctx.save();
      ctx.translate(car.x - camX, car.y);
      ctx.rotate(car.angle);
      // Chassis
      ctx.fillStyle = '#C62836';
      ctx.strokeStyle = '#F5C451';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.roundRect(-26, -18, 52, 20, 7);
      ctx.fill();
      ctx.stroke();
      // Santa silhouette
      ctx.font = '20px sans-serif';
      ctx.fillText('🎅', -4, -18);
      // Wheels
      [-17, 17].forEach((wx) => {
        ctx.save();
        ctx.translate(wx, 6);
        ctx.rotate(car.wheelRot);
        ctx.fillStyle = '#1E293B';
        ctx.beginPath();
        ctx.arc(0, 0, 10, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = '#F5C451';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(-6, 0);
        ctx.lineTo(6, 0);
        ctx.stroke();
        ctx.restore();
      });
      ctx.restore();

      // Fuel gauge overlay
      ctx.fillStyle = 'rgba(4,31,25,0.75)';
      ctx.fillRect(14, 14, 146, 16);
      ctx.fillStyle = car.fuel > 30 ? '#34D399' : '#EF4444';
      ctx.fillRect(16, 16, 1.42 * car.fuel, 12);

      if (paused || gameOver) {
        ctx.fillStyle = 'rgba(2,14,11,0.68)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = '#F5C451';
        ctx.font = 'bold 28px Cinzel, serif';
        ctx.textAlign = 'center';
        ctx.fillText(
          finishedCourse ? '🏁 FINISH LINE REACHED!' : gameOver ? '⛽ OUT OF FUEL — SAVING RUN!' : 'PAUSED',
          canvas.width / 2,
          canvas.height / 2
        );
      }
    }
    animId = requestAnimationFrame(loop);
  }

  // ========================================================================
  // ARCADE 2: SANTA JUMP
  // ========================================================================
  function initSantaJump() {
    const targetDist = parseInt(gameConfig.target_distance || 900, 10);
    const baseSpeed = parseFloat(gameConfig.base_speed || 5.2);
    const hsKey = 'xmas_santa_jump_hs_2026';
    let highScore = parseInt(localStorage.getItem(hsKey) || '0', 10);

    stage.innerHTML = `
      <div class="mini-game-topbar">
        <div><strong>Santa runs automatically — Jump &amp; Double-Jump over obstacles!</strong></div>
        <div class="mini-stat-row">
          <span class="mini-pill">Dist: <strong id="sj-dist">0</strong>m</span>
          <span class="mini-pill">Gifts: <strong id="sj-gifts">0</strong></span>
          <span class="mini-pill">Stars: <strong id="sj-stars">0</strong></span>
          <span class="mini-pill">Best: <strong id="sj-hs">${highScore}</strong>m</span>
        </div>
      </div>
      <div class="arcade-canvas-wrap">
        <canvas id="sj-canvas" width="760" height="360" class="arcade-canvas"></canvas>
      </div>
      <div class="arcade-controls-bar">
        <button type="button" class="btn btn-gold btn-xl touch-btn" id="sj-jump-btn">⤒ JUMP (Space / Tap)</button>
        <div class="arcade-util-btns">
          <button type="button" class="btn btn-outline-gold btn-sm" id="sj-pause">⏸ Pause</button>
          <button type="button" class="btn btn-glass btn-sm" id="sj-restart">↻ Restart</button>
          <button type="button" class="btn btn-gold btn-sm" id="sj-submit">Save Score</button>
        </div>
      </div>
    `;

    const canvas = document.getElementById('sj-canvas');
    const ctx = canvas.getContext('2d');
    const distEl = document.getElementById('sj-dist');
    const giftsEl = document.getElementById('sj-gifts');
    const starsEl = document.getElementById('sj-stars');
    const hsEl = document.getElementById('sj-hs');
    const pauseBtn = document.getElementById('sj-pause');

    const groundY = 295;
    let santa, obstacles, pickups, speed, distance, gifts, stars, paused, crashed, animId, spawnTimer, endTimer = null, lastTs = 0;

    function resetRun() {
      if (endTimer) {
        clearTimeout(endTimer);
        endTimer = null;
      }
      lastTs = 0;
      santa = { x: 110, y: groundY - 40, vy: 0, jumpsLeft: 2 };
      obstacles = [];
      pickups = [];
      speed = baseSpeed;
      distance = 0;
      gifts = 0;
      stars = 0;
      spawnTimer = 0;
      paused = false;
      crashed = false;
      pauseBtn.textContent = '⏸ Pause';
    }
    resetRun();

    function doJump() {
      if (paused || crashed) return;
      if (santa.jumpsLeft > 0) {
        santa.vy = santa.jumpsLeft === 2 ? -11.5 : -10.2;
        santa.jumpsLeft -= 1;
        playSfx(santa.jumpsLeft === 1 ? 520 : 680, 110);
      }
    }

    document.getElementById('sj-jump-btn').addEventListener('pointerdown', (e) => {
      e.preventDefault();
      doJump();
    });
    canvas.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      doJump();
    });
    const onKey = (e) => {
      if (e.key === ' ' || e.key === 'ArrowUp' || e.key === 'w' || e.key === 'W') {
        e.preventDefault();
        doJump();
      }
    };
    window.addEventListener('keydown', onKey);

    pauseBtn.addEventListener('click', () => {
      if (crashed) return;
      paused = !paused;
      pauseBtn.textContent = paused ? '▶ Resume' : '⏸ Pause';
    });
    document.getElementById('sj-restart').addEventListener('click', resetRun);

    function finishRun() {
      cancelAnimationFrame(animId);
      window.removeEventListener('keydown', onKey);
      const d = Math.round(distance);
      if (d > highScore) {
        highScore = d;
        localStorage.setItem(hsKey, String(highScore));
        hsEl.textContent = String(highScore);
      }
      submitTelemetry({
        distance_m: d,
        gifts_collected: gifts,
        coins_collected: stars,
        summary: `Santa Jump: ${d}m dashed, ${gifts} gifts & ${stars} stars collected!`,
      });
    }
    document.getElementById('sj-submit').addEventListener('click', finishRun);

    function frame(ts) {
      animId = requestAnimationFrame(frame);
      const step = lastTs ? Math.min(2.2, (ts - lastTs) / 16.67) : 1;
      lastTs = ts;
      if (!paused && !crashed) {
        distance += speed * 0.25 * step;
        speed = Math.min(10.5, baseSpeed + distance * 0.0045);

        santa.vy += 0.56 * step;
        santa.y += santa.vy * step;
        if (santa.y >= groundY - 40) {
          santa.y = groundY - 40;
          santa.vy = 0;
          santa.jumpsLeft = 2;
        }

        spawnTimer += step;
        if (spawnTimer > Math.max(46, 92 - speed * 4)) {
          spawnTimer = 0;
          const kind = Math.random() < 0.5 ? 'chimney' : 'icicle';
          obstacles.push({ x: canvas.width + 30, w: 28, h: kind === 'chimney' ? 38 : 30, kind });
          if (Math.random() < 0.75) {
            pickups.push({
              x: canvas.width + 40 + Math.random() * 80,
              y: groundY - 95 - Math.random() * 60,
              type: Math.random() < 0.5 ? 'gift' : 'star',
              taken: false,
            });
          }
        }

        obstacles.forEach((o) => (o.x -= speed * step));
        obstacles = obstacles.filter((o) => o.x > -60);
        pickups.forEach((p) => (p.x -= speed * step));
        pickups = pickups.filter((p) => !p.taken && p.x > -40);

        // Collisions (forgiving hitbox matching Santa sprite)
        for (const o of obstacles) {
          if (
            santa.x + 24 > o.x + 4 &&
            santa.x + 8 < o.x + o.w - 4 &&
            santa.y + 36 > groundY - o.h + 4
          ) {
            crashed = true;
            playSfx(180, 220);
            endTimer = setTimeout(finishRun, 850);
          }
        }
        for (const p of pickups) {
          if (Math.hypot(santa.x + 16 - p.x, santa.y + 20 - p.y) < 30) {
            p.taken = true;
            if (p.type === 'gift') gifts += 1;
            else stars += 1;
            playSfx(784, 100);
          }
        }

        const d = Math.round(distance);
        distEl.textContent = String(d);
        giftsEl.textContent = String(gifts);
        starsEl.textContent = String(stars);
        if (d > highScore) {
          highScore = d;
          localStorage.setItem(hsKey, String(highScore));
          hsEl.textContent = String(highScore);
        }
        if (d >= targetDist) {
          crashed = true;
          playSfx(1046, 250);
          endTimer = setTimeout(finishRun, 850);
        }
      }

      // Draw
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const grad = ctx.createLinearGradient(0, 0, 0, canvas.height);
      grad.addColorStop(0, '#041F19');
      grad.addColorStop(1, '#094D38');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      // Rooftop snow ground
      ctx.fillStyle = '#1E293B';
      ctx.fillRect(0, groundY, canvas.width, canvas.height - groundY);
      ctx.fillStyle = '#FFFDF7';
      ctx.fillRect(0, groundY - 6, canvas.width, 10);

      // Obstacles & pickups
      ctx.textAlign = 'center';
      ctx.font = '32px sans-serif';
      obstacles.forEach((o) => {
        ctx.fillText(o.kind === 'chimney' ? '🧱' : '🧊', o.x + o.w / 2, groundY - 4);
      });
      ctx.font = '26px sans-serif';
      pickups.forEach((p) => {
        ctx.fillText(p.type === 'gift' ? '🎁' : '⭐', p.x, p.y);
      });

      // Santa
      ctx.font = '38px sans-serif';
      ctx.fillText('🎅', santa.x + 16, santa.y + 34);

      if (paused || crashed) {
        ctx.fillStyle = 'rgba(2,14,11,0.68)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = '#F5C451';
        ctx.font = 'bold 26px Cinzel, serif';
        ctx.fillText(
          paused ? 'PAUSED' : distance >= targetDist ? '🎉 ROOFTOP GOAL CLEARED!' : '🎄 RUN ENDED — SAVING SCORE!',
          canvas.width / 2,
          canvas.height / 2
        );
      }
    }
    animId = requestAnimationFrame(frame);
  }

  // ========================================================================
  // ARCADE 3: CHRISTMAS GIFT BREAKER
  // ========================================================================
  function initGiftBreaker() {
    const startLives = parseInt(gameConfig.lives || 3, 10);
    const baseSpeed = parseFloat(gameConfig.ball_speed || 4.6);

    stage.innerHTML = `
      <div class="mini-game-topbar">
        <div><strong>Unwrap all Christmas Gift Bricks across 3 Festive Levels!</strong></div>
        <div class="mini-stat-row">
          <span class="mini-pill">Level: <strong id="gb-lvl">1</strong> / 3</span>
          <span class="mini-pill">Broken: <strong id="gb-bricks">0</strong></span>
          <span class="mini-pill">Lives: <strong id="gb-lives">${startLives}</strong></span>
        </div>
      </div>
      <div class="arcade-canvas-wrap">
        <canvas id="gb-canvas" width="720" height="400" class="arcade-canvas"></canvas>
      </div>
      <div class="arcade-controls-bar">
        <div class="touch-pad">
          <button type="button" class="btn btn-glass touch-btn" id="gb-left">◀ Left</button>
          <button type="button" class="btn btn-glass touch-btn" id="gb-right">Right ▶</button>
        </div>
        <div class="arcade-util-btns">
          <button type="button" class="btn btn-outline-gold btn-sm" id="gb-pause">⏸ Pause</button>
          <button type="button" class="btn btn-glass btn-sm" id="gb-restart">↻ Restart</button>
          <button type="button" class="btn btn-gold btn-sm" id="gb-finish">Save Score</button>
        </div>
      </div>
    `;

    const canvas = document.getElementById('gb-canvas');
    const ctx = canvas.getContext('2d');
    const lvlEl = document.getElementById('gb-lvl');
    const bricksEl = document.getElementById('gb-bricks');
    const livesEl = document.getElementById('gb-lives');
    const pauseBtn = document.getElementById('gb-pause');

    let level = 1;
    let levelsCleared = 0;
    let bricksBroken = 0;
    let lives = startLives;
    let paused = false;
    let ended = false;
    let moveDir = 0;
    let paddle = { x: canvas.width / 2 - 58, w: 116, h: 16 };
    let ball = { x: canvas.width / 2, y: canvas.height - 60, vx: baseSpeed * 0.72, vy: -baseSpeed, r: 9 };
    let bricks = [];
    let animId, endTimer = null, lastTs = 0;

    function buildLevel(lv) {
      bricks = [];
      const rows = 2 + lv;
      const cols = 8;
      const bw = 74;
      const bh = 26;
      const gap = 10;
      const startX = (canvas.width - (cols * bw + (cols - 1) * gap)) / 2;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const hp = lv >= 2 && r === 0 ? 2 : 1;
          bricks.push({
            x: startX + c * (bw + gap),
            y: 44 + r * (bh + gap),
            w: bw,
            h: bh,
            hp,
            color: hp === 2 ? '#F5C451' : (r + c) % 2 === 0 ? '#C62836' : '#0E745B',
          });
        }
      }
      ball.x = canvas.width / 2;
      ball.y = canvas.height - 62;
      const spd = baseSpeed + (lv - 1) * 0.55;
      ball.vx = spd * 0.72 * (Math.random() < 0.5 ? 1 : -1);
      ball.vy = -spd;
    }

    function resetAll() {
      if (endTimer) {
        clearTimeout(endTimer);
        endTimer = null;
      }
      lastTs = 0;
      level = 1;
      levelsCleared = 0;
      bricksBroken = 0;
      lives = startLives;
      paused = false;
      ended = false;
      pauseBtn.textContent = '⏸ Pause';
      lvlEl.textContent = '1';
      bricksEl.textContent = '0';
      livesEl.textContent = String(lives);
      buildLevel(1);
    }
    resetAll();

    const setPaddleClientX = (clientX) => {
      const rect = canvas.getBoundingClientRect();
      const rx = ((clientX - rect.left) / rect.width) * canvas.width;
      paddle.x = Math.max(8, Math.min(canvas.width - paddle.w - 8, rx - paddle.w / 2));
    };
    canvas.addEventListener('pointermove', (e) => { if (!paused && !ended) setPaddleClientX(e.clientX); });
    canvas.addEventListener('pointerdown', (e) => { if (!paused && !ended) setPaddleClientX(e.clientX); });

    const leftBtn = document.getElementById('gb-left');
    const rightBtn = document.getElementById('gb-right');
    const releaseGb = () => { moveDir = 0; };
    leftBtn.addEventListener('pointerdown', (e) => { e.preventDefault(); moveDir = -1; });
    leftBtn.addEventListener('pointerup', releaseGb);
    leftBtn.addEventListener('pointerleave', releaseGb);
    leftBtn.addEventListener('pointercancel', releaseGb);
    rightBtn.addEventListener('pointerdown', (e) => { e.preventDefault(); moveDir = 1; });
    rightBtn.addEventListener('pointerup', releaseGb);
    rightBtn.addEventListener('pointerleave', releaseGb);
    rightBtn.addEventListener('pointercancel', releaseGb);

    const onKeyDown = (e) => {
      if (e.key === 'ArrowLeft' || e.key === 'a') moveDir = -1;
      if (e.key === 'ArrowRight' || e.key === 'd') moveDir = 1;
    };
    const onKeyUp = (e) => {
      if (['ArrowLeft', 'ArrowRight', 'a', 'd'].includes(e.key)) moveDir = 0;
    };
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);

    pauseBtn.addEventListener('click', () => {
      if (ended) return;
      paused = !paused;
      pauseBtn.textContent = paused ? '▶ Resume' : '⏸ Pause';
    });
    document.getElementById('gb-restart').addEventListener('click', resetAll);

    function finishRun() {
      cancelAnimationFrame(animId);
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      submitTelemetry({
        bricks_broken: bricksBroken,
        levels_cleared: levelsCleared,
        lives_left: lives,
        gifts_collected: bricksBroken,
        summary: `Gift Breaker: Unwrapped ${bricksBroken} gifts across ${levelsCleared} cleared level(s)!`,
      });
    }
    document.getElementById('gb-finish').addEventListener('click', finishRun);

    function frame(ts) {
      animId = requestAnimationFrame(frame);
      const step = lastTs ? Math.min(2.2, (ts - lastTs) / 16.67) : 1;
      lastTs = ts;
      if (!paused && !ended) {
        paddle.x = Math.max(8, Math.min(canvas.width - paddle.w - 8, paddle.x + moveDir * 8.5 * step));
        ball.x += ball.vx * step;
        ball.y += ball.vy * step;

        if (ball.x - ball.r < 0 || ball.x + ball.r > canvas.width) {
          ball.vx *= -1;
          ball.x = Math.max(ball.r, Math.min(canvas.width - ball.r, ball.x));
        }
        if (ball.y - ball.r < 0) {
          ball.vy = Math.abs(ball.vy);
          ball.y = ball.r;
        }

        // Paddle collision (prevent flat horizontal lock)
        const py = canvas.height - 32;
        if (
          ball.vy > 0 &&
          ball.y + ball.r >= py &&
          ball.y - ball.r <= py + paddle.h &&
          ball.x >= paddle.x - 4 &&
          ball.x <= paddle.x + paddle.w + 4
        ) {
          const hitNorm = Math.max(-0.92, Math.min(0.92, (ball.x - (paddle.x + paddle.w / 2)) / (paddle.w / 2)));
          const speed = Math.hypot(ball.vx, ball.vy);
          ball.vx = hitNorm * speed * 0.85;
          ball.vy = -Math.max(speed * 0.4, Math.sqrt(Math.max(4, speed * speed - ball.vx * ball.vx)));
          ball.y = py - ball.r - 1;
          playSfx(520, 80);
        }

        // Brick collisions with side vs vertical bounce
        for (const b of bricks) {
          if (b.hp <= 0) continue;
          if (
            ball.x + ball.r > b.x &&
            ball.x - ball.r < b.x + b.w &&
            ball.y + ball.r > b.y &&
            ball.y - ball.r < b.y + b.h
          ) {
            b.hp -= 1;
            const overlapLeft = ball.x + ball.r - b.x;
            const overlapRight = b.x + b.w - (ball.x - ball.r);
            const overlapTop = ball.y + ball.r - b.y;
            const overlapBottom = b.y + b.h - (ball.y - ball.r);
            const minX = Math.min(overlapLeft, overlapRight);
            const minY = Math.min(overlapTop, overlapBottom);
            if (minX < minY) {
              ball.vx *= -1;
            } else {
              ball.vy *= -1;
            }
            if (b.hp <= 0) {
              bricksBroken += 1;
              bricksEl.textContent = String(bricksBroken);
              playSfx(784, 90);
            } else {
              b.color = '#E5E7EB';
              playSfx(620, 70);
            }
            break;
          }
        }

        if (bricks.every((b) => b.hp <= 0)) {
          levelsCleared += 1;
          if (level >= 3) {
            ended = true;
            playSfx(1046, 250);
            endTimer = setTimeout(finishRun, 900);
          } else {
            level += 1;
            lvlEl.textContent = String(level);
            buildLevel(level);
          }
        }

        if (ball.y - ball.r > canvas.height) {
          lives -= 1;
          livesEl.textContent = String(Math.max(0, lives));
          playSfx(200, 180);
          if (lives <= 0) {
            ended = true;
            endTimer = setTimeout(finishRun, 850);
          } else {
            ball.x = canvas.width / 2;
            ball.y = canvas.height - 62;
            ball.vy = -Math.abs(ball.vy);
          }
        }
      }

      // Render
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const bg = ctx.createLinearGradient(0, 0, 0, canvas.height);
      bg.addColorStop(0, '#031712');
      bg.addColorStop(1, '#083A2C');
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      for (const b of bricks) {
        if (b.hp <= 0) continue;
        ctx.fillStyle = b.color;
        ctx.strokeStyle = '#F5C451';
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.roundRect(b.x, b.y, b.w, b.h, 6);
        ctx.fill();
        ctx.stroke();
        // Ribbon cross
        ctx.fillStyle = 'rgba(255,253,247,0.45)';
        ctx.fillRect(b.x + b.w / 2 - 2.5, b.y, 5, b.h);
      }

      // Paddle
      ctx.fillStyle = '#C62836';
      ctx.strokeStyle = '#F5C451';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.roundRect(paddle.x, canvas.height - 32, paddle.w, paddle.h, 8);
      ctx.fill();
      ctx.stroke();

      // Golden Snowball
      ctx.fillStyle = '#FFFDF7';
      ctx.beginPath();
      ctx.arc(ball.x, ball.y, ball.r, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#F5C451';
      ctx.lineWidth = 2;
      ctx.stroke();

      if (paused || ended) {
        ctx.fillStyle = 'rgba(2,14,11,0.68)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = '#F5C451';
        ctx.font = 'bold 26px Cinzel, serif';
        ctx.textAlign = 'center';
        ctx.fillText(
          paused ? 'PAUSED' : levelsCleared >= 3 ? '🎁 ALL 3 LEVELS UNWRAPPED!' : 'GAME OVER — SAVING SCORE!',
          canvas.width / 2,
          canvas.height / 2
        );
      }
    }
    animId = requestAnimationFrame(frame);
  }

  // ========================================================================
  // MALAYALAM CINEMA GAMES (Actor, Movie, Scene, Blur Poster)
  // ========================================================================
  function initCinemaGame() {
    if (!cinemaItems.length) {
      stage.innerHTML = `<div class="puzzle-box"><p>No Malayalam Cinema questions configured yet.</p></div>`;
      return;
    }

    const secLimit = parseInt(gameConfig.seconds_per_q || (gameType === 'cinema_scene' ? 25 : 20), 10);
    const maxReplays = parseInt(gameConfig.max_replays || 2, 10);
    let qIdx = 0;
    let correctCount = 0;
    let totalEarned = 0;
    let qStartMs = Date.now();
    let timerId = null;
    let answered = false;

    function buildMediaBlock(item) {
      if (gameType === 'cinema_scene') {
        if (item.media_url && item.media_url.includes('youtube.com/embed')) {
          return `
            <div class="scene-player-box">
              <div class="scene-video-frame">
                <iframe id="scene-iframe" src="${item.media_url}" title="Malayalam Movie Scene" allow="autoplay; encrypted-media" allowfullscreen></iframe>
              </div>
              <div class="scene-controls">
                <button type="button" class="btn btn-outline-gold btn-sm" id="scene-replay-btn">↻ Replay Clip (<span id="replays-left">${maxReplays}</span> left)</button>
              </div>
            </div>
          `;
        }
        return `
          <div class="scene-player-box">
            <div class="scene-storyboard" id="scene-storyboard">
              <div class="reel-badge">🎞️ MOLLYWOOD SCENE REEL</div>
              <div class="scene-emoji">${item.fallback_badge || '🎬'}</div>
              <p class="scene-caption">${item.fallback_tagline || item.title_hint}</p>
              <div class="scene-bar"><div class="scene-bar-fill" id="scene-bar-fill"></div></div>
            </div>
            <div class="scene-controls">
              <button type="button" class="btn btn-outline-gold btn-sm" id="scene-replay-btn">▶ Replay Scene (<span id="replays-left">${maxReplays}</span> left)</button>
            </div>
          </div>
        `;
      }

      const isBlur = gameType === 'cinema_blur';
      return `
        <div class="cinema-media-frame ${isBlur ? 'blur-mode' : ''}">
          <img src="${item.media_url}" alt="Malayalam Cinema Visual" id="cinema-poster-img"
               class="cinema-img"
               style="${isBlur ? 'filter: blur(22px);' : ''}"
               onerror="this.style.display='none';document.getElementById('cinema-fallback').style.display='flex';">
          <div id="cinema-fallback" class="cinema-fallback-card" style="display:none;">
            <span>${item.fallback_badge || '🎬'}</span>
            <strong>${item.fallback_tagline || item.title_hint}</strong>
          </div>
          ${isBlur ? '<div class="blur-meter" id="blur-bonus-pill">Early Reveal Bonus: +20 pts</div>' : ''}
        </div>
      `;
    }

    function renderQuestion() {
      clearInterval(timerId);
      answered = false;
      qStartMs = Date.now();
      const item = cinemaItems[qIdx];
      let timeLeft = secLimit;
      let replaysLeft = maxReplays;

      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div><strong>🎬 Malayalam Cinema Only • ${item.title_hint || 'Mollywood Challenge'}</strong></div>
          <div class="mini-stat-row">
            <span class="mini-pill">Q: <strong>${qIdx + 1} / ${cinemaItems.length}</strong></span>
            <span class="mini-pill">Score: <strong id="cin-pts">${totalEarned}</strong></span>
            <span class="mini-pill">Timer: <strong id="cin-timer">${timeLeft}s</strong></span>
          </div>
        </div>
        <div class="cinema-arena">
          ${buildMediaBlock(item)}
          <h3 class="cinema-prompt">${item.prompt}</h3>
          <div class="options-grid cinema-options">
            ${Object.entries(item.options).map(([k, txt]) => `
              <button type="button" class="option-tile cinema-opt-btn" data-choice="${k}">
                <span class="opt-key">${k}</span>
                <span class="opt-text">${txt}</span>
              </button>
            `).join('')}
          </div>
          <div id="cinema-feedback-box" class="cinema-feedback" hidden></div>
        </div>
      `;

      // Scene replay logic
      const replayBtn = document.getElementById('scene-replay-btn');
      const barFill = document.getElementById('scene-bar-fill');
      const runReelAnim = () => {
        if (!barFill) return;
        barFill.style.transition = 'none';
        barFill.style.width = '0%';
        void barFill.offsetWidth;
        requestAnimationFrame(() => {
          barFill.style.transition = 'width 4s linear';
          barFill.style.width = '100%';
        });
      };
      if (barFill) runReelAnim();
      if (replayBtn) {
        replayBtn.addEventListener('click', () => {
          if (replaysLeft <= 0 || answered) return;
          replaysLeft -= 1;
          document.getElementById('replays-left').textContent = String(replaysLeft);
          if (replaysLeft <= 0) replayBtn.disabled = true;
          const iframe = document.getElementById('scene-iframe');
          if (iframe) iframe.src = iframe.src;
          runReelAnim();
        });
      }

      const timerEl = document.getElementById('cin-timer');
      const posterImg = document.getElementById('cinema-poster-img');
      const bonusPill = document.getElementById('blur-bonus-pill');

      timerId = setInterval(() => {
        if (answered) return;
        const elapsedMs = Date.now() - qStartMs;
        const elapsedSec = elapsedMs / 1000;
        timeLeft = Math.max(0, Math.ceil(secLimit - elapsedSec));
        timerEl.textContent = `${timeLeft}s`;

        if (gameType === 'cinema_blur' && posterImg) {
          const blurPx = Math.max(0, 22 * (1 - elapsedSec / secLimit));
          posterImg.style.filter = `blur(${blurPx.toFixed(1)}px)`;
          if (bonusPill) {
            const est = elapsedMs <= 5000 ? 20 : elapsedMs <= 10000 ? 16 : elapsedMs <= 15000 ? 13 : 10;
            bonusPill.textContent = `Current Guess Reward: +${est} pts`;
          }
        }

        if (timeLeft <= 0) {
          handleAnswer('');
        }
      }, 200);

      async function handleAnswer(choice) {
        if (answered) return;
        answered = true;
        clearInterval(timerId);
        const elapsedMs = Date.now() - qStartMs;
        if (posterImg) posterImg.style.filter = 'blur(0px)';

        stage.querySelectorAll('.cinema-opt-btn').forEach((b) => (b.disabled = true));

        let resData = { is_right: false, correct_option: '?', correct_text: 'Unavailable', explanation: '', points_awarded: 0, error: '' };
        try {
          const res = await fetch(answerUrl, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'X-CSRF-Token': csrfToken,
            },
            body: JSON.stringify({
              question_id: item.id,
              choice,
              elapsed_ms: elapsedMs,
              attempt_token: attemptToken,
            }),
          });
          const parsed = await res.json();
          if (!res.ok || parsed.error) {
            resData.error = parsed.error || 'Session expired. Please reload the page.';
          } else {
            resData = parsed;
          }
        } catch (err) {
          resData.error = 'Network error verifying answer. Please check your connection.';
        }

        if (resData.error) {
          const fbErr = document.getElementById('cinema-feedback-box');
          fbErr.hidden = false;
          fbErr.innerHTML = `
            <div class="fb-banner wrong">
              <strong>⚠ ${resData.error}</strong>
              <p><a href="${window.location.href}" class="btn btn-outline-gold btn-sm">Reload Challenge ↻</a></p>
            </div>
          `;
          return;
        }

        if (resData.is_right) {
          correctCount += 1;
          totalEarned += resData.points_awarded || 10;
          playSfx(784, 150);
        } else {
          playSfx(220, 160);
        }
        document.getElementById('cin-pts').textContent = String(totalEarned);

        stage.querySelectorAll('.cinema-opt-btn').forEach((btn) => {
          if (btn.dataset.choice === resData.correct_option) btn.classList.add('opt-correct');
          else if (btn.dataset.choice === choice && !resData.is_right) btn.classList.add('opt-wrong');
        });

        const fb = document.getElementById('cinema-feedback-box');
        fb.hidden = false;
        fb.innerHTML = `
          <div class="fb-banner ${resData.is_right ? 'right' : 'wrong'}">
            <strong>${resData.is_right ? `✓ Correct! +${resData.points_awarded} pts` : choice ? `✕ Wrong! Correct Answer: ${resData.correct_text}` : `⏱ Time's up! Answer: ${resData.correct_text}`}</strong>
            <p>${resData.explanation || ''}</p>
            <button type="button" class="btn btn-gold btn-sm" id="cinema-next-btn">
              ${qIdx + 1 >= cinemaItems.length ? 'Finish &amp; Claim Official Score →' : 'Next Question →'}
            </button>
          </div>
        `;
        const nextBtn = document.getElementById('cinema-next-btn');
        nextBtn.addEventListener('click', () => {
          if (nextBtn.disabled) return;
          nextBtn.disabled = true;
          qIdx += 1;
          if (qIdx >= cinemaItems.length) {
            submitTelemetry({
              correct_count: correctCount,
              total_count: cinemaItems.length,
              summary: `Malayalam Cinema: ${correctCount}/${cinemaItems.length} correct answers!`,
            });
          } else {
            renderQuestion();
          }
        });
      }

      stage.querySelectorAll('.cinema-opt-btn').forEach((btn) => {
        btn.addEventListener('click', () => handleAnswer(btn.dataset.choice));
      });
    }

    renderQuestion();
  }

  if (gameType === 'hill_rider') initHillRider();
  else if (gameType === 'santa_jump') initSantaJump();
  else if (gameType === 'gift_breaker') initGiftBreaker();
  else if (gameType.startsWith('cinema_')) initCinemaGame();
})();
