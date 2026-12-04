"""Christmas Challenge 2026 — Flask + Flask-Login + SQLite Application."""

import hashlib
import json
import os
import random
import secrets
from datetime import timedelta
from urllib.parse import urlparse

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import (
    LoginManager,
    UserMixin,
    current_user,
    login_required,
    login_user,
    logout_user,
)

from werkzeug.middleware.proxy_fix import ProxyFix

from admin_routes import admin_bp
from challenge_data import AVATARS
from database import (
    AVATAR_MAP,
    compute_arcade_telemetry_score,
    compute_minigame_score,
    compute_quiz_score,
    ensure_db_initialized,
    format_ist,
    get_competition_settings,
    get_connection,
    get_daily_schedule_for_players,
    get_database_url,
    get_db_backend_name,
    get_game_availability,
    get_leaderboard_rows,
    get_live_games,
    get_official_competition_totals,
    get_or_create_attempt_session,
    get_user_rank_and_stats,
    hash_password,
    init_db,
    is_postgres_mode,
    is_vercel_env,
    ist_now_iso,
    log_activity,
    verify_password,
)

app = Flask(__name__)
_is_render = bool(os.environ.get("RENDER") or os.environ.get("RENDER_EXTERNAL_URL"))
is_https = (os.environ.get("FLASK_HTTPS", "0") == "1") or is_vercel_env() or _is_render
if is_vercel_env() or _is_render or os.environ.get("BEHIND_PROXY") == "1":
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
_env_secret = os.environ.get("CHRISTMAS_SECRET_KEY") or os.environ.get("SECRET_KEY")
if not _env_secret:
    _env_secret = hashlib.sha256((get_database_url() or "xmas2026-local-dev").encode("utf-8")).hexdigest()
app.config["SECRET_KEY"] = _env_secret
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = is_https

app.config["REMEMBER_COOKIE_NAME"] = "xmas_remember_token"
app.config["REMEMBER_COOKIE_DURATION"] = timedelta(days=30)
app.config["REMEMBER_COOKIE_HTTPONLY"] = True
app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"
app.config["REMEMBER_COOKIE_SECURE"] = is_https
app.config["REMEMBER_COOKIE_REFRESH_EACH_REQUEST"] = False

app.register_blueprint(admin_bp)
app.jinja_env.filters["ist"] = format_ist

# On Vercel serverless, NEVER fail on module import; initialize lazily per worker on first request.
if not is_vercel_env():
    ensure_db_initialized()


class PlayerUser(UserMixin):
    """Flask-Login user model backed by SQLite users table (separate from admin_users)."""

    def __init__(self, row: dict):
        self.id = int(row["id"])
        self.username = row["username"]
        self.display_name = row["display_name"]
        self.email = row.get("email", "")
        self.avatar_id = row.get("avatar_id") or AVATARS[0]["id"]
        self.avatar = AVATAR_MAP.get(self.avatar_id, AVATARS[0])
        self.is_blocked = bool(row.get("is_blocked", 0))
        self.is_admin = bool(row.get("is_admin", 0))

    @property
    def is_active(self) -> bool:
        return not self.is_blocked

    def get_id(self) -> str:
        return str(self.id)


login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Please sign in or join the challenge to continue."
login_manager.login_message_category = "info"
login_manager.session_protection = "basic"


@login_manager.user_loader
def load_user(user_id: str):
    if not user_id or not str(user_id).isdigit():
        return None
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE id = ?", (int(user_id),)).fetchone()
    if not row or row["is_blocked"]:
        return None
    return PlayerUser(dict(row))


@login_manager.unauthorized_handler
def handle_unauthorized():
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "error": "Authentication required"}), 401
    flash("Please sign in to access your player dashboard and challenges.", "info")
    return redirect(url_for("login", next=request.path))


def get_db():
    if "db" not in g:
        g.db = get_connection()
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def ensure_csrf_token() -> str:
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(24)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> bool:
    expected = session.get("_csrf_token")
    if not expected:
        return False
    submitted = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
    return bool(submitted and secrets.compare_digest(expected, submitted))


def _is_safe_next_url(target: str) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc:
        return False
    if not target.startswith("/") or target.startswith("//"):
        return False
    if target.startswith(("/admin", "/login", "/logout")):
        return False
    return True


@app.before_request
def track_authenticated_player():
    g.user_stats = None
    if request.path.startswith("/static") or request.path == "/api/health":
        return
    try:
        ensure_db_initialized()
    except Exception as exc:
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Database initialization pending or misconfigured."}), 503
        return (
            f"<h1>Database Setup Required</h1><p>{exc}</p>"
            "<p>Check your <code>DATABASE_URL</code> environment variable on Vercel and visit <code>/api/health</code>.</p>",
            503,
        )
    if request.path.startswith("/admin"):
        return
    if current_user.is_authenticated:
        if current_user.is_blocked:
            logout_user()
            session.pop("user_id", None)
            flash("Your account has been suspended by the administrator.", "error")
            return
        db = get_db()
        db.execute(
            "UPDATE users SET last_active_at = ? WHERE id = ?",
            (ist_now_iso(), current_user.id),
        )
        db.commit()


