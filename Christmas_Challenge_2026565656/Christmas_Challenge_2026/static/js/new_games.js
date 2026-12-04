/* ==========================================================================
   Christmas Challenge 2026 — Games 11-15 Hard & Funny Interactive Engines
   ========================================================================== */
(function () {
  const stage = document.getElementById('interactive-game-stage');
  if (!stage) return;

  const gameType = stage.dataset.gameType;
  const handledTypes = [
    'detective',
    'trick_quiz',
    'secret_code',
    'escape_room',
    'impossible_reflex',
  ];
  if (!handledTypes.includes(gameType)) return;

  const attemptToken = stage.dataset.attemptToken || '';
  const submitUrl = stage.dataset.submitUrl;
  const verifyUrl = stage.dataset.verifyUrl;
  const csrfToken = document.body.dataset.csrf || '';
  const gameConfig = JSON.parse(document.getElementById('game-config-data')?.textContent || '{}');
  const puzzleItems = JSON.parse(document.getElementById('puzzle-items-data')?.textContent || '[]');
  const startTime = Date.now();
  let submitted = false;

  function esc(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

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

  async function postJson(url, bodyObj) {
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRF-Token': csrfToken,
      },
      body: JSON.stringify(bodyObj),
    });
    const data = await res.json();
    if (!res.ok && !data.ok) {
      throw new Error(data.error || 'Server error');
    }
    return data;
  }

  async function submitOfficialRun(telemetry) {
    if (submitted) return;
    submitted = true;
    const duration = Math.max(1, Math.round((Date.now() - startTime) / 1000));
    try {
      const data = await postJson(submitUrl, {
        ...telemetry,
        attempt_token: attemptToken,
        duration_seconds: duration,
      });
      if (data.ok && data.result_url) {
        playSfx(987, 220);
        window.location.href = data.result_url;
        return;
      }
    } catch (err) {
      submitted = false;
      const box = stage.querySelector('#ng-submit-status');
      if (box) box.textContent = err.message || 'Submission blocked — please try again.';
    }
  }

  function renderIntroScreen(iconEmoji, title, tagline, bulletsHtml, btnLabel, onStart) {
    stage.innerHTML = `
      <div class="ng-intro-card">
        <div class="ng-intro-emoji">${iconEmoji}</div>
        <h2>${esc(title)}</h2>
        <p class="ng-intro-lead">${esc(tagline)}</p>
        <ul class="ng-intro-rules">${bulletsHtml}</ul>
        <button type="button" class="btn btn-gold btn-xl btn-glow" id="ng-start-btn">${esc(btnLabel)}</button>
      </div>
    `;
    document.getElementById('ng-start-btn').addEventListener('click', () => {
      playSfx(660, 120);
      onStart();
    });
  }

  function renderPausedOverlay(onResume, onRestart) {
    return `
      <div class="ng-pause-overlay" id="ng-pause-overlay" hidden>
        <div class="ng-pause-box">
          <h3>⏸ Game Paused</h3>
          <p>Santa is holding the stopwatch while you grab hot cocoa.</p>
          <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;">
            <button type="button" class="btn btn-gold" id="ng-resume-btn">▶ Resume</button>
            <button type="button" class="btn btn-glass" id="ng-pause-restart-btn">↻ Restart Run</button>
          </div>
        </div>
      </div>
    `;
  }

  // ========================================================================
  // GAME 11: SANTA'S CRIME INVESTIGATION (detective)
  // ========================================================================
  function initDetectiveGame() {
    if (!puzzleItems.length) {
      stage.innerHTML = `<div class="puzzle-box"><p>No investigation cases configured yet.</p></div>`;
      return;
    }

    let caseIdx = 0;
    let solvedCases = 0;
    let totalMistakes = 0;
    let paused = false;
    let caseSolved = false;
    const inspectedClues = new Set();
    const interviewedSuspects = new Set();
    const eliminatedSuspects = new Set();

    function renderCase() {
      const item = puzzleItems[caseIdx];
      const pl = item.payload || {};
      const suspects = pl.suspects || [];
      const clues = pl.clues || [];
      caseSolved = false;
      inspectedClues.clear();
      interviewedSuspects.clear();
      eliminatedSuspects.clear();

      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div>
            <strong>🕵️ Case ${caseIdx + 1} / ${puzzleItems.length}: ${esc(item.title)}</strong>
            <span class="mini-pill" style="margin-left:8px;">Difficulty: <strong>${esc(item.difficulty)}</strong></span>
          </div>
          <div class="mini-stat-row">
            <span class="mini-pill">Solved: <strong>${solvedCases} / ${puzzleItems.length}</strong></span>
            <span class="mini-pill">Wrong Accusations: <strong id="det-mistakes">${totalMistakes}</strong></span>
            <button type="button" class="btn btn-glass btn-sm" id="det-pause-btn">⏸ Pause</button>
            <button type="button" class="btn btn-glass btn-sm" id="det-restart-btn">↻ Restart</button>
          </div>
        </div>

        <div class="det-case-brief">
          <span class="det-badge">${esc(pl.case_badge || '🔍 North Pole Dossier')}</span>
          <p>${esc(item.prompt)}</p>
        </div>

        <div class="det-grid">
          <div class="det-col">
            <h3>1. Forensic Clues (Click to Examine)</h3>
            <div class="det-clues-list" id="det-clues-list">
              ${clues.map((c) => `
                <button type="button" class="det-clue-card" data-clue-id="${esc(c.id)}">
                  <div class="det-clue-head"><strong>🔬 ${esc(c.label)}</strong><span class="det-clue-tag">Examine →</span></div>
                  <p class="det-clue-body" hidden>${esc(c.text)}</p>
                </button>
              `).join('')}
            </div>
          </div>

          <div class="det-col">
            <h3>2. Suspect Lineup &amp; Deduction</h3>
            <div class="det-suspects-grid" id="det-suspects-grid">
              ${suspects.map((s) => `
                <article class="det-suspect-card" data-suspect="${esc(s.id)}">
                  <div class="det-sus-head">
                    <span class="det-sus-avatar">${s.avatar || '🧝'}</span>
                    <div>
                      <strong>${esc(s.name)}</strong>
                      <small>${esc(s.role)}</small>
                    </div>
                  </div>
                  <p class="det-sus-stmt">"${esc(s.statement)}"</p>
                  <div class="det-sus-interrogation" id="interrogate-${esc(s.id)}" hidden>
                    💬 ${esc(s.interrogation_quote)}
                  </div>
                  <div class="det-sus-actions">
                    <button type="button" class="btn btn-glass btn-sm det-btn-interview" data-suspect="${esc(s.id)}">🎤 Interrogate</button>
                    <button type="button" class="btn btn-glass btn-sm det-btn-clear" data-suspect="${esc(s.id)}">✕ Cross Out</button>
                    <button type="button" class="btn btn-gold btn-sm det-btn-accuse" data-suspect="${esc(s.id)}">⚖️ Indict Culprit</button>
                  </div>
                </article>
              `).join('')}
            </div>
          </div>
        </div>

        <div id="det-feedback" class="ng-feedback-banner" hidden></div>
        ${renderPausedOverlay()}
      `;

      const pauseOverlay = document.getElementById('ng-pause-overlay');
      const setPaused = (val) => {
        paused = val;
        pauseOverlay.hidden = !paused;
      };
      document.getElementById('det-pause-btn').addEventListener('click', () => setPaused(true));
      document.getElementById('ng-resume-btn').addEventListener('click', () => setPaused(false));
      const resetAll = () => window.location.reload();
      document.getElementById('det-restart-btn').addEventListener('click', resetAll);
      document.getElementById('ng-pause-restart-btn').addEventListener('click', resetAll);

      stage.querySelectorAll('.det-clue-card').forEach((card) => {
        card.addEventListener('click', () => {
          if (paused) return;
          card.classList.add('examined');
          card.querySelector('.det-clue-body').hidden = false;
          card.querySelector('.det-clue-tag').textContent = '✓ Examined';
          inspectedClues.add(card.dataset.clueId);
          playSfx(520, 90);
        });
      });

      stage.querySelectorAll('.det-btn-interview').forEach((btn) => {
        btn.addEventListener('click', () => {
          if (paused) return;
          const sid = btn.dataset.suspect;
          const box = document.getElementById(`interrogate-${sid}`);
          box.hidden = !box.hidden;
          interviewedSuspects.add(sid);
          playSfx(440, 80);
        });
      });

      stage.querySelectorAll('.det-btn-clear').forEach((btn) => {
        btn.addEventListener('click', () => {
          if (paused || caseSolved) return;
          const sid = btn.dataset.suspect;
          const card = stage.querySelector(`.det-suspect-card[data-suspect="${sid}"]`);
          if (eliminatedSuspects.has(sid)) {
            eliminatedSuspects.delete(sid);
            card.classList.remove('eliminated');
            btn.textContent = '✕ Cross Out';
          } else {
            eliminatedSuspects.add(sid);
            card.classList.add('eliminated');
            btn.textContent = '↩ Restore';
          }
          playSfx(330, 80);
        });
      });

      stage.querySelectorAll('.det-btn-accuse').forEach((btn) => {
        btn.addEventListener('click', async () => {
          if (paused || caseSolved) return;
          const sid = btn.dataset.suspect;
          btn.disabled = true;
          try {
            const res = await postJson(verifyUrl, {
              puzzle_id: item.id,
              answer: sid,
              attempt_token: attemptToken,
            });
            const fb = document.getElementById('det-feedback');
            fb.hidden = false;
            if (res.is_right) {
              caseSolved = true;
              solvedCases += 1;
              playSfx(880, 180);
              stage.querySelectorAll('.det-btn-accuse').forEach((b) => (b.disabled = true));
              fb.className = 'ng-feedback-banner success';
              fb.innerHTML = `
                <strong>🎉 CASE CRACKED! ${esc(res.reaction)}</strong>
                <p>${esc(res.explanation || '')}</p>
                <button type="button" class="btn btn-gold" id="det-next-btn">
                  ${caseIdx + 1 >= puzzleItems.length ? 'Submit Official Investigation Score →' : 'Proceed to Next Mystery Case →'}
                </button>
              `;
              document.getElementById('det-next-btn').addEventListener('click', () => {
                if (caseIdx + 1 >= puzzleItems.length) {
                  renderCompletion();
                } else {
                  caseIdx += 1;
                  renderCase();
                }
              });
            } else {
              totalMistakes += 1;
              document.getElementById('det-mistakes').textContent = String(totalMistakes);
              playSfx(200, 190, 'sawtooth');
              const card = stage.querySelector(`.det-suspect-card[data-suspect="${sid}"]`);
              if (card) card.classList.add('eliminated');
              fb.className = 'ng-feedback-banner error';
              fb.innerHTML = `<strong>🚨 False Indictment! (-${gameConfig.wrong_accusation_penalty || 15} XP penalty)</strong><p>${esc(res.reaction)}</p>`;
            }
          } catch (err) {
            btn.disabled = false;
          }
        });
      });
    }

    function renderCompletion() {
      stage.innerHTML = `
        <div class="ng-complete-card">
          <div class="ng-intro-emoji">🏆</div>
          <h2>Investigation Complete!</h2>
          <p>Cases Solved: <strong>${solvedCases} / ${puzzleItems.length}</strong> • Wrong Accusations: <strong>${totalMistakes}</strong></p>
          <p id="ng-submit-status" style="color:var(--gold);"></p>
          <button type="button" class="btn btn-gold btn-xl btn-glow" id="ng-claim-btn">Claim Official Score →</button>
        </div>
      `;
      document.getElementById('ng-claim-btn').addEventListener('click', () => {
        submitOfficialRun({
          correct_count: solvedCases,
          total_count: puzzleItems.length,
          summary: `Cracked ${solvedCases}/${puzzleItems.length} North Pole mysteries (${totalMistakes} wrong accusations).`,
        });
      });
    }

    renderIntroScreen(
      '🕵️‍♂️',
      "Santa's Crime Investigation",
      'Gifts, batteries, and cakes are vanishing across the North Pole! Read forensic clues carefully, interrogate suspects, and eliminate the innocent before making your accusation.',
      '<li>2 randomized Hard &amp; Very Hard mystery cases per run.</li><li>Wrong accusations trigger hilarious reactions AND cost -15 XP!</li><li>Zero guessing needed — every culprit is uniquely proven by logic.</li>',
      'Open Case Files →',
      renderCase
    );
  }

  // ========================================================================
  // GAME 12: DON'T TRUST YOUR BRAIN (trick_quiz)
  // ========================================================================
  function initTrickQuizGame() {
    if (!puzzleItems.length) {
      stage.innerHTML = `<div class="puzzle-box"><p>No trick questions configured yet.</p></div>`;
      return;
    }

    let qIdx = 0;
    let rightCount = 0;
    let paused = false;
    let locked = false;
    let timerId = null;
    let timeLeftMs = 0;

    function renderQ() {
      clearInterval(timerId);
      locked = false;
      const item = puzzleItems[qIdx];
      const pl = item.payload || {};
      const limitSec = parseInt(pl.time_limit || gameConfig.default_seconds || 13, 10);
      timeLeftMs = limitSec * 1000;
      const opts = pl.options || {};

      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div>
            <strong>🧠 Round ${qIdx + 1} / ${puzzleItems.length}</strong>
            <span class="mini-pill" style="margin-left:8px;">Difficulty: <strong>${esc(item.difficulty)}</strong></span>
          </div>
          <div class="mini-stat-row">
            <span class="mini-pill">Outsmarted: <strong>${rightCount}</strong></span>
            <span class="mini-pill" id="tq-timer-pill">Timer: <strong id="tq-sec">${limitSec}s</strong></span>
            <button type="button" class="btn btn-glass btn-sm" id="tq-pause-btn">⏸ Pause</button>
            <button type="button" class="btn btn-glass btn-sm" id="tq-restart-btn">↻ Restart</button>
          </div>
        </div>

        <div class="quiz-progress-bar" style="margin-bottom:14px;">
          <div class="quiz-progress-fill" id="tq-bar" style="width:100%;"></div>
        </div>

        <div class="tq-question-box glass-card" id="tq-q-box">
          <h3>${esc(item.prompt)}</h3>
          <div class="options-grid" style="margin-top:16px;">
            ${Object.entries(opts).map(([k, v]) => `
              <button type="button" class="option-tile cinema-opt-btn tq-opt" data-choice="${esc(k)}">
                <span class="opt-key">${esc(k)}</span>
                <span class="opt-text">${esc(v)}</span>
              </button>
            `).join('')}
          </div>
        </div>

        <div id="tq-feedback" class="ng-feedback-banner" hidden></div>
        ${renderPausedOverlay()}
      `;

      const secEl = document.getElementById('tq-sec');
      const barEl = document.getElementById('tq-bar');
      const pillEl = document.getElementById('tq-timer-pill');
      const qBox = document.getElementById('tq-q-box');
      const pauseOv = document.getElementById('ng-pause-overlay');

      const setPause = (val) => {
        paused = val;
        pauseOv.hidden = !paused;
        qBox.style.filter = paused ? 'blur(12px)' : 'none';
      };
      document.getElementById('tq-pause-btn').addEventListener('click', () => setPause(true));
      document.getElementById('ng-resume-btn').addEventListener('click', () => setPause(false));
      const doRestart = () => window.location.reload();
      document.getElementById('tq-restart-btn').addEventListener('click', doRestart);
      document.getElementById('ng-pause-restart-btn').addEventListener('click', doRestart);

      let lastTick = Date.now();
      timerId = setInterval(() => {
        if (paused || locked) {
          lastTick = Date.now();
          return;
        }
        const now = Date.now();
        timeLeftMs = Math.max(0, timeLeftMs - (now - lastTick));
        lastTick = now;
        const secShown = Math.ceil(timeLeftMs / 1000);
        secEl.textContent = `${secShown}s`;
        barEl.style.width = `${Math.max(0, (timeLeftMs / (limitSec * 1000)) * 100)}%`;
        if (secShown <= 4) pillEl.style.borderColor = '#F87171';
        if (timeLeftMs <= 0) {
          submitChoice('');
        }
      }, 120);

      async function submitChoice(choice) {
        if (locked) return;
        locked = true;
        clearInterval(timerId);
        stage.querySelectorAll('.tq-opt').forEach((b) => (b.disabled = true));
        try {
          const res = await postJson(verifyUrl, {
            puzzle_id: item.id,
            answer: choice,
            attempt_token: attemptToken,
          });
          if (res.is_right) {
            rightCount += 1;
            playSfx(784, 140);
          } else {
            playSfx(190, 210, 'sawtooth');
          }
          stage.querySelectorAll('.tq-opt').forEach((btn) => {
            if (btn.dataset.choice === res.correct_option) btn.classList.add('opt-correct');
            else if (btn.dataset.choice === choice && !res.is_right) btn.classList.add('opt-wrong');
          });
          const fb = document.getElementById('tq-feedback');
          fb.hidden = false;
          fb.className = `ng-feedback-banner ${res.is_right ? 'success' : 'error'}`;
          fb.innerHTML = `
            <strong>${res.is_right ? '🎯' : '🤡'} ${esc(res.reaction)}</strong>
            <p>${esc(res.explanation || '')}</p>
            <button type="button" class="btn btn-gold" id="tq-next-btn">
              ${qIdx + 1 >= puzzleItems.length ? 'See Brain Survival Score →' : 'Next Trap Question →'}
            </button>
          `;
          document.getElementById('tq-next-btn').addEventListener('click', () => {
            if (qIdx + 1 >= puzzleItems.length) {
              renderDone();
            } else {
              qIdx += 1;
              renderQ();
            }
          });
        } catch (err) {
          locked = false;
        }
      }

      stage.querySelectorAll('.tq-opt').forEach((btn) => {
        btn.addEventListener('click', () => {
          if (!paused) submitChoice(btn.dataset.choice);
        });
      });
    }

    function renderDone() {
      clearInterval(timerId);
      stage.innerHTML = `
        <div class="ng-complete-card">
          <div class="ng-intro-emoji">🧠</div>
          <h2>Mind-Trap Gauntlet Complete!</h2>
          <p>You outsmarted <strong>${rightCount} / ${puzzleItems.length}</strong> deceptive Christmas brain traps!</p>
          <p id="ng-submit-status" style="color:var(--gold);"></p>
          <button type="button" class="btn btn-gold btn-xl btn-glow" id="ng-claim-btn">Claim Official Score →</button>
        </div>
      `;
      document.getElementById('ng-claim-btn').addEventListener('click', () => {
        submitOfficialRun({
          correct_count: rightCount,
          total_count: puzzleItems.length,
          summary: `Survived ${rightCount}/${puzzleItems.length} rounds of Don't Trust Your Brain!`,
        });
      });
    }

    renderIntroScreen(
      '🤯',
      "Don't Trust Your Brain",
      'Your fast instincts are your worst enemy here! Read every single word carefully before the ticking trap timer runs out.',
      '<li>8 rapid-fire escalating trick questions with fair, unambiguous logic.</li><li>Timers tighten as rounds get trickier (14s down to 10s).</li><li>Prepare to get roasted if you fall for obvious impulse traps!</li>',
      'Start Mind-Trap Test →',
      renderQ
    );
  }

  // ========================================================================
  // GAME 13: CRACK SANTA'S SECRET CODE (secret_code)
  // ========================================================================
  function initSecretCodeGame() {
    if (!puzzleItems.length) {
      stage.innerHTML = `<div class="puzzle-box"><p>No code puzzles configured yet.</p></div>`;
      return;
    }

    let sIdx = 0;
    let crackedCount = 0;
    let hintsLeft = parseInt(gameConfig.max_hints || 3, 10);
    let paused = false;
    let stageLocked = false;

    function renderStage() {
      stageLocked = false;
      const item = puzzleItems[sIdx];
      const pl = item.payload || {};
      const lines = pl.puzzle_lines || [];

      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div>
            <strong>🔐 Stage ${sIdx + 1} / ${puzzleItems.length}: ${esc(item.title)}</strong>
            <span class="mini-pill" style="margin-left:8px;">${esc(item.difficulty)}</span>
          </div>
          <div class="mini-stat-row">
            <span class="mini-pill">Unlocked: <strong>${crackedCount} / ${puzzleItems.length}</strong></span>
            <span class="mini-pill">Hints Left: <strong id="sc-hints-left">${hintsLeft}</strong></span>
            <button type="button" class="btn btn-glass btn-sm" id="sc-pause-btn">⏸ Pause</button>
            <button type="button" class="btn btn-glass btn-sm" id="sc-restart-btn">↻ Restart</button>
          </div>
        </div>

        <div class="sc-vault-box glass-card">
          <p class="sc-stage-sub">${esc(item.prompt)}</p>
          <div class="sc-terminal">
            ${lines.map((ln) => `<div class="sc-line">${esc(ln)}</div>`).join('')}
          </div>

          <details class="sc-ref-drawer">
            <summary>📖 Open A=1..Z=26 Alphabet Reference Chart</summary>
            <div class="sc-alpha-grid">
              ${'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('').map((ch, idx) => `<span><strong>${ch}</strong>=${idx + 1}</span>`).join('')}
            </div>
          </details>

          <div class="sc-input-row">
            <input type="text" id="sc-answer-input" class="form-input" placeholder="${esc(pl.input_placeholder || 'Enter decoded answer...')}" autocomplete="off">
            <button type="button" class="btn btn-gold" id="sc-submit-btn">Unlock Stage →</button>
            <button type="button" class="btn btn-glass" id="sc-hint-btn" ${hintsLeft <= 0 ? 'disabled' : ''}>💡 Use Hint (-${gameConfig.hint_penalty || 5} XP)</button>
          </div>

          <div id="sc-hint-box" class="ng-feedback-banner" hidden></div>
          <div id="sc-feedback" class="ng-feedback-banner" hidden></div>
        </div>
        ${renderPausedOverlay()}
      `;

      const input = document.getElementById('sc-answer-input');
      const pauseOv = document.getElementById('ng-pause-overlay');
      const setPause = (v) => {
        paused = v;
        pauseOv.hidden = !paused;
      };
      document.getElementById('sc-pause-btn').addEventListener('click', () => setPause(true));
      document.getElementById('ng-resume-btn').addEventListener('click', () => setPause(false));
      const doRestart = () => window.location.reload();
      document.getElementById('sc-restart-btn').addEventListener('click', doRestart);
      document.getElementById('ng-pause-restart-btn').addEventListener('click', doRestart);

      document.getElementById('sc-hint-btn').addEventListener('click', async () => {
        if (paused || stageLocked || hintsLeft <= 0) return;
        try {
          const res = await postJson(verifyUrl, {
            puzzle_id: item.id,
            action: 'hint',
            attempt_token: attemptToken,
          });
          if (res.ok) {
            hintsLeft = res.hints_left;
            document.getElementById('sc-hints-left').textContent = String(hintsLeft);
            if (hintsLeft <= 0) document.getElementById('sc-hint-btn').disabled = true;
            const hb = document.getElementById('sc-hint-box');
            hb.hidden = false;
            hb.className = 'ng-feedback-banner info';
            hb.innerHTML = `<strong>💡 Elf Cipher Hint:</strong> <p>${esc(res.hint)}</p>`;
            playSfx(620, 110);
          }
        } catch (e) {}
      });

      const trySubmit = async () => {
        if (paused || stageLocked) return;
        const val = input.value.trim();
        if (!val) return;
        try {
          const res = await postJson(verifyUrl, {
            puzzle_id: item.id,
            action: 'verify',
            answer: val,
            attempt_token: attemptToken,
          });
          const fb = document.getElementById('sc-feedback');
          fb.hidden = false;
          if (res.is_right) {
            stageLocked = true;
            crackedCount += 1;
            playSfx(880, 180);
            fb.className = 'ng-feedback-banner success';
            fb.innerHTML = `
              <strong>${esc(res.reaction)}</strong>
              <p>${esc(res.explanation || '')}</p>
              <button type="button" class="btn btn-gold" id="sc-next-btn">
                ${sIdx + 1 >= puzzleItems.length ? 'Open Final Vault Trophy →' : 'Next Cipher Stage →'}
              </button>
            `;
            document.getElementById('sc-next-btn').addEventListener('click', () => {
              if (sIdx + 1 >= puzzleItems.length) {
                renderDone();
              } else {
                sIdx += 1;
                renderStage();
              }
            });
          } else {
            playSfx(210, 180, 'sawtooth');
            fb.className = 'ng-feedback-banner error';
            fb.innerHTML = `<strong>🚨 Vault Denied!</strong><p>${esc(res.reaction)}</p>`;
            input.select();
          }
        } catch (e) {}
      };

      document.getElementById('sc-submit-btn').addEventListener('click', trySubmit);
      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') trySubmit();
      });
      input.focus();
    }

    function renderDone() {
      stage.innerHTML = `
        <div class="ng-complete-card">
          <div class="ng-intro-emoji">🔐</div>
          <h2>Santa's Secret Vault Cracked!</h2>
          <p>Unlocked <strong>${crackedCount} / ${puzzleItems.length}</strong> multi-layer cipher locks!</p>
          <p id="ng-submit-status" style="color:var(--gold);"></p>
          <button type="button" class="btn btn-gold btn-xl btn-glow" id="ng-claim-btn">Claim Official Score →</button>
        </div>
      `;
      document.getElementById('ng-claim-btn').addEventListener('click', () => {
        submitOfficialRun({
          correct_count: crackedCount,
          total_count: puzzleItems.length,
          summary: `Cracked ${crackedCount}/${puzzleItems.length} North Pole Vault Cipher stages!`,
        });
      });
    }

    renderIntroScreen(
      '🔐',
      "Crack Santa's Secret Code",
      'Break into Santa’s encrypted gift vault! Decode symbol equations, recursive number locks, Caesar alphabet shifts, and substitution ciphers.',
      '<li>4 progressive security tiers drawn from a randomized cipher bank.</li><li>3 shared Hints max — each hint costs -5 XP so think sharp first!</li><li>Every code is validated live against the North Pole Vault server.</li>',
      'Approach Cipher Terminal →',
      renderStage
    );
  }

  // ========================================================================
  // GAME 14: ESCAPE THE CHRISTMAS ROOM (escape_room)
  // ========================================================================
  function initEscapeRoomGame() {
    if (!puzzleItems.length) {
      stage.innerHTML = `<div class="puzzle-box"><p>No escape rooms configured yet.</p></div>`;
      return;
    }

    let rIdx = 0;
    let escapedRooms = 0;
    let hintsLeft = parseInt(gameConfig.max_hints || 3, 10);
    let paused = false;
    let roomSolved = false;
    const inventory = new Map(); // id -> {id, name, emoji}
    let selectedItemId = null;

    function renderRoom() {
      roomSolved = false;
      const item = puzzleItems[rIdx];
      const pl = item.payload || {};
      const hotspots = pl.hotspots || [];

      const renderInv = () => {
        const tray = document.getElementById('er-inventory');
        if (!tray) return;
        if (!inventory.size) {
          tray.innerHTML = `<span class="er-inv-empty">Empty — click objects in the room to collect tools &amp; clues!</span>`;
          return;
        }
        tray.innerHTML = Array.from(inventory.values()).map((it) => `
          <button type="button" class="er-inv-item ${selectedItemId === it.id ? 'selected' : ''}" data-item-id="${esc(it.id)}">
            <span>${it.emoji || '🔑'}</span>
            <strong>${esc(it.name)}</strong>
          </button>
        `).join('');
        tray.querySelectorAll('.er-inv-item').forEach((btn) => {
          btn.addEventListener('click', () => {
            const iid = btn.dataset.itemId;
            selectedItemId = selectedItemId === iid ? null : iid;
            renderInv();
            playSfx(540, 70);
          });
        });
      };

      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div>
            <strong>🚪 ${esc(item.title)}</strong>
            <span class="mini-pill" style="margin-left:8px;">Stage ${rIdx + 1} / ${puzzleItems.length}</span>
          </div>
          <div class="mini-stat-row">
            <span class="mini-pill">Hints: <strong id="er-hints-left">${hintsLeft}</strong></span>
            <button type="button" class="btn btn-glass btn-sm" id="er-pause-btn">⏸ Pause</button>
            <button type="button" class="btn btn-glass btn-sm" id="er-restart-btn">↻ Restart</button>
          </div>
        </div>

        <p class="er-brief">${esc(item.prompt)}</p>

        <div class="er-layout">
          <div class="er-scene-wrap theme-${esc(pl.scene_theme || 'workshop')}">
            <div class="er-room-banner">${esc(pl.room_title || item.title)}</div>
            <div class="er-hotspots-layer">
              ${hotspots.map((hs) => `
                <button type="button"
                        class="er-hotspot"
                        style="left:${hs.x}%;top:${hs.y}%;"
                        data-hs-id="${esc(hs.id)}">
                  <span class="er-hs-emoji">${hs.emoji || '🎁'}</span>
                  <span class="er-hs-label">${esc(hs.label)}</span>
                </button>
              `).join('')}
            </div>
          </div>

          <div class="er-side-panel glass-card">
            <h4>🎒 Detective Inventory (Click item to equip)</h4>
            <div class="er-inventory" id="er-inventory"></div>

            <h4>💬 Character &amp; Clue Log</h4>
            <div class="er-dialogue-box" id="er-dialogue">
              Click objects inside the Christmas room to search for hidden tools, clues, and grumpy elves!
            </div>

            <h4>🔢 Unlock Exit Keypad</h4>
            <div class="er-keypad-row">
              <input type="text" id="er-code-input" class="form-input" placeholder="Enter 3-digit escape code..." autocomplete="off">
              <button type="button" class="btn btn-gold" id="er-unlock-btn">Unlock Door →</button>
            </div>
            <div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap;">
              <button type="button" class="btn btn-glass btn-sm" id="er-hint-btn" ${hintsLeft <= 0 ? 'disabled' : ''}>💡 Hint (-${gameConfig.hint_penalty || 5} XP)</button>
            </div>
            <div id="er-feedback" class="ng-feedback-banner" hidden style="margin-top:10px;"></div>
          </div>
        </div>
        ${renderPausedOverlay()}
      `;

      renderInv();

      const pauseOv = document.getElementById('ng-pause-overlay');
      const setPause = (v) => {
        paused = v;
        pauseOv.hidden = !paused;
      };
      document.getElementById('er-pause-btn').addEventListener('click', () => setPause(true));
      document.getElementById('ng-resume-btn').addEventListener('click', () => setPause(false));
      const doRestart = () => window.location.reload();
      document.getElementById('er-restart-btn').addEventListener('click', doRestart);
      document.getElementById('ng-pause-restart-btn').addEventListener('click', doRestart);

      const dialogueEl = document.getElementById('er-dialogue');
      stage.querySelectorAll('.er-hotspot').forEach((btn) => {
        btn.addEventListener('click', () => {
          if (paused) return;
          const hs = hotspots.find((h) => h.id === btn.dataset.hsId);
          if (!hs) return;
          if (hs.requires_item && !inventory.has(hs.requires_item)) {
            dialogueEl.innerHTML = `<strong style="color:#FCA5A5;">🔒 Locked!</strong> ${esc(hs.locked_msg || 'Find the right tool in the room first!')}`;
            playSfx(240, 140);
            return;
          }
          if (hs.pickup && !inventory.has(hs.pickup.id)) {
            inventory.set(hs.pickup.id, hs.pickup);
            selectedItemId = hs.pickup.id;
            renderInv();
            playSfx(740, 140);
          } else {
            playSfx(520, 90);
          }
          btn.classList.add('inspected');
          dialogueEl.innerHTML = `<strong>${esc(hs.label)}:</strong> ${esc(hs.reaction)}`;
        });
      });

      document.getElementById('er-hint-btn').addEventListener('click', async () => {
        if (paused || roomSolved || hintsLeft <= 0) return;
        try {
          const res = await postJson(verifyUrl, {
            puzzle_id: item.id,
            action: 'hint',
            attempt_token: attemptToken,
          });
          if (res.ok) {
            hintsLeft = res.hints_left;
            document.getElementById('er-hints-left').textContent = String(hintsLeft);
            if (hintsLeft <= 0) document.getElementById('er-hint-btn').disabled = true;
            dialogueEl.innerHTML = `<strong style="color:var(--gold);">💡 Escape Hint:</strong> ${esc(res.hint)}`;
            playSfx(600, 100);
          }
        } catch (e) {}
      });

      const codeInput = document.getElementById('er-code-input');
      const tryUnlock = async () => {
        if (paused || roomSolved) return;
        const val = codeInput.value.trim();
        if (!val) return;
        try {
          const res = await postJson(verifyUrl, {
            puzzle_id: item.id,
            action: 'verify',
            answer: val,
            attempt_token: attemptToken,
          });
          const fb = document.getElementById('er-feedback');
          fb.hidden = false;
          if (res.is_right) {
            roomSolved = true;
            escapedRooms += 1;
            playSfx(920, 200);
            fb.className = 'ng-feedback-banner success';
            fb.innerHTML = `
              <strong>${esc(res.reaction)}</strong>
              <p>${esc(res.explanation || '')}</p>
              <button type="button" class="btn btn-gold btn-sm" id="er-next-btn">
                ${rIdx + 1 >= puzzleItems.length ? 'Leap Onto Santa’s Sleigh →' : 'Step Into Next Room →'}
              </button>
            `;
            document.getElementById('er-next-btn').addEventListener('click', () => {
              if (rIdx + 1 >= puzzleItems.length) {
                renderDone();
              } else {
                rIdx += 1;
                renderRoom();
              }
            });
          } else {
            playSfx(190, 190, 'sawtooth');
            fb.className = 'ng-feedback-banner error';
            fb.innerHTML = `<strong>🚨 BZZT!</strong><p>${esc(res.reaction)}</p>`;
          }
        } catch (e) {}
      };
      document.getElementById('er-unlock-btn').addEventListener('click', tryUnlock);
      codeInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') tryUnlock();
      });
    }

    function renderDone() {
      stage.innerHTML = `
        <div class="ng-complete-card">
          <div class="ng-intro-emoji">🛷</div>
          <h2>You Escaped Santa's Workshop!</h2>
          <p>Cleared all <strong>${escapedRooms} / ${puzzleItems.length}</strong> locked workshop stages before sleigh takeoff!</p>
          <p id="ng-submit-status" style="color:var(--gold);"></p>
          <button type="button" class="btn btn-gold btn-xl btn-glow" id="ng-claim-btn">Claim Official Score →</button>
        </div>
      `;
      document.getElementById('ng-claim-btn').addEventListener('click', () => {
        submitOfficialRun({
          correct_count: escapedRooms,
          total_count: puzzleItems.length,
          summary: `Escaped all ${escapedRooms}/${puzzleItems.length} rooms of Santa's Workshop!`,
        });
      });
    }

    renderIntroScreen(
      '🚪',
      'Escape the Christmas Room',
      'The heavy brass lock slammed behind you inside Santa’s Workshop! Search clickable objects, collect key tools into your inventory, and crack every room exit.',
      '<li>3 linked rooms: Workshop Floor, Gingerbread Pantry, and Roof Launch Pad.</li><li>Use collected tools on locked mechanisms to reveal secret digit clues.</li><li>Watch out for sleepy elves and booby-trapped cookies!</li>',
      'Enter Locked Workshop →',
      renderRoom
    );
  }

  // ========================================================================
  // GAME 15: SANTA'S IMPOSSIBLE REFLEX (impossible_reflex)
  // ========================================================================
  function initImpossibleReflex() {
    const TOTAL_ROUNDS = parseInt(gameConfig.rounds || 16, 10);
    const BASE_MS = parseInt(gameConfig.base_window_ms || 2200, 10);
    const MIN_MS = parseInt(gameConfig.min_window_ms || 950, 10);

    const SYMBOLS = [
      { id: 'tree', emoji: '🎄', name: 'TREE', keyHint: 'W / ↑ / 1', keys: ['w', 'arrowup', '1'] },
      { id: 'gift', emoji: '🎁', name: 'GIFT', keyHint: 'D / → / 2', keys: ['d', 'arrowright', '2'] },
      { id: 'bell', emoji: '🔔', name: 'BELL', keyHint: 'S / ↓ / 3', keys: ['s', 'arrowdown', '3'] },
      { id: 'star', emoji: '⭐', name: 'STAR', keyHint: 'A / ← / 4', keys: ['a', 'arrowleft', '4'] },
    ];

    let roundIdx = 0;
    let correctCount = 0;
    let streak = 0;
    let bestStreak = 0;
    let reactionSamples = [];
    let paused = false;
    let running = false;
    let roundLocked = false;
    let roundDeadlineId = null;
    let nextRoundTimerId = null;
    let currentPrompt = null;
    let roundShownAt = 0;
    let keyListenerBound = false;

    function buildRound(idx) {
      const target = SYMBOLS[Math.floor(Math.random() * SYMBOLS.length)];
      const decoy = SYMBOLS.filter((s) => s.id !== target.id)[Math.floor(Math.random() * 3)];
      const progress = idx / Math.max(1, TOTAL_ROUNDS - 1);
      const windowMs = Math.round(BASE_MS - progress * (BASE_MS - MIN_MS));

      // Progressive trap difficulty
      const modePool = idx < 4 ? ['direct'] : idx < 9 ? ['direct', 'stroop'] : ['direct', 'stroop', 'opposite', 'fakeout'];
      const mode = modePool[Math.floor(Math.random() * modePool.length)];

      if (mode === 'opposite') {
        const pairs = { tree: 'bell', bell: 'tree', gift: 'star', star: 'gift' };
        const shown = decoy;
        const oppTarget = SYMBOLS.find((s) => s.id === pairs[shown.id]);
        return {
          mode,
          ruleTag: '🔄 OPPOSITE DAY TRAP',
          banner: `PRESS THE OPPOSITE OF ${shown.emoji} ${shown.name}!`,
          sub: `(Up↔Down • Left↔Right)`,
          bigEmoji: shown.emoji,
          distractorColor: '#F59E0B',
          expectedId: oppTarget.id,
          windowMs: Math.min(2400, windowMs + 280),
        };
      }
      if (mode === 'stroop') {
        return {
          mode,
          ruleTag: '🎭 MISLEADING WORD TRAP',
          banner: `CLICK THE EMOJI SHOWN BELOW — IGNORE WORD "${decoy.name}"!`,
          sub: `Match the giant symbol, NOT the fake text!`,
          bigEmoji: target.emoji,
          fakeText: decoy.name,
          distractorColor: '#EF4444',
          expectedId: target.id,
          windowMs: Math.min(2300, windowMs + 200),
        };
      }
      if (mode === 'fakeout') {
        return {
          mode,
          ruleTag: '⚡ DO NOT BLINK',
          banner: `IGNORE ${decoy.emoji} — PRESS ${target.emoji} ${target.name} NOW!`,
          sub: `Read fast, don't mash!`,
          bigEmoji: target.emoji,
          distractorEmoji: decoy.emoji,
          distractorColor: '#A855F7',
          expectedId: target.id,
          windowMs: Math.min(2300, windowMs + 150),
        };
      }
      return {
        mode: 'direct',
        ruleTag: '⚡ PURE REFLEX',
        banner: `PRESS ${target.emoji} ${target.name}!`,
        sub: `Fast & accurate!`,
        bigEmoji: target.emoji,
        distractorColor: '#34D399',
        expectedId: target.id,
        windowMs,
      };
    }

    function renderArena() {
      running = true;
      stage.innerHTML = `
        <div class="mini-game-topbar">
          <div>
            <strong>⚡ Santa's Impossible Reflex</strong>
            <span class="mini-pill" style="margin-left:8px;">Round <strong id="rx-round">1</strong> / ${TOTAL_ROUNDS}</span>
          </div>
          <div class="mini-stat-row">
            <span class="mini-pill">Accurate: <strong id="rx-acc">0</strong></span>
            <span class="mini-pill">Streak: <strong id="rx-streak">0</strong></span>
            <span class="mini-pill">Avg: <strong id="rx-avg">--</strong></span>
            <button type="button" class="btn btn-glass btn-sm" id="rx-pause-btn">⏸ Pause</button>
            <button type="button" class="btn btn-glass btn-sm" id="rx-restart-btn">↻ Restart</button>
          </div>
        </div>

        <div class="rx-console glass-card">
          <div class="rx-timer-track"><div class="rx-timer-fill" id="rx-timer-fill" style="width:100%;"></div></div>
          <div class="rx-rule-pill" id="rx-rule-pill">GET READY...</div>
          <h3 class="rx-command" id="rx-command">Watch closely...</h3>
          <div class="rx-symbol-stage" id="rx-symbol-stage">🎅</div>
          <p class="rx-sub" id="rx-sub">Keyboard (WASD / Arrows / 1-4), Mouse, or Touch supported!</p>
        </div>

        <div class="rx-pads-grid" id="rx-pads-grid">
          ${SYMBOLS.map((s) => `
            <button type="button" class="rx-pad-btn" data-pad-id="${s.id}">
              <span class="rx-pad-emoji">${s.emoji}</span>
              <strong>${s.name}</strong>
              <small>${s.keyHint}</small>
            </button>
          `).join('')}
        </div>

        <div id="rx-feedback" class="ng-feedback-banner" hidden style="margin-top:12px;"></div>
        ${renderPausedOverlay()}
      `;

      const pauseOv = document.getElementById('ng-pause-overlay');
      const setPause = (v) => {
        paused = v;
        pauseOv.hidden = !paused;
        if (!paused && running && !roundLocked) {
          startNextRound(false);
        }
      };
      document.getElementById('rx-pause-btn').addEventListener('click', () => {
        clearTimeout(roundDeadlineId);
        clearTimeout(nextRoundTimerId);
        setPause(true);
      });
      document.getElementById('ng-resume-btn').addEventListener('click', () => setPause(false));

      const restartRun = () => {
        clearTimeout(roundDeadlineId);
        clearTimeout(nextRoundTimerId);
        roundIdx = 0;
        correctCount = 0;
        streak = 0;
        bestStreak = 0;
        reactionSamples = [];
        paused = false;
        renderArena();
      };
      document.getElementById('rx-restart-btn').addEventListener('click', restartRun);
      document.getElementById('ng-pause-restart-btn').addEventListener('click', restartRun);

      stage.querySelectorAll('.rx-pad-btn').forEach((btn) => {
        btn.addEventListener('pointerdown', (e) => {
          e.preventDefault();
          handlePadPress(btn.dataset.padId);
        });
      });

      if (!keyListenerBound) {
        keyListenerBound = true;
        window.addEventListener('keydown', (e) => {
          if (!running || paused) return;
          const k = e.key.toLowerCase();
          const match = SYMBOLS.find((s) => s.keys.includes(k));
          if (match) {
            e.preventDefault();
            handlePadPress(match.id);
          }
        });
      }

      startNextRound(true);
    }

    function startNextRound(advanceIdx) {
      if (!running || paused) return;
      clearTimeout(roundDeadlineId);
      clearTimeout(nextRoundTimerId);

      if (roundIdx >= TOTAL_ROUNDS) {
        finishReflexGame();
        return;
      }

      roundLocked = false;
      currentPrompt = buildRound(roundIdx);
      roundShownAt = performance.now();

      document.getElementById('rx-round').textContent = String(roundIdx + 1);
      const pill = document.getElementById('rx-rule-pill');
      pill.textContent = currentPrompt.ruleTag;
      pill.style.borderColor = currentPrompt.distractorColor;
      document.getElementById('rx-command').textContent = currentPrompt.banner;
      document.getElementById('rx-sub').textContent = currentPrompt.sub;

      const stageEl = document.getElementById('rx-symbol-stage');
      stageEl.innerHTML = currentPrompt.fakeText
        ? `<span class="rx-big">${currentPrompt.bigEmoji}</span> <span class="rx-decoy-word">${esc(currentPrompt.fakeText)}</span>`
        : currentPrompt.distractorEmoji
        ? `<span class="rx-decoy-small">${currentPrompt.distractorEmoji}</span> <span class="rx-big">${currentPrompt.bigEmoji}</span>`
        : `<span class="rx-big">${currentPrompt.bigEmoji}</span>`;

      const fill = document.getElementById('rx-timer-fill');
      fill.style.transition = 'none';
      fill.style.width = '100%';
      void fill.offsetWidth;
      fill.style.transition = `width ${currentPrompt.windowMs}ms linear`;
      fill.style.width = '0%';

      roundDeadlineId = setTimeout(() => {
        if (!roundLocked && !paused && running) {
          handlePadPress(null);
        }
      }, currentPrompt.windowMs);
    }

    function handlePadPress(chosenId) {
      if (!running || paused || roundLocked || !currentPrompt) return;
      roundLocked = true;
      clearTimeout(roundDeadlineId);
      const rt = Math.max(80, Math.round(performance.now() - roundShownAt));
      const fb = document.getElementById('rx-feedback');
      fb.hidden = false;

      if (chosenId && chosenId === currentPrompt.expectedId) {
        correctCount += 1;
        streak += 1;
        bestStreak = Math.max(bestStreak, streak);
        reactionSamples.push(rt);
        playSfx(820, 110);
        fb.className = 'ng-feedback-banner success';
        fb.innerHTML = `<strong>⚡ HIT! (${rt} ms)</strong> • Streak x${streak}`;
      } else {
        streak = 0;
        playSfx(180, 160, 'sawtooth');
        fb.className = 'ng-feedback-banner error';
        const expectedSym = SYMBOLS.find((s) => s.id === currentPrompt.expectedId);
        fb.innerHTML = chosenId
          ? `<strong>🤡 TRAPPED!</strong> Wrong button — needed ${expectedSym?.emoji} ${expectedSym?.name}!`
          : `<strong>⏱ TOO SLOW!</strong> Needed ${expectedSym?.emoji} ${expectedSym?.name}!`;
      }

      document.getElementById('rx-acc').textContent = String(correctCount);
      document.getElementById('rx-streak').textContent = String(streak);
      if (reactionSamples.length) {
        const avg = Math.round(reactionSamples.reduce((a, b) => a + b, 0) / reactionSamples.length);
        document.getElementById('rx-avg').textContent = `${avg} ms`;
      }

      roundIdx += 1;
      nextRoundTimerId = setTimeout(() => startNextRound(true), 680);
    }

    function finishReflexGame() {
      running = false;
      clearTimeout(roundDeadlineId);
      clearTimeout(nextRoundTimerId);
      const accuracyPct = Math.round((correctCount / TOTAL_ROUNDS) * 100);
      const avgRx = reactionSamples.length
        ? Math.round(reactionSamples.reduce((a, b) => a + b, 0) / reactionSamples.length)
        : 2000;

      stage.innerHTML = `
        <div class="ng-complete-card">
          <div class="ng-intro-emoji">⚡</div>
          <h2>Reflex Gauntlet Complete!</h2>
          <div class="rx-final-stats">
            <div><span>ACCURACY</span><strong>${accuracyPct}% (${correctCount}/${TOTAL_ROUNDS})</strong></div>
            <div><span>AVG REACTION</span><strong>${avgRx} ms</strong></div>
            <div><span>BEST STREAK</span><strong>x${bestStreak}</strong></div>
          </div>
          <p id="ng-submit-status" style="color:var(--gold);"></p>
          <div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap;margin-top:14px;">
            <button type="button" class="btn btn-gold btn-xl btn-glow" id="ng-claim-btn">Submit Official Score →</button>
            <button type="button" class="btn btn-glass" id="rx-again-btn">↻ Retry Before Submitting</button>
          </div>
        </div>
      `;

      document.getElementById('rx-again-btn').addEventListener('click', () => {
        roundIdx = 0;
        correctCount = 0;
        streak = 0;
        bestStreak = 0;
        reactionSamples = [];
        renderArena();
      });

      document.getElementById('ng-claim-btn').addEventListener('click', () => {
        submitOfficialRun({
          rounds_total: TOTAL_ROUNDS,
          rounds_correct: correctCount,
          avg_reaction_ms: avgRx,
          best_streak: bestStreak,
          correct_count: correctCount,
          total_count: TOTAL_ROUNDS,
          summary: `Reflex Arcade: ${accuracyPct}% accuracy, ${avgRx}ms avg reaction, streak x${bestStreak}.`,
        });
      });
    }

    renderIntroScreen(
      '⚡',
      "Santa's Impossible Reflex",
      'Speed without attention gets you roasted! React fast to shifting symbols, Opposite-Day reversals, and Stroop decoy text across 16 escalating rounds.',
      '<li>4 controls: 🎄 (W/↑/1), 🎁 (D/→/2), 🔔 (S/↓/3), ⭐ (A/←/4) or Touch/Click.</li><li>Opposite-Day reverses Up↔Down and Left↔Right — read EVERY prompt!</li><li>Random mashing destroys streaks; precision + speed wins 100 XP!</li>',
      'Start 16-Round Reflex Test →',
      renderArena
    );
  }

  if (gameType === 'detective') initDetectiveGame();
  else if (gameType === 'trick_quiz') initTrickQuizGame();
  else if (gameType === 'secret_code') initSecretCodeGame();
  else if (gameType === 'escape_room') initEscapeRoomGame();
  else if (gameType === 'impossible_reflex') initImpossibleReflex();
})();
