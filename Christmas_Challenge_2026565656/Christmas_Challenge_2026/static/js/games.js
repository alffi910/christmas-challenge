/* ==========================================================================
   Christmas Challenge 2026 — 6 Interactive Mini-Game Engines
   ========================================================================== */
(function () {
  const stage = document.getElementById('interactive-game-stage');
  if (!stage) return;

  const gameType = stage.dataset.gameType;
  const maxPoints = parseInt(stage.dataset.maxPoints || '100', 10);
  const attemptToken = stage.dataset.attemptToken || '';
  const submitUrl = stage.dataset.submitUrl;
  const csrfToken = document.body.dataset.csrf || '';
  const startTime = Date.now();
  let submitted = false;

  async function submitGameScore(score, correctCount, totalCount, summary) {
    if (submitted) return;
    submitted = true;
    const durationSeconds = Math.max(1, Math.floor((Date.now() - startTime) / 1000));
    const clampedScore = Math.max(0, Math.min(maxPoints, Math.round(score)));

    if (window.ChristmasFX) window.ChristmasFX.launchConfetti(110, 0.35);

    stage.innerHTML = `
      <div class="puzzle-box" style="padding: 36px 12px;">
        <span class="eyebrow">TRANSMITTING SCORE TO NORTH POLE</span>
        <h2 style="font-family:var(--font-display);margin:8px 0;">+${clampedScore} XP Earned!</h2>
        <p style="color:var(--snow-muted);">${summary}</p>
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
          score: clampedScore,
          correct_count: correctCount,
          total_count: totalCount,
          duration_seconds: durationSeconds,
          attempt_token: attemptToken,
          summary,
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

  function shuffle(arr) {
    const copy = [...arr];
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  function playTone(freq, ms = 220) {
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!window.__gameAudioCtx) window.__gameAudioCtx = new Ctx();
      const ctx = window.__gameAudioCtx;
      if (ctx.state === 'suspended') ctx.resume();
      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(freq, now);
      gain.gain.setValueAtTime(0.001, now);
      gain.gain.exponentialRampToValueAtTime(0.11, now + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, now + ms / 1000);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + ms / 1000);
    } catch (e) {}
  }

  // ------------------------------------------------------------------------
  // 1. FROSTBITE MEMORY MATCH
  // ------------------------------------------------------------------------
  function initMemoryGame() {
    const icons = ['🎄', '🎁', '⛄', '🔔', '⭐', '🦌', '🍪', '🕯️'];
    const deck = shuffle([...icons, ...icons]);
    let flipped = [];
    let matchedCount = 0;
    let moves = 0;
    let locked = false;

    stage.innerHTML = `
      <div class="mini-game-topbar">
        <div><strong>Match all 8 pairs of Christmas charms!</strong></div>
        <div class="mini-stat-row">
          <span class="mini-pill">Moves: <strong id="mem-moves">0</strong></span>
          <span class="mini-pill">Pairs: <strong id="mem-pairs">0 / 8</strong></span>
        </div>
      </div>
      <div class="memory-board" id="mem-board"></div>
    `;

    const board = document.getElementById('mem-board');
    const movesEl = document.getElementById('mem-moves');
    const pairsEl = document.getElementById('mem-pairs');

    deck.forEach((symbol, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'mem-card';
      btn.dataset.symbol = symbol;
      btn.dataset.idx = String(idx);
      btn.setAttribute('aria-label', 'Hidden snow card');
      btn.textContent = '❄️';

      btn.addEventListener('click', () => {
        if (locked || btn.classList.contains('flipped') || btn.classList.contains('matched')) return;
        btn.classList.add('flipped');
        btn.textContent = symbol;
        playTone(523, 120);
        flipped.push(btn);

        if (flipped.length === 2) {
          moves += 1;
          movesEl.textContent = String(moves);
          const [a, b] = flipped;
          if (a.dataset.symbol === b.dataset.symbol) {
            a.classList.add('matched');
            b.classList.add('matched');
            matchedCount += 1;
            pairsEl.textContent = `${matchedCount} / 8`;
            flipped = [];
            playTone(784, 180);

            if (matchedCount === 8) {
              const score = Math.max(60, maxPoints - Math.max(0, moves - 12) * 5);
              submitGameScore(score, 8, 8, `Matched all 8 festive pairs in ${moves} moves!`);
            }
          } else {
            locked = true;
            setTimeout(() => {
              a.classList.remove('flipped');
              b.classList.remove('flipped');
              a.textContent = '❄️';
              b.textContent = '❄️';
              flipped = [];
              locked = false;
            }, 680);
          }
        }
      });

      board.appendChild(btn);
    });
  }

  // ------------------------------------------------------------------------
  // 2. REINDEER NUMBER CIPHER (4 Stages)
  // ------------------------------------------------------------------------
  function initCipherGame() {
    const stages = [
      { seq: ['2', '4', '8', '16', '?'], answer: '32', hint: 'Each sleigh step doubles the previous number.' },
      { seq: ['3', '7', '13', '21', '?'], answer: '31', hint: 'Add +4, +6, +8, then +10!' },
      { seq: ['1', '1', '2', '3', '5', '8', '?'], answer: '13', hint: 'Classic Fibonacci: add the two previous numbers.' },
      { seq: ['100', '81', '64', '49', '?'], answer: '36', hint: 'Descending perfect squares: 10², 9², 8², 7², ...' },
    ];
    let idx = 0;
    let solved = 0;

    function renderStage() {
      const cur = stages[idx];
      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div><strong>Crack Santa's 4-stage Sleigh Vault</strong></div>
          <div class="mini-stat-row">
            <span class="mini-pill">Lock: <strong>${idx + 1} / ${stages.length}</strong></span>
            <span class="mini-pill">Cracked: <strong>${solved}</strong></span>
          </div>
        </div>
        <div class="puzzle-box">
          <p style="color:var(--snow-muted);">Deduce the missing number in the sequence:</p>
          <div class="cipher-seq">
            ${cur.seq.map((n) => `<div class="seq-node ${n === '?' ? 'mystery' : ''}">${n}</div>`).join('')}
          </div>
          <p id="cipher-feedback" style="min-height:24px;color:var(--gold-soft);margin:8px 0;"></p>
          <div class="puzzle-input-row">
            <input type="number" id="cipher-input" class="puzzle-input" placeholder="Enter number" inputmode="numeric">
            <button type="button" id="cipher-submit" class="btn btn-gold">Unlock →</button>
            <button type="button" id="cipher-hint" class="btn btn-glass">💡 Hint</button>
          </div>
        </div>
      `;

      const input = document.getElementById('cipher-input');
      const feedback = document.getElementById('cipher-feedback');
      let stageLocked = false;
      input.focus();

      document.getElementById('cipher-hint').addEventListener('click', () => {
        feedback.textContent = `Hint: ${cur.hint}`;
      });

      const handleCheck = () => {
        if (stageLocked) return;
        const val = (input.value || '').trim();
        if (!val) return;
        stageLocked = true;
        if (val === cur.answer) {
          solved += 1;
          playTone(784, 180);
        } else {
          playTone(220, 180);
          feedback.textContent = `Close! The vault code was ${cur.answer}. Moving to next lock...`;
        }
        idx += 1;
        if (idx >= stages.length) {
          const pts = Math.round((solved / stages.length) * maxPoints);
          submitGameScore(pts, solved, stages.length, `Unlocked ${solved} of ${stages.length} Reindeer Number Ciphers!`);
        } else {
          setTimeout(renderStage, val === cur.answer ? 200 : 1100);
        }
      };

      document.getElementById('cipher-submit').addEventListener('click', handleCheck);
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') handleCheck();
      });
    }

    renderStage();
  }

  // ------------------------------------------------------------------------
  // 3. ELF WORKSHOP WORD SCRAMBLE
  // ------------------------------------------------------------------------
  function initScrambleGame() {
    const words = [
      { word: 'SNOWFLAKE', hint: 'Unique six-sided ice crystal falling from winter clouds.' },
      { word: 'REINDEER', hint: 'Antlered flyer pulling Santa’s sleigh.' },
      { word: 'MISTLETOE', hint: 'Festive green sprig hung above holiday doorways.' },
      { word: 'GINGERBREAD', hint: 'Spiced cookie used to build edible holiday houses.' },
      { word: 'CANDLELIGHT', hint: 'Warm flickering glow during Christmas Eve.' },
    ];
    let idx = 0;
    let solved = 0;

    function scrambleWord(w) {
      let chars = w.split('');
      let attempt = w;
      for (let t = 0; t < 10 && attempt === w; t++) {
        chars = shuffle(chars);
        attempt = chars.join('');
      }
      return attempt;
    }

    function renderWord() {
      const item = words[idx];
      let scrambled = scrambleWord(item.word);
      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div><strong>Unscramble all 5 Festive Words!</strong></div>
          <div class="mini-stat-row">
            <span class="mini-pill">Word: <strong>${idx + 1} / ${words.length}</strong></span>
            <span class="mini-pill">Solved: <strong>${solved}</strong></span>
          </div>
        </div>
        <div class="puzzle-box">
          <div class="scramble-word" id="scr-display">${scrambled}</div>
          <p id="scr-feedback" style="min-height:24px;color:var(--gold-soft);"></p>
          <div class="puzzle-input-row">
            <input type="text" id="scr-input" class="puzzle-input" placeholder="Type unscrambled word" autocomplete="off" autocapitalize="characters">
            <button type="button" id="scr-submit" class="btn btn-gold">Check →</button>
          </div>
          <div class="puzzle-input-row" style="margin-top:12px;">
            <button type="button" id="scr-reshuffle" class="btn btn-glass btn-sm">🔀 Reshuffle</button>
            <button type="button" id="scr-hint" class="btn btn-glass btn-sm">💡 Clue</button>
            <button type="button" id="scr-skip" class="btn btn-glass btn-sm">Skip →</button>
          </div>
        </div>
      `;

      const input = document.getElementById('scr-input');
      const feedback = document.getElementById('scr-feedback');
      const display = document.getElementById('scr-display');
      let wordLocked = false;
      input.focus();

      document.getElementById('scr-reshuffle').addEventListener('click', () => {
        if (!wordLocked) display.textContent = scrambleWord(item.word);
      });
      document.getElementById('scr-hint').addEventListener('click', () => {
        feedback.textContent = `Clue: ${item.hint}`;
      });

      const advance = () => {
        idx += 1;
        if (idx >= words.length) {
          const pts = Math.round((solved / words.length) * maxPoints);
          submitGameScore(pts, solved, words.length, `Unscrambled ${solved} of ${words.length} Elf Workshop words!`);
        } else {
          renderWord();
        }
      };

      document.getElementById('scr-skip').addEventListener('click', () => {
        if (wordLocked) return;
        wordLocked = true;
        feedback.textContent = `The word was ${item.word}.`;
        setTimeout(advance, 850);
      });

      const checkWord = () => {
        if (wordLocked) return;
        const guess = (input.value || '').trim().toUpperCase();
        if (!guess) return;
        if (guess === item.word) {
          wordLocked = true;
          solved += 1;
          playTone(784, 180);
          feedback.textContent = `✓ Correct! ${item.word}!`;
          setTimeout(advance, 450);
        } else {
          playTone(230, 140);
          feedback.textContent = 'Not quite — try again or use a clue!';
        }
      };

      document.getElementById('scr-submit').addEventListener('click', checkWord);
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') checkWord();
      });
    }

    renderWord();
  }

  // ------------------------------------------------------------------------
  // 4. SNOWFLAKE CATCHER BLITZ (25s Arcade Canvas)
  // ------------------------------------------------------------------------
  function initCatcherGame() {
    stage.innerHTML = `
      <div class="mini-game-topbar">
        <div><strong>Catch Stars (+20), Gifts (+15) &amp; Snowflakes (+10) — Dodge Coal (-15)!</strong></div>
        <div class="mini-stat-row">
          <span class="mini-pill">Score: <strong id="cat-score">0</strong></span>
          <span class="mini-pill">Time: <strong id="cat-time">25s</strong></span>
        </div>
      </div>
      <div class="catcher-wrap">
        <canvas id="catcher-canvas" width="660" height="380"></canvas>
        <div class="catcher-touch-controls">
          <button type="button" class="btn btn-glass" id="cat-left">◀ Move Left</button>
          <button type="button" class="btn btn-gold" id="cat-start">Start 25s Blitz</button>
          <button type="button" class="btn btn-glass" id="cat-right">Move Right ▶</button>
        </div>
      </div>
    `;

    const canvas = document.getElementById('catcher-canvas');
    const ctx = canvas.getContext('2d');
    const scoreEl = document.getElementById('cat-score');
    const timeEl = document.getElementById('cat-time');
    const startBtn = document.getElementById('cat-start');

    let running = false;
    let score = 0;
    let catches = 0;
    let timeLeft = 25;
    let sleighX = canvas.width / 2 - 46;
    const sleighW = 92;
    const sleighH = 22;
    let moveDir = 0;
    let drops = [];
    let spawnAcc = 0;

    function drawIdle() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#F5C451';
      ctx.font = 'bold 22px Cinzel, serif';
      ctx.textAlign = 'center';
      ctx.fillText('Press "Start 25s Blitz" to Launch Sleigh!', canvas.width / 2, canvas.height / 2);
    }
    drawIdle();

    function spawnDrop() {
      const roll = Math.random();
      let type = 'flake';
      if (roll < 0.22) type = 'coal';
      else if (roll < 0.48) type = 'star';
      else if (roll < 0.74) type = 'gift';
      drops.push({
        x: Math.random() * (canvas.width - 40) + 20,
        y: -20,
        vy: Math.random() * 2.1 + 2.5,
        type,
      });
    }

    function setPointerX(clientX) {
      const rect = canvas.getBoundingClientRect();
      const relX = ((clientX - rect.left) / rect.width) * canvas.width;
      sleighX = Math.max(8, Math.min(canvas.width - sleighW - 8, relX - sleighW / 2));
    }

    canvas.addEventListener('pointermove', (e) => {
      if (running) setPointerX(e.clientX);
    });
    canvas.addEventListener('pointerdown', (e) => {
      if (running) setPointerX(e.clientX);
    });

    window.addEventListener('keydown', (e) => {
      if (!running) return;
      if (e.key === 'ArrowLeft' || e.key === 'a') moveDir = -1;
      if (e.key === 'ArrowRight' || e.key === 'd') moveDir = 1;
    });
    window.addEventListener('keyup', (e) => {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight' || e.key === 'a' || e.key === 'd') moveDir = 0;
    });

    const leftBtn = document.getElementById('cat-left');
    const rightBtn = document.getElementById('cat-right');
    const releaseMove = () => { moveDir = 0; };
    leftBtn.addEventListener('pointerdown', (e) => { e.preventDefault(); moveDir = -1; });
    leftBtn.addEventListener('pointerup', releaseMove);
    leftBtn.addEventListener('pointerleave', releaseMove);
    leftBtn.addEventListener('pointercancel', releaseMove);
    rightBtn.addEventListener('pointerdown', (e) => { e.preventDefault(); moveDir = 1; });
    rightBtn.addEventListener('pointerup', releaseMove);
    rightBtn.addEventListener('pointerleave', releaseMove);
    rightBtn.addEventListener('pointercancel', releaseMove);

    let lastFrame = 0;
    function frame(ts) {
      if (!running) return;
      const dt = lastFrame ? Math.min(50, ts - lastFrame) : 16;
      lastFrame = ts;

      sleighX = Math.max(8, Math.min(canvas.width - sleighW - 8, sleighX + moveDir * 7.5 * (dt / 16.67)));
      spawnAcc += dt;
      if (spawnAcc > 410) {
        spawnDrop();
        spawnAcc = 0;
      }

      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Draw sleigh
      const sy = canvas.height - 42;
      ctx.fillStyle = '#C62836';
      ctx.strokeStyle = '#F5C451';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.roundRect(sleighX, sy, sleighW, sleighH, 10);
      ctx.fill();
      ctx.stroke();

      // Update & draw drops
      const nextDrops = [];
      for (const d of drops) {
        d.y += d.vy * (dt / 16);
        ctx.font = '26px sans-serif';
        ctx.textAlign = 'center';
        const glyph = d.type === 'star' ? '⭐' : d.type === 'gift' ? '🎁' : d.type === 'coal' ? '🪨' : '❄️';
        ctx.fillText(glyph, d.x, d.y);

        const hit = d.y >= sy - 8 && d.y <= sy + sleighH + 10 && d.x >= sleighX - 10 && d.x <= sleighX + sleighW + 10;
        if (hit) {
          if (d.type === 'coal') {
            score = Math.max(0, score - 15);
            playTone(180, 140);
          } else {
            const pts = d.type === 'star' ? 20 : d.type === 'gift' ? 15 : 10;
            score += pts;
            catches += 1;
            playTone(660, 100);
          }
          scoreEl.textContent = String(score);
        } else if (d.y < canvas.height + 30) {
          nextDrops.push(d);
        }
      }
      drops = nextDrops;
      requestAnimationFrame(frame);
    }

    startBtn.addEventListener('click', () => {
      if (running) return;
      running = true;
      startBtn.disabled = true;
      startBtn.textContent = 'Playing...';
      requestAnimationFrame(frame);
      const timer = setInterval(() => {
        timeLeft -= 1;
        timeEl.textContent = `${timeLeft}s`;
        if (timeLeft <= 0) {
          clearInterval(timer);
          running = false;
          const finalPts = Math.min(maxPoints, score);
          submitGameScore(finalPts, catches, Math.max(catches, 1), `Caught ${catches} festive treasures for ${finalPts} XP!`);
        }
      }, 1000);
    });
  }

  // ------------------------------------------------------------------------
  // 5. JINGLE BELL SEQUENCE (5-Round Musical Memory)
  // ------------------------------------------------------------------------
  function initSequenceGame() {
    const tones = [523.25, 659.25, 783.99, 1046.5];
    const labels = ['Crimson Bell', 'Emerald Bell', 'Golden Bell', 'Frost Bell'];
    let round = 1;
    const totalRounds = 5;
    let sequence = [];
    let playerStep = 0;
    let acceptingInput = false;

    stage.innerHTML = `
      <div class="mini-game-topbar">
        <div><strong>Watch the glowing bells chime, then repeat the exact melody!</strong></div>
        <div class="mini-stat-row">
          <span class="mini-pill">Round: <strong id="seq-round">1 / ${totalRounds}</strong></span>
          <span class="mini-pill">Status: <strong id="seq-status">Press Start</strong></span>
        </div>
      </div>
      <div class="bell-pad-grid">
        ${[0, 1, 2, 3].map((i) => `<button type="button" class="bell-pad" data-pad="${i}"><span>🔔</span><small>${labels[i]}</small></button>`).join('')}
      </div>
      <div class="center-cta">
        <button type="button" class="btn btn-gold" id="seq-start">Start Melody Challenge</button>
      </div>
    `;

    const roundEl = document.getElementById('seq-round');
    const statusEl = document.getElementById('seq-status');
    const startBtn = document.getElementById('seq-start');
    const pads = stage.querySelectorAll('.bell-pad');

    function flashPad(idx) {
      const pad = pads[idx];
      if (!pad) return;
      pad.classList.add('lit');
      playTone(tones[idx], 260);
      setTimeout(() => pad.classList.remove('lit'), 340);
    }

    function playRound() {
      acceptingInput = false;
      playerStep = 0;
      roundEl.textContent = `${round} / ${totalRounds}`;
      statusEl.textContent = 'Listen closely...';
      sequence.push(Math.floor(Math.random() * 4));
      if (round === 1) sequence.push(Math.floor(Math.random() * 4)); // start at length 2

      sequence.forEach((padIdx, i) => {
        setTimeout(() => {
          flashPad(padIdx);
          if (i === sequence.length - 1) {
            setTimeout(() => {
              acceptingInput = true;
              statusEl.textContent = 'Your turn!';
            }, 420);
          }
        }, 560 * (i + 1));
      });
    }

    pads.forEach((pad) => {
      pad.addEventListener('click', () => {
        if (!acceptingInput) return;
        const idx = parseInt(pad.dataset.pad, 10);
        flashPad(idx);
        if (idx === sequence[playerStep]) {
          playerStep += 1;
          if (playerStep >= sequence.length) {
            acceptingInput = false;
            if (round >= totalRounds) {
              submitGameScore(maxPoints, totalRounds, totalRounds, 'Mastered all 5 Jingle Bell Sequences!');
            } else {
              round += 1;
              statusEl.textContent = '✓ Round Clear!';
              setTimeout(playRound, 800);
            }
          }
        } else {
          acceptingInput = false;
          playTone(190, 300);
          const cleared = round - 1;
          const pts = Math.round((cleared / totalRounds) * maxPoints);
          statusEl.textContent = 'Wrong bell!';
          setTimeout(() => {
            submitGameScore(pts, cleared, totalRounds, `Completed ${cleared} of ${totalRounds} Jingle Bell rounds.`);
          }, 750);
        }
      });
    });

    startBtn.addEventListener('click', () => {
      startBtn.style.display = 'none';
      playRound();
    });
  }

  // ------------------------------------------------------------------------
  // 6. STARLIGHT TREE DECORATOR (3 Solvable 3x3 Lights-Out Boards)
  // ------------------------------------------------------------------------
  function initLightsGame() {
    // Guaranteed solvable boards generated by toggling specific cells from an all-lit board
    const puzzles = [
      [4],          // 1 move to solve!
      [0, 8],       // 2 moves
      [1, 3, 7],    // 3 moves
    ];
    let boardIdx = 0;
    let solvedBoards = 0;
    let cells = [];
    let boardLocked = false;

    function applyToggle(arr, idx) {
      const r = Math.floor(idx / 3);
      const c = idx % 3;
      const targets = [idx];
      if (r > 0) targets.push(idx - 3);
      if (r < 2) targets.push(idx + 3);
      if (c > 0) targets.push(idx - 1);
      if (c < 2) targets.push(idx + 1);
      for (const t of targets) arr[t] = arr[t] ? 0 : 1;
    }

    function loadBoard() {
      boardLocked = false;
      cells = Array(9).fill(1);
      for (const move of puzzles[boardIdx]) applyToggle(cells, move);
      renderBoard();
    }

    function renderBoard() {
      const litCount = cells.filter(Boolean).length;
      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div><strong>Light up all 9 Star Ornaments! Tapping a tile flips it &amp; adjacent neighbors.</strong></div>
          <div class="mini-stat-row">
            <span class="mini-pill">Board: <strong>${boardIdx + 1} / ${puzzles.length}</strong></span>
            <span class="mini-pill">Lit: <strong>${litCount} / 9</strong></span>
          </div>
        </div>
        <div class="lights-grid-3x3" id="lights-grid">
          ${cells.map((on, i) => `<button type="button" class="star-cell ${on ? 'on' : ''}" data-cell="${i}">★</button>`).join('')}
        </div>
        <div class="center-cta" style="display:flex;justify-content:center;gap:12px;flex-wrap:wrap;">
          <button type="button" class="btn btn-glass btn-sm" id="lights-reset">↻ Reset Board</button>
          <button type="button" class="btn btn-outline-gold btn-sm" id="lights-finish">Finish &amp; Save (${Math.round((solvedBoards / puzzles.length) * maxPoints)} XP)</button>
        </div>
      `;

      stage.querySelectorAll('.star-cell').forEach((btn) => {
        btn.addEventListener('click', () => {
          if (boardLocked) return;
          const idx = parseInt(btn.dataset.cell, 10);
          applyToggle(cells, idx);
          playTone(cells[idx] ? 660 : 440, 100);
          if (cells.every((v) => v === 1)) {
            boardLocked = true;
            solvedBoards += 1;
            playTone(880, 220);
            if (boardIdx + 1 >= puzzles.length) {
              submitGameScore(maxPoints, puzzles.length, puzzles.length, 'Illuminated all 3 Starlight Tree Grids!');
            } else {
              boardIdx += 1;
              renderBoard();
              setTimeout(loadBoard, 420);
            }
          } else {
            renderBoard();
          }
        });
      });

      document.getElementById('lights-reset').addEventListener('click', loadBoard);
      document.getElementById('lights-finish').addEventListener('click', () => {
        const pts = Math.round((solvedBoards / puzzles.length) * maxPoints);
        submitGameScore(pts, solvedBoards, puzzles.length, `Illuminated ${solvedBoards} of ${puzzles.length} Starlight Tree Grids.`);
      });
    }

    loadBoard();
  }

  // Boot the matching game engine
  if (gameType === 'memory') initMemoryGame();
  else if (gameType === 'cipher') initCipherGame();
  else if (gameType === 'scramble') initScrambleGame();
  else if (gameType === 'catcher') initCatcherGame();
  else if (gameType === 'sequence') initSequenceGame();
  else if (gameType === 'lights') initLightsGame();
})();