@app.after_request
def set_auth_cache_headers(response):
    """Prevent stale cached auth/protected pages on browser Back/Forward navigation."""
    if request.path in ("/login", "/register", "/dashboard") or request.path.startswith("/challenges/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


@app.context_processor
def inject_globals():
    db = get_db()
    settings = get_competition_settings(db)
    totals = get_official_competition_totals(db)
    user_rank = None
    user_xp = 0
    user_completed = 0
    if current_user.is_authenticated and not request.path.startswith("/admin"):
        stats = get_user_rank_and_stats(db, current_user.id)
        g.user_stats = stats
        user_rank = stats["rank"]
        user_xp = stats["total_points"]
        user_completed = stats["completed_count"]
    return {
        "user_rank": user_rank,
        "user_xp": user_xp,
        "user_completed": user_completed,
        "official_goal_count": totals["official_count"],
        "official_max_xp": totals["official_max_xp"],
        "competition": settings,
        "csrf_token": ensure_csrf_token(),
        "avatars": AVATARS,
    }


@app.route("/")
def home():
    db = get_db()
    challenges = get_live_games(db)
    uid = current_user.id if current_user.is_authenticated else None
    daily_schedule = get_daily_schedule_for_players(db, uid)
    completed_map = {}
    if current_user.is_authenticated:
        stats = g.user_stats or get_user_rank_and_stats(db, current_user.id)
        completed_map = stats["attempt_by_challenge"]
    for ch in challenges:
        ch["attempt"] = completed_map.get(ch["id"])

    leaderboard_rows = get_leaderboard_rows(db, include_blocked=False)
    top_three = leaderboard_rows[:3]
    leader = leaderboard_rows[0] if leaderboard_rows else None
    total_players = db.execute("SELECT COUNT(*) AS cnt FROM users WHERE is_blocked = 0").fetchone()["cnt"]
    total_attempts = db.execute("SELECT COUNT(*) AS cnt FROM game_attempts").fetchone()["cnt"]

    return render_template(
        "home.html",
        challenges=challenges,
        daily_schedule=daily_schedule,
        top_three=top_three,
        leaderboard_preview=leaderboard_rows[:5],
        leader=leader,
        total_players=total_players,
        total_attempts=total_attempts,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    db = get_db()
    settings = get_competition_settings(db)
    require_invite = bool(settings.get("require_invite_code"))

    if request.method == "POST":
        if not validate_csrf():
            flash("Session expired. Please submit the form again.", "error")
            return redirect(url_for("register"))

        username = request.form.get("username", "").strip().lower()
        display_name = request.form.get("display_name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        invite_code = request.form.get("invitation_code", "").strip().upper()
        avatar_id = request.form.get("avatar_id", "crown-elf")
        if avatar_id not in AVATAR_MAP:
            avatar_id = AVATARS[0]["id"]

        errors = []
        if len(username) < 3 or not username.replace("_", "").isalnum():
            errors.append("Username must be at least 3 alphanumeric/underscore characters.")
        if not display_name or len(display_name) < 2:
            errors.append("Please enter your player display name.")
        if len(password) < 4:
            errors.append("Password must be at least 4 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")

        invite_row = None
        if require_invite and not invite_code:
            errors.append("An invitation code is currently required to register.")
        elif invite_code:
            invite_row = db.execute(
                "SELECT * FROM invitation_codes WHERE code = ? AND is_active = 1", (invite_code,)
            ).fetchone()
            if not invite_row:
                errors.append("Invalid or inactive invitation code.")
            elif invite_row["max_uses"] > 0 and invite_row["used_count"] >= invite_row["max_uses"]:
                errors.append("That invitation code has reached its usage limit.")

        if not errors:
            existing = db.execute("SELECT id FROM users WHERE LOWER(username) = ?", (username,)).fetchone()
            if existing:
                errors.append("That username is already taken. Try another festive handle!")

        if errors:
            for err in errors:
                flash(err, "error")
            return render_template(
                "register.html",
                form_username=username,
                form_display_name=display_name,
                form_email=email,
                form_invite=invite_code,
                selected_avatar=avatar_id,
                require_invite=require_invite,
            )

        now = ist_now_iso()
        cur = db.execute(
            """
            INSERT INTO users (username, display_name, email, password_hash, avatar_id, is_admin, last_login_at, last_active_at, invitation_code, created_at)
            VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?, ?)
            """,
            (username, display_name, email, hash_password(password), avatar_id, now, now, invite_code, now),
        )
        new_user_id = cur.lastrowid
        if invite_row:
            db.execute(
                "UPDATE invitation_codes SET used_count = used_count + 1 WHERE id = ?",
                (invite_row["id"],),
            )
        log_activity(
            db,
            new_user_id,
            username,
            "register",
            details=f"Registered as {display_name}" + (f" (invite: {invite_code})" if invite_code else ""),
            ip_address=request.remote_addr or "",
        )
        db.commit()

        user_row = dict(db.execute("SELECT * FROM users WHERE id = ?", (new_user_id,)).fetchone())
        session.permanent = True
        login_user(PlayerUser(user_row), remember=True, duration=timedelta(days=30))
        flash(f"Welcome to Christmas Challenge 2026, {display_name}! Your sleigh is ready.", "success")
        return redirect(url_for("dashboard"))

    return render_template("register.html", selected_avatar="crown-elf", require_invite=require_invite)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    next_url = request.args.get("next") or request.form.get("next") or ""
    if request.method == "POST":
        if not validate_csrf():
            flash("Session expired. Please try logging in again.", "error")
            return redirect(url_for("login"))

        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        remember = request.form.get("remember_me") in ("1", "on", "true", "yes")

        db = get_db()
        user_row = db.execute("SELECT * FROM users WHERE LOWER(username) = ?", (username,)).fetchone()
        if not user_row or not verify_password(user_row["password_hash"], password):
            flash("Invalid username or password. Please check and try again.", "error")
            return render_template(
                "login.html",
                form_username=username,
                next_url=next_url,
                remember_checked=remember,
            ), 401

        if user_row["is_blocked"]:
            flash("This account has been suspended by the administrator.", "error")
            return render_template(
                "login.html",
                form_username=username,
                next_url=next_url,
                remember_checked=remember,
            ), 403

        now = ist_now_iso()
        db.execute(
            "UPDATE users SET last_login_at = ?, last_active_at = ? WHERE id = ?",
            (now, now, user_row["id"]),
        )
        log_activity(
            db,
            user_row["id"],
            user_row["username"],
            "login",
            details=f"Player logged in (remember={'yes' if remember else 'no'})",
            ip_address=request.remote_addr or "",
        )
        db.commit()

        player = PlayerUser(dict(user_row))
        session.permanent = remember
        login_user(player, remember=remember, duration=timedelta(days=30))
        session.pop("user_id", None)

        flash(f"Welcome back, {player.display_name}!", "success")
        if _is_safe_next_url(next_url):
            return redirect(next_url)
        return redirect(url_for("dashboard"))

    return render_template("login.html", next_url=next_url, remember_checked=True)


@app.route("/logout", methods=["POST"])
def logout():
    if not validate_csrf():
        flash("Session verification failed. Please click Logout again.", "error")
        return redirect(url_for("home"))

    if current_user.is_authenticated:
        db = get_db()
        log_activity(
            db,
            current_user.id,
            current_user.username,
            "logout",
            details="Player logged out",
            ip_address=request.remote_addr or "",
        )
        db.commit()

    logout_user()
    session.pop("user_id", None)
    session.permanent = False
    flash("You have successfully logged out!", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    stats = get_user_rank_and_stats(db, current_user.id)
    challenges = get_live_games(db, user_id=current_user.id)
    for ch in challenges:
        ch["attempt"] = stats["attempt_by_challenge"].get(ch["id"])
    daily_schedule = get_daily_schedule_for_players(db, current_user.id)

    return render_template(
        "dashboard.html",
        stats=stats,
        challenges=challenges,
        daily_schedule=daily_schedule,
    )


@app.route("/dashboard/avatar", methods=["POST"])
@login_required
def update_avatar():
    if not validate_csrf():
        return jsonify({"ok": False, "error": "Invalid CSRF token"}), 403
    data = request.get_json(silent=True) or request.form
    avatar_id = data.get("avatar_id", "")
    if avatar_id not in AVATAR_MAP:
        return jsonify({"ok": False, "error": "Unknown avatar"}), 400
    db = get_db()
    db.execute("UPDATE users SET avatar_id = ? WHERE id = ?", (avatar_id, current_user.id))
    db.commit()
    if request.is_json:
        return jsonify({"ok": True, "avatar": AVATAR_MAP[avatar_id]})
    flash("Festive avatar updated!", "success")
    return redirect(url_for("dashboard"))


@app.route("/challenges")
def challenge_list():
    db = get_db()
    uid = current_user.id if current_user.is_authenticated else None
    challenges = get_live_games(db, user_id=uid)
    daily_schedule = get_daily_schedule_for_players(db, uid)
    attempt_map = {}
    if current_user.is_authenticated:
        stats = g.user_stats or get_user_rank_and_stats(db, current_user.id)
        attempt_map = stats["attempt_by_challenge"]
    for ch in challenges:
        ch["attempt"] = attempt_map.get(ch["id"])
    return render_template(
        "challenges/list.html",
        challenges=challenges,
        daily_schedule=daily_schedule,
    )


def _finalize_attempt(
    db,
    user: PlayerUser,
    challenge: dict,
    attempt_row: dict,
    points_earned: int,
    speed_bonus: int,
    correct_count: int,
    wrong_count: int,
    duration_seconds: int,
    ip_address: str,
    distance_travelled: int = 0,
    gifts_collected: int = 0,
    coins_collected: int = 0,
    level_reached: int = 1,
    force_suspicious: bool = False,
) -> tuple[bool, int]:
    """Complete a game_attempts row, update official scores/attempts, and log activity."""
    now = ist_now_iso()
    is_suspicious = 1 if (force_suspicious or (duration_seconds > 0 and duration_seconds < 3 and points_earned >= 80)) else 0
    review_note = "Flagged by server anti-cheat validation" if is_suspicious else ""

    db.execute(
        """
        UPDATE game_attempts
        SET completed_at = ?, status = 'completed', score_obtained = ?,
            correct_answers = ?, wrong_answers = ?, speed_bonus = ?,
            time_spent_seconds = ?, distance_travelled = ?, gifts_collected = ?,
            coins_collected = ?, level_reached = ?, is_suspicious = ?, review_note = ?
        WHERE id = ?
        """,
        (
            now,
            points_earned,
            correct_count,
            wrong_count,
            speed_bonus,
            duration_seconds,
            distance_travelled,
            gifts_collected,
            coins_collected,
            level_reached,
            is_suspicious,
            review_note,
            attempt_row["id"],
        ),
    )

    existing_score = db.execute(
        "SELECT * FROM scores WHERE user_id = ? AND game_id = ?",
        (user.id, challenge["id"]),
    ).fetchone()
    is_practice = existing_score is not None

    if not is_practice:
        db.execute(
            """
            INSERT INTO scores (user_id, game_id, points, best_attempt_id, completion_time_seconds, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user.id, challenge["id"], points_earned, attempt_row["id"], duration_seconds, now),
        )
        db.execute(
            """
            INSERT OR IGNORE INTO attempts (user_id, challenge_id, points_earned, correct_count, total_count, duration_seconds, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user.id, challenge["id"], points_earned, correct_count, correct_count + wrong_count, duration_seconds, now),
        )
        official_points = points_earned
    else:
        official_points = existing_score["points"]

    log_activity(
        db,
        user.id,
        user.username,
        "complete_challenge",
        challenge["id"],
        challenge["title"],
        f"Attempt #{attempt_row['attempt_number']} completed in {duration_seconds}s"
        + (f" ({distance_travelled}m, {gifts_collected} gifts)" if distance_travelled or gifts_collected else ""),
        ip_address,
    )
    log_activity(
        db,
        user.id,
        user.username,
        "submit_score",
        challenge["id"],
        challenge["title"],
        f"Scored {points_earned}/{challenge['max_points']} XP (bonus +{speed_bonus})"
        + (" [Bonus Game]" if not challenge.get("is_official", 1) else "")
        + (" [Practice Run]" if is_practice else ""),
        ip_address,
    )

    if not is_practice and challenge.get("is_official", 1):
        totals = get_official_competition_totals(db)
        goal_count = max(1, totals["official_count"])
        completed_games = db.execute(
            """
            SELECT COUNT(DISTINCT s.game_id) AS c
            FROM scores s JOIN games g ON g.id = s.game_id
            WHERE s.user_id = ? AND g.is_official = 1
            """,
            (user.id,),
        ).fetchone()["c"]
        if completed_games >= goal_count:
            already_logged = db.execute(
                "SELECT 1 FROM player_activity WHERE user_id = ? AND event_type = 'complete_all_15'",
                (user.id,),
            ).fetchone()
            if not already_logged:
                log_activity(
                    db,
                    user.id,
                    user.username,
                    "complete_all_15",
                    details=f"Conquered all {goal_count} official Christmas Challenge 2026 events!",
                    ip_address=ip_address,
                )

    db.commit()
    return is_practice, official_points


@app.route("/challenges/<slug>", methods=["GET", "POST"])
@login_required
def play_challenge(slug):
    db = get_db()
    row = db.execute("SELECT * FROM games WHERE slug = ?", (slug,)).fetchone()
    if not row:
        abort(404)
    challenge = dict(row)

    avail = get_game_availability(db, challenge, user_id=current_user.id)
    if not avail["is_playable"]:
        safe_title = "Hidden Challenge" if avail["is_hidden_status"] else challenge["title"]
        return (
            render_template(
                "challenges/unavailable.html",
                availability=avail,
                challenge_title=safe_title,
            ),
            403,
        )

    existing_score = db.execute(
        "SELECT *, points AS points_earned FROM scores WHERE user_id = ? AND game_id = ?",
        (current_user.id, challenge["id"]),
    ).fetchone()
    existing_attempt = dict(existing_score) if existing_score else None

    questions = [
        dict(q)
        for q in db.execute(
            "SELECT * FROM questions WHERE challenge_id = ? ORDER BY id ASC",
            (challenge["id"],),
        ).fetchall()
    ]

    if request.method == "POST":
        if not validate_csrf():
            flash("Session expired. Please submit your answers again.", "error")
            return redirect(url_for("play_challenge", slug=slug))

        if challenge["game_type"] not in ("quiz", "riddles"):
            abort(400)

        submitted_token = request.form.get("attempt_token", "").strip()
        attempt_row = None
        if submitted_token:
            attempt_row = db.execute(
                "SELECT * FROM game_attempts WHERE attempt_token = ? AND user_id = ? AND game_id = ?",
                (submitted_token, current_user.id, challenge["id"]),
            ).fetchone()
        if attempt_row and attempt_row["status"] == "completed":
            flash("This attempt was already submitted.", "info")
            return redirect(url_for("challenge_result", slug=slug))
        if not attempt_row:
            attempt_row = get_or_create_attempt_session(
                db, current_user.id, challenge, request.remote_addr or ""
            )
        else:
            attempt_row = dict(attempt_row)

        total_q = len(questions)
        correct = 0
        review = []
        for q in questions:
            chosen = request.form.get(f"q_{q['id']}", "")
            is_right = chosen == q["correct_option"]
            if is_right:
                correct += 1
            review.append(
                {
                    "prompt": q["prompt"],
                    "chosen": chosen,
                    "correct": q["correct_option"],
                    "is_right": is_right,
                    "explanation": q["explanation"],
                }
            )

        wrong = max(0, total_q - correct)
        duration_seconds = max(1, int(request.form.get("duration_seconds", 0) or 0))
        points_earned, speed_bonus = compute_quiz_score(
            correct, total_q, duration_seconds, challenge["max_points"]
        )

        is_practice, _ = _finalize_attempt(
            db,
            current_user,
            challenge,
            attempt_row,
            points_earned,
            speed_bonus,
            correct,
            wrong,
            duration_seconds,
            request.remote_addr or "",
        )

        session["last_review"] = {
            "slug": slug,
            "points_earned": points_earned,
            "speed_bonus": speed_bonus,
            "correct": correct,
            "total": total_q,
            "is_practice": is_practice,
            "review": [
                {
                    "prompt": item["prompt"][:90],
                    "chosen": item["chosen"],
                    "correct": item["correct"],
                    "is_right": item["is_right"],
                    "explanation": (item["explanation"] or "")[:110],
                }
                for item in review
            ],
        }
        return redirect(url_for("challenge_result", slug=slug, celebrate=1))

    attempt_session = get_or_create_attempt_session(
        db, current_user.id, challenge, request.remote_addr or ""
    )
    try:
        game_config = json.loads(challenge.get("config_json") or "{}")
    except Exception:
        game_config = {}

    cinema_items = []
    if challenge["game_type"].startswith("cinema_"):
        raw_cq = [
            dict(cq)
            for cq in db.execute(
                "SELECT * FROM cinema_questions WHERE game_id = ? AND is_active = 1",
                (challenge["id"],),
            ).fetchall()
        ]
        random.shuffle(raw_cq)
        for cq in raw_cq:
            cinema_items.append(
                {
                    "id": cq["id"],
                    "mode": cq["mode"],
                    "title_hint": cq["title_hint"],
                    "prompt": cq["prompt"],
                    "media_url": cq["media_url"],
                    "media_type": cq["media_type"],
                    "fallback_badge": cq["fallback_badge"],
                    "fallback_tagline": cq["fallback_tagline"],
                    "options": {
                        "A": cq["option_a"],
                        "B": cq["option_b"],
                        "C": cq["option_c"],
                        "D": cq["option_d"],
                    },
                }
            )

    puzzle_items = []
    if challenge["game_type"] in ("detective", "trick_quiz", "secret_code", "escape_room"):
        raw_pz = [
            dict(pz)
            for pz in db.execute(
                "SELECT * FROM game_puzzles WHERE game_id = ? AND is_active = 1 ORDER BY sort_order ASC, id ASC",
                (challenge["id"],),
            ).fetchall()
        ]
        selected_pz = []
        if challenge["game_type"] == "detective":
            hard_pool = [p for p in raw_pz if p["difficulty"].lower() == "hard"]
            vhard_pool = [p for p in raw_pz if p["difficulty"].lower() != "hard"]
            if hard_pool:
                selected_pz.append(random.choice(hard_pool))
            if vhard_pool:
                selected_pz.append(random.choice(vhard_pool))
            if len(selected_pz) < min(int(game_config.get("cases_per_run", 2) or 2), len(raw_pz)):
                extras = [p for p in raw_pz if p not in selected_pz]
                random.shuffle(extras)
                selected_pz.extend(extras[: max(0, int(game_config.get("cases_per_run", 2) or 2) - len(selected_pz))])
        elif challenge["game_type"] == "trick_quiz":
            limit_q = int(game_config.get("questions_per_run", 8) or 8)
            med = [p for p in raw_pz if p["difficulty"] == "Medium"]
            hrd = [p for p in raw_pz if p["difficulty"] == "Hard"]
            vhrd = [p for p in raw_pz if p["difficulty"] not in ("Medium", "Hard")]
            for bucket in (med, hrd, vhrd):
                random.shuffle(bucket)
            ordered = med + hrd + vhrd
            selected_pz = ordered[: min(limit_q, len(ordered))]
        elif challenge["game_type"] == "secret_code":
            by_stage = {}
            for p in raw_pz:
                try:
                    pl = json.loads(p["payload_json"])
                    st_num = int(pl.get("stage", p["sort_order"]))
                except Exception:
                    st_num = p["sort_order"]
                by_stage.setdefault(st_num, []).append(p)
            for st_num in sorted(by_stage.keys()):
                selected_pz.append(random.choice(by_stage[st_num]))
        else:
            selected_pz = raw_pz

        for pz in selected_pz:
            try:
                pl_obj = json.loads(pz["payload_json"])
            except Exception:
                pl_obj = {}
            # Never expose solution_json or answers to player frontend!
            pl_safe = {k: v for k, v in pl_obj.items() if k not in ("hint",)}
            puzzle_items.append(
                {
                    "id": pz["id"],
                    "sort_order": pz["sort_order"],
                    "title": pz["title"],
                    "difficulty": pz["difficulty"],
                    "prompt": pz["prompt"],
                    "payload": pl_safe,
                }
            )
        session["active_puzzle_run"] = {
            "token": attempt_session["attempt_token"],
            "slug": slug,
            "expected_ids": [p["id"] for p in puzzle_items],
            "solved": {},
            "mistakes": 0,
            "hints": 0,
        }

    return render_template(
        "challenges/play.html",
        challenge=challenge,
        questions=questions,
        existing_attempt=existing_attempt,
        attempt_token=attempt_session["attempt_token"],
        game_config_json=json.dumps(game_config),
        cinema_questions_json=json.dumps(cinema_items),
        puzzle_items_json=json.dumps(puzzle_items),
    )


@app.route("/api/game/<slug>/verify", methods=["POST"])
@login_required
def verify_puzzle_step(slug):
    """Server-side authoritative verification & hint handler for Games 11-14."""
    if not validate_csrf():
        return jsonify({"ok": False, "error": "Invalid CSRF token"}), 403
    db = get_db()
    row = db.execute("SELECT * FROM games WHERE slug = ?", (slug,)).fetchone()
    if not row:
        return jsonify({"ok": False, "error": "Game not found"}), 404
    challenge = dict(row)
    avail = get_game_availability(db, challenge, user_id=current_user.id)
    if not avail["is_playable"]:
        return jsonify({"ok": False, "error": avail["reason"], "status": avail["status"]}), 403

    payload = request.get_json(silent=True) or {}
    token = str(payload.get("attempt_token", "")).strip()
    puzzle_id = int(payload.get("puzzle_id", 0) or 0)
    action = str(payload.get("action", "verify")).strip().lower()
    answer = str(payload.get("answer", "")).strip()

    pz = db.execute(
        "SELECT * FROM game_puzzles WHERE id = ? AND game_id = ? AND is_active = 1",
        (puzzle_id, challenge["id"]),
    ).fetchone()
    if not pz:
        return jsonify({"ok": False, "error": "Puzzle item not found"}), 404

    try:
        pz_payload = json.loads(pz["payload_json"])
        pz_solution = json.loads(pz["solution_json"])
        cfg = json.loads(challenge.get("config_json") or "{}")
    except Exception:
        pz_payload, pz_solution, cfg = {}, {}, {}

    run_state = session.get("active_puzzle_run")
    if not isinstance(run_state, dict) or run_state.get("token") != token or run_state.get("slug") != slug:
        run_state = {"token": token, "slug": slug, "expected_ids": [puzzle_id], "solved": {}, "mistakes": 0, "hints": 0}

    if action == "hint":
        max_hints = int(cfg.get("max_hints", 3) or 3)
        if int(run_state.get("hints", 0)) >= max_hints:
            return jsonify({"ok": False, "error": "No hints remaining for this run!", "hints_left": 0}), 400
        run_state["hints"] = int(run_state.get("hints", 0)) + 1
        session["active_puzzle_run"] = run_state
        return jsonify(
            {
                "ok": True,
                "hint": pz_payload.get("hint") or "Inspect every clue carefully and watch out for traps!",
                "hints_left": max(0, max_hints - run_state["hints"]),
            }
        )

    expected = str(pz_solution.get("answer", "")).strip().upper()
    submitted_norm = answer.strip().upper()
    is_right = bool(submitted_norm and submitted_norm == expected)
    solved_map = run_state.setdefault("solved", {})

    if challenge["game_type"] == "detective":
        if is_right:
            solved_map[str(puzzle_id)] = 1
            session["active_puzzle_run"] = run_state
            return jsonify(
                {
                    "ok": True,
                    "is_right": True,
                    "reaction": pz_solution.get("confession") or "Case cracked!",
                    "explanation": pz["explanation"],
                }
            )
        run_state["mistakes"] = int(run_state.get("mistakes", 0)) + 1
        session["active_puzzle_run"] = run_state
        roast = (pz_payload.get("wrong_reactions") or {}).get(
            answer.lower(), "Wrong suspect! Check the physical clues and alibi contradictions carefully."
        )
        return jsonify({"ok": True, "is_right": False, "reaction": roast})

    if challenge["game_type"] == "trick_quiz":
        # One shot per question! Record 1 if right else 0
        if str(puzzle_id) not in solved_map:
            solved_map[str(puzzle_id)] = 1 if is_right else 0
            if not is_right:
                run_state["mistakes"] = int(run_state.get("mistakes", 0)) + 1
        session["active_puzzle_run"] = run_state
        roasts = pz_payload.get("wrong_roasts") or {}
        if is_right:
            msg = "Brain NOT fooled! Lightning sharp logic!"
        elif not submitted_norm:
            msg = "⏱ Time's up! Your brain froze faster than an icicle!"
        else:
            msg = roasts.get(submitted_norm, "Trapped!! Your brain walked straight into that one!")
        return jsonify(
            {
                "ok": True,
                "is_right": is_right,
                "correct_option": expected,
                "reaction": msg,
                "explanation": pz["explanation"],
            }
        )

    # secret_code or escape_room
    if is_right:
        solved_map[str(puzzle_id)] = 1
        session["active_puzzle_run"] = run_state
        return jsonify(
            {
                "ok": True,
                "is_right": True,
                "reaction": "🔓 Vault mechanism unlocked!",
                "explanation": pz["explanation"],
            }
        )
    run_state["mistakes"] = int(run_state.get("mistakes", 0)) + 1
    session["active_puzzle_run"] = run_state
    return jsonify(
        {
            "ok": True,
            "is_right": False,
            "reaction": "Alarm beep! Incorrect code — double-check the clues or pattern rules!",
        }
    )


@app.route("/api/cinema/<slug>/answer", methods=["POST"])
@login_required
def cinema_answer_step(slug):
    """Server-side validation of one Malayalam Cinema question without leaking answers upfront."""
    if not validate_csrf():
        return jsonify({"ok": False, "error": "Invalid CSRF token"}), 403
    db = get_db()
    row = db.execute("SELECT * FROM games WHERE slug = ?", (slug,)).fetchone()
    if not row:
        return jsonify({"ok": False, "error": "Game not found"}), 404
    challenge = dict(row)
    avail = get_game_availability(db, challenge, user_id=current_user.id)
    if not avail["is_playable"]:
        return jsonify({"ok": False, "error": avail["reason"], "status": avail["status"]}), 403

    payload = request.get_json(silent=True) or {}
    qid = int(payload.get("question_id", 0) or 0)
    choice = str(payload.get("choice", "")).strip().upper()
    elapsed_ms = max(0, int(payload.get("elapsed_ms", 10000) or 10000))
    token = str(payload.get("attempt_token", "")).strip()

    q = db.execute(
        "SELECT * FROM cinema_questions WHERE id = ? AND game_id = ? AND is_active = 1",
        (qid, challenge["id"]),
    ).fetchone()
    if not q:
        return jsonify({"ok": False, "error": "Question not found"}), 404

    is_right = choice == q["correct_option"]
    if challenge["game_type"] == "cinema_blur":
        if not is_right:
            q_pts = 0
        elif elapsed_ms <= 5000:
            q_pts = 20
        elif elapsed_ms <= 10000:
            q_pts = 16
        elif elapsed_ms <= 15000:
            q_pts = 13
        else:
            q_pts = 10
    else:
        q_pts = 10 if is_right else 0

    active_run = session.get("active_cinema_run")
    if not isinstance(active_run, dict) or active_run.get("token") != token:
        active_run = {"token": token, "answers": {}}
    active_run["answers"][str(qid)] = {"is_right": is_right, "pts": q_pts}
    session["active_cinema_run"] = active_run

    return jsonify(
        {
            "ok": True,
            "is_right": is_right,
            "correct_option": q["correct_option"],
            "correct_text": q[f"option_{q['correct_option'].lower()}"],
            "explanation": q["explanation"],
            "points_awarded": q_pts,
        }
    )


@app.route("/api/challenges/<slug>/submit", methods=["POST"])
@login_required
def submit_mini_game(slug):
    if not validate_csrf():
        return jsonify({"ok": False, "error": "Invalid CSRF token"}), 403

    db = get_db()
    row = db.execute("SELECT * FROM games WHERE slug = ?", (slug,)).fetchone()
    if not row:
        return jsonify({"ok": False, "error": "Challenge not found"}), 404
    challenge = dict(row)
    avail = get_game_availability(db, challenge, user_id=current_user.id)
    if not avail["is_playable"]:
        return jsonify({"ok": False, "error": avail["reason"], "status": avail["status"]}), 403

    payload = request.get_json(silent=True) or {}
    try:
        duration_seconds = max(1, int(payload.get("duration_seconds", 1)))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid duration"}), 400

    submitted_token = str(payload.get("attempt_token", "")).strip()
    attempt_row = None
    if submitted_token:
        attempt_row = db.execute(
            "SELECT * FROM game_attempts WHERE attempt_token = ? AND user_id = ? AND game_id = ?",
            (submitted_token, current_user.id, challenge["id"]),
        ).fetchone()
    if attempt_row and attempt_row["status"] == "completed":
        return jsonify({"ok": False, "error": "Duplicate submission blocked: this attempt was already scored."}), 409
    if not attempt_row:
        attempt_row = get_or_create_attempt_session(
            db, current_user.id, challenge, request.remote_addr or ""
        )
    else:
        attempt_row = dict(attempt_row)

    try:
        cfg = json.loads(challenge.get("config_json") or "{}")
    except Exception:
        cfg = {}

    distance_travelled = 0
    gifts_collected = 0
    coins_collected = 0
    level_reached = 1
    force_suspicious = False

    if challenge["game_type"] in ("hill_rider", "santa_jump", "gift_breaker", "impossible_reflex"):
        points_earned, speed_bonus, distance_travelled, gifts_collected, level_reached, force_suspicious = (
            compute_arcade_telemetry_score(
                challenge["game_type"], payload, duration_seconds, cfg, challenge["max_points"]
            )
        )
        coins_collected = max(0, int(payload.get("coins_collected", 0) or 0))
        correct_count = gifts_collected or max(1, int(payload.get("correct_count", 0) or 0))
        total_count = max(correct_count, int(payload.get("total_count", correct_count) or correct_count))
        wrong_count = max(0, total_count - correct_count)
    elif challenge["game_type"] in ("detective", "trick_quiz", "secret_code", "escape_room"):
        active_pz = session.pop("active_puzzle_run", {})
        valid_run = isinstance(active_pz, dict) and active_pz.get("token") == submitted_token and active_pz.get("slug") == slug
        solved_map = active_pz.get("solved", {}) if valid_run else {}
        expected_ids = active_pz.get("expected_ids", []) if valid_run else []
        mistakes = max(0, int(active_pz.get("mistakes", 0) or 0)) if valid_run else 0
        hints_used = max(0, int(active_pz.get("hints", 0) or 0)) if valid_run else 0

        total_count = max(1, len(expected_ids) or 1)
        correct_count = sum(1 for v in solved_map.values() if int(v or 0) > 0)
        wrong_count = max(0, total_count - correct_count)

        if challenge["game_type"] == "detective":
            penalty = int(cfg.get("wrong_accusation_penalty", 15) or 15)
            raw_pts = max(0, int(round((correct_count / total_count) * 95)) - (mistakes * penalty))
        elif challenge["game_type"] == "trick_quiz":
            raw_pts = int(round((correct_count / total_count) * 95))
        else:
            hint_pen = int(cfg.get("hint_penalty", 5) or 5)
            raw_pts = max(0, int(round((correct_count / total_count) * 95)) - (hints_used * hint_pen) - (min(6, mistakes) * 3))

        points_earned, speed_bonus = compute_minigame_score(
            raw_pts, duration_seconds, challenge["max_points"]
        )
        level_reached = max(1, correct_count)
        if duration_seconds < 3 and correct_count >= 2:
            force_suspicious = True
    elif challenge["game_type"].startswith("cinema_"):
        active_run = session.pop("active_cinema_run", {})
        run_log = active_run.get("answers", {}) if isinstance(active_run, dict) and active_run.get("token") == submitted_token else {}
        total_q = db.execute(
            "SELECT COUNT(*) AS c FROM cinema_questions WHERE game_id = ? AND is_active = 1",
            (challenge["id"],),
        ).fetchone()["c"]
        total_count = max(1, total_q)
        correct_count = sum(1 for item in run_log.values() if item.get("is_right"))
        wrong_count = max(0, total_count - correct_count)
        raw_pts = sum(int(item.get("pts", 0)) for item in run_log.values())
        # Scale proportionally if fewer than 10 questions exist in DB so max is 100
        if challenge["game_type"] != "cinema_blur" and total_count < 10 and correct_count > 0:
            raw_pts = int(round((correct_count / total_count) * 95))
        elif challenge["game_type"] == "cinema_blur" and total_count > 0:
            max_raw = total_count * 20
            raw_pts = int(round((raw_pts / max_raw) * 100)) if max_raw else 0
        points_earned, speed_bonus = compute_minigame_score(
            raw_pts, duration_seconds, challenge["max_points"]
        )
        if duration_seconds < 3 and correct_count >= 3:
            force_suspicious = True
    else:
        raw_score = int(payload.get("score", 0) or 0)
        correct_count = max(0, int(payload.get("correct_count", 0) or 0))
        total_count = max(1, int(payload.get("total_count", 1) or 1))
        points_earned, speed_bonus = compute_minigame_score(
            raw_score, duration_seconds, challenge["max_points"]
        )
        wrong_count = max(0, total_count - correct_count)

    is_practice, official_points = _finalize_attempt(
        db,
        current_user,
        challenge,
        attempt_row,
        points_earned,
        speed_bonus,
        correct_count,
        wrong_count,
        duration_seconds,
        request.remote_addr or "",
        distance_travelled=distance_travelled,
        gifts_collected=gifts_collected,
        coins_collected=coins_collected,
        level_reached=level_reached,
        force_suspicious=force_suspicious,
    )

    stats = get_user_rank_and_stats(db, current_user.id)
    session["last_review"] = {
        "slug": slug,
        "points_earned": points_earned,
        "speed_bonus": speed_bonus,
        "correct": correct_count,
        "total": total_count,
        "is_practice": is_practice,
        "summary": str(payload.get("summary", ""))[:180],
        "review": [],
    }
    return jsonify(
        {
            "ok": True,
            "points_earned": points_earned,
            "speed_bonus": speed_bonus,
            "is_practice": is_practice,
            "official_points": official_points,
            "rank": stats["rank"],
            "is_first_place": stats["is_first_place"],
            "total_points": stats["total_points"],
            "completed_count": stats["completed_count"],
            "result_url": url_for("challenge_result", slug=slug, celebrate=1),
        }
    )


@app.route("/challenges/<slug>/result")
@login_required
def challenge_result(slug):
    db = get_db()
    row = db.execute("SELECT * FROM games WHERE slug = ?", (slug,)).fetchone()
    if not row:
        abort(404)
    challenge = dict(row)
    avail = get_game_availability(db, challenge)
    if avail["is_hidden_status"]:
        return (
            render_template(
                "challenges/unavailable.html",
                availability=avail,
                challenge_title="Hidden Challenge",
            ),
            403,
        )

    score_row = db.execute(
        "SELECT *, points AS points_earned FROM scores WHERE user_id = ? AND game_id = ?",
        (current_user.id, challenge["id"]),
    ).fetchone()
    if not score_row:
        return redirect(url_for("play_challenge", slug=slug))
    attempt = dict(score_row)
    last_ga = db.execute(
        "SELECT * FROM game_attempts WHERE user_id = ? AND game_id = ? AND status = 'completed' ORDER BY id DESC LIMIT 1",
        (current_user.id, challenge["id"]),
    ).fetchone()
    if last_ga:
        attempt["correct_count"] = last_ga["correct_answers"]
        attempt["total_count"] = last_ga["correct_answers"] + last_ga["wrong_answers"]
    else:
        attempt["correct_count"] = attempt["points_earned"] // 10
        attempt["total_count"] = 10

    stats = get_user_rank_and_stats(db, current_user.id)
    raw_review = session.get("last_review", {})
    last_review = raw_review if isinstance(raw_review, dict) and raw_review.get("slug") == slug else {}
    next_challenge = db.execute(
        """
        SELECT g.slug, g.title
        FROM games g
        INNER JOIN daily_game_schedule dgs ON dgs.game_id = g.id
        WHERE g.order_index > ? AND g.is_active = 1 AND dgs.release_status = 'LIVE'
        ORDER BY dgs.day_number ASC, g.order_index ASC LIMIT 1
        """,
        (challenge["order_index"],),
    ).fetchone()

    return render_template(
        "challenges/result.html",
        challenge=challenge,
        attempt=attempt,
        stats=stats,
        last_review=last_review,
        next_challenge=dict(next_challenge) if next_challenge else None,
        celebrate=request.args.get("celebrate") == "1",
    )


@app.route("/leaderboard")
def leaderboard():
    db = get_db()
    rows = get_leaderboard_rows(db, include_blocked=False)
    podium = rows[:3]
    rest = rows[3:]
    user_is_first = bool(current_user.is_authenticated and rows and rows[0]["id"] == current_user.id)
    return render_template(
        "leaderboard.html",
        rows=rows,
        podium=podium,
        rest=rest,
        user_is_first=user_is_first,
    )


@app.route("/api/leaderboard")
def api_leaderboard():
    db = get_db()
    rows = get_leaderboard_rows(db, include_blocked=False)
    return jsonify({"leaderboard": rows})


@app.route("/rules")
def rules():
    return render_template("rules.html")


@app.route("/api/health")
def health():
    try:
        ensure_db_initialized()
        db = get_db()
        db.execute("SELECT 1").fetchone()
        challenge_count = db.execute("SELECT COUNT(*) AS c FROM games").fetchone()["c"]
        return jsonify(
            {
                "status": "ok",
                "database": "connected",
                "framework": "flask",
                "backend": get_db_backend_name(),
                "vercel": is_vercel_env(),
                "challenges": challenge_count,
            }
        )
    except Exception as exc:
        return (
            jsonify(
                {
                    "status": "error",
                    "database": "disconnected",
                    "framework": "flask",
                    "backend": get_db_backend_name(),
                    "vercel": is_vercel_env(),
                    "postgres_configured": is_postgres_mode(),
                    "error": str(exc),
                }
            ),
            503,
        )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
