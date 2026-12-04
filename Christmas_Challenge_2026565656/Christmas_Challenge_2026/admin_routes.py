"""Secret Admin Panel Blueprint for Christmas Challenge 2026."""

import csv
import io
import json
import os
import secrets
from datetime import timedelta
from functools import wraps
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from challenge_data import AVATARS
from database import (
    AVATAR_MAP,
    VALID_RELEASE_STATUSES,
    get_competition_settings,
    get_connection,
    get_daily_schedule_rows,
    get_leaderboard_rows,
    get_official_competition_totals,
    ist_now,
    ist_now_iso,
    log_admin_audit,
    verify_password,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _get_db():
    if "db" not in g:
        g.db = get_connection()
    return g.db


def _ensure_admin_csrf() -> str:
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(24)
        session["_csrf_token"] = token
    return token


def _validate_admin_csrf() -> bool:
    expected = session.get("_csrf_token")
    submitted = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
    return bool(expected and submitted and secrets.compare_digest(expected, submitted))


def _cutoff_for_period(period: str) -> str | None:
    now = ist_now()
    if period == "today":
        return now.strftime("%Y-%m-%d 00:00:00")
    if period == "7d":
        return (now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
    if period == "30d":
        return (now - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
    return None


@admin_bp.before_request
def load_admin_user():
    g.admin = None
    admin_id = session.get("admin_id")
    if admin_id:
        db = _get_db()
        row = db.execute(
            "SELECT id, username, display_name, is_active, last_login_at, created_at FROM admin_users WHERE id = ? AND is_active = 1",
            (admin_id,),
        ).fetchone()
        if row:
            g.admin = dict(row)
        else:
            session.pop("admin_id", None)


@admin_bp.context_processor
def inject_admin_globals():
    db = _get_db()
    settings = get_competition_settings(db)
    totals = get_official_competition_totals(db)
    suspicious_count = 0
    if g.admin:
        suspicious_count = db.execute(
            "SELECT COUNT(*) AS c FROM game_attempts WHERE is_suspicious = 1"
        ).fetchone()["c"]
    return {
        "current_admin": g.admin,
        "admin_csrf": _ensure_admin_csrf(),
        "competition": settings,
        "suspicious_count": suspicious_count,
        "official_goal_count": totals["official_count"],
        "official_max_xp": totals["official_max_xp"],
    }


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if g.admin is None:
            flash("Admin authentication required.", "error")
            return redirect(url_for("admin.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


# ---------------------------------------------------------------------------
# SECRET ADMIN LOGIN & LOGOUT
# ---------------------------------------------------------------------------
@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.admin is not None:
        return redirect(url_for("admin.overview"))

    next_url = request.args.get("next") or request.form.get("next") or ""
    if request.method == "POST":
        if not _validate_admin_csrf():
            flash("Invalid security token. Please try again.", "error")
            return redirect(url_for("admin.login"))

        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        db = _get_db()
        admin_row = db.execute(
            "SELECT * FROM admin_users WHERE username = ? AND is_active = 1", (username,)
        ).fetchone()

        if not admin_row or not verify_password(admin_row["password_hash"], password):
            flash("Invalid admin credentials.", "error")
            return render_template("admin/login.html", form_username=username, next_url=next_url), 401

        # Keep admin session isolated from normal player session
        session["admin_id"] = admin_row["id"]
        db.execute(
            "UPDATE admin_users SET last_login_at = ? WHERE id = ?",
            (ist_now_iso(), admin_row["id"]),
        )
        log_admin_audit(
            db,
            admin_row["id"],
            admin_row["username"],
            "admin_login",
            "admin",
            str(admin_row["id"]),
            f"Admin session started from {request.remote_addr or 'local'}",
            "Owner login",
        )
        db.commit()
        flash("Welcome to the Secret Admin Command Center.", "success")
        if next_url and next_url.startswith("/admin"):
            return redirect(next_url)
        return redirect(url_for("admin.overview"))

    return render_template("admin/login.html", next_url=next_url)


@admin_bp.route("/logout", methods=["POST"])
@admin_required
def logout():
    if _validate_admin_csrf():
        db = _get_db()
        log_admin_audit(
            db,
            g.admin["id"],
            g.admin["username"],
            "admin_logout",
            "admin",
            str(g.admin["id"]),
            "Admin logged out",
            "Session ended",
        )
        db.commit()
        session.pop("admin_id", None)
        flash("Signed out of Admin Panel.", "info")
    return redirect(url_for("admin.login"))


# ---------------------------------------------------------------------------
# 1. OVERVIEW
# ---------------------------------------------------------------------------
@admin_bp.route("/")
@admin_bp.route("/overview")
@admin_required
def overview():
    db = _get_db()
    settings = get_competition_settings(db)
    timeout_mins = int(settings.get("active_timeout_minutes") or 15)
    active_cutoff = (ist_now() - timedelta(minutes=timeout_mins)).strftime("%Y-%m-%d %H:%M:%S")

    total_members = db.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    total_attempts = db.execute("SELECT COUNT(*) AS c FROM game_attempts").fetchone()["c"]
    total_completed = db.execute(
        "SELECT COUNT(*) AS c FROM game_attempts WHERE status = 'completed'"
    ).fetchone()["c"]
    active_players_cnt = db.execute(
        "SELECT COUNT(*) AS c FROM users WHERE is_blocked = 0 AND last_active_at >= ?",
        (active_cutoff,),
    ).fetchone()["c"]

    player_totals = db.execute(
        """
        SELECT u.id, COALESCE(SUM(CASE WHEN g.is_official = 1 THEN s.points ELSE 0 END), 0) AS total_score
        FROM users u
        LEFT JOIN scores s ON s.user_id = u.id
        LEFT JOIN games g ON g.id = s.game_id
        GROUP BY u.id
        """
    ).fetchall()
    total_points_awarded = sum(r["total_score"] for r in player_totals)
    scored_players = [r["total_score"] for r in player_totals if r["total_score"] > 0]
    avg_player_score = round(sum(scored_players) / len(scored_players), 1) if scored_players else 0.0
    highest_score = max((r["total_score"] for r in player_totals), default=0)

    # Game highlights (all 17 games including Arcade & Malayalam Cinema)
    game_stats = db.execute(
        """
        SELECT g.id, g.order_index, g.title, g.category, g.arena_zone, g.is_official,
               COUNT(DISTINCT CASE WHEN ga.status='completed' THEN ga.user_id END) AS unique_players,
               COUNT(ga.id) AS total_attempts,
               COALESCE(ROUND(AVG(CASE WHEN ga.status='completed' THEN ga.score_obtained END), 1), 0) AS avg_score,
               COALESCE(MAX(CASE WHEN ga.status='completed' THEN ga.score_obtained END), 0) AS max_score,
               COALESCE(SUM(ga.time_spent_seconds), 0) AS total_time_seconds,
               MAX(COALESCE(NULLIF(ga.completed_at, ''), ga.started_at)) AS last_played_at
        FROM games g
        LEFT JOIN game_attempts ga ON ga.game_id = g.id
        GROUP BY g.id
        ORDER BY g.order_index ASC
        """
    ).fetchall()
    game_stats = [dict(r) for r in game_stats]

    most_popular = max(game_stats, key=lambda x: x["unique_players"], default=None)
    least_popular = min(game_stats, key=lambda x: x["unique_players"], default=None)
    most_replayed = max(game_stats, key=lambda x: x["total_attempts"], default=None)

    recent_activities = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM player_activity ORDER BY id DESC LIMIT 12"
        ).fetchall()
    ]
    top_players = get_leaderboard_rows(db, include_blocked=True)[:5]
    schedule_rows = get_daily_schedule_rows(db)

    return render_template(
        "admin/overview.html",
        stats={
            "total_members": total_members,
            "total_attempts": total_attempts,
            "total_completed": total_completed,
            "active_players": active_players_cnt,
            "active_timeout": timeout_mins,
            "total_points_awarded": total_points_awarded,
            "avg_player_score": avg_player_score,
            "highest_score": highest_score,
        },
        game_stats=game_stats,
        most_popular=most_popular,
        least_popular=least_popular,
        most_replayed=most_replayed,
        recent_activities=recent_activities,
        top_players=top_players,
        schedule_rows=schedule_rows,
        auto_release_enabled=int(settings.get("auto_release_enabled", 0) or 0),
    )


# ---------------------------------------------------------------------------
# 2. PLAYERS MANAGEMENT
# ---------------------------------------------------------------------------
@admin_bp.route("/players")
@admin_required
def players():
    db = _get_db()
    q = request.args.get("q", "").strip().lower()
    score_filter = request.args.get("score", "all")
    activity_filter = request.args.get("activity", "all")
    rank_filter = request.args.get("rank", "all")

    settings = get_competition_settings(db)
    timeout_mins = int(settings.get("active_timeout_minutes") or 15)
    active_cutoff = (ist_now() - timedelta(minutes=timeout_mins)).strftime("%Y-%m-%d %H:%M:%S")

    board = get_leaderboard_rows(db, include_blocked=False)
    rank_map = {r["id"]: r["rank"] for r in board}

    raw_users = db.execute(
        """
        SELECT u.*,
               COALESCE((SELECT SUM(s.points) FROM scores s JOIN games g ON g.id = s.game_id WHERE s.user_id = u.id AND g.is_official = 1), 0) AS total_score,
               (SELECT COUNT(DISTINCT ga.game_id) FROM game_attempts ga WHERE ga.user_id = u.id) AS games_played,
               (SELECT COUNT(DISTINCT ga.game_id) FROM game_attempts ga JOIN games g ON g.id = ga.game_id WHERE ga.user_id = u.id AND ga.status = 'completed' AND g.is_official = 1) AS games_completed,
               (SELECT COUNT(*) FROM game_attempts ga WHERE ga.user_id = u.id) AS total_attempts
        FROM users u
        ORDER BY total_score DESC, u.id ASC
        """
    ).fetchall()

    players_list = []
    for row in raw_users:
        p = dict(row)
        p["rank"] = rank_map.get(p["id"])
        p["is_online"] = bool(not p["is_blocked"] and p["last_active_at"] and p["last_active_at"] >= active_cutoff)
        p["avatar"] = AVATAR_MAP.get(p["avatar_id"], AVATARS[0])

        if q and q not in p["username"].lower() and q not in p["display_name"].lower():
            continue
        if score_filter == "high" and p["total_score"] < 500:
            continue
        if score_filter == "mid" and not (100 <= p["total_score"] < 500):
            continue
        if score_filter == "zero" and p["total_score"] > 0:
            continue
        if activity_filter == "online" and not p["is_online"]:
            continue
        if activity_filter == "blocked" and not p["is_blocked"]:
            continue
        if activity_filter == "inactive" and (p["total_attempts"] > 0 or p["is_blocked"]):
            continue
        if rank_filter == "top3" and (p["rank"] is None or p["rank"] > 3):
            continue
        if rank_filter == "top10" and (p["rank"] is None or p["rank"] > 10):
            continue
        if rank_filter == "unranked" and p["rank"] is not None:
            continue

        players_list.append(p)

    return render_template(
        "admin/players.html",
        players=players_list,
        q=q,
        score_filter=score_filter,
        activity_filter=activity_filter,
        rank_filter=rank_filter,
    )


@admin_bp.route("/players/<int:user_id>")
@admin_required
def player_detail(user_id: int):
    db = _get_db()
    user_row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user_row:
        abort(404)
    player = dict(user_row)
    player["avatar"] = AVATAR_MAP.get(player["avatar_id"], AVATARS[0])

    board = get_leaderboard_rows(db, include_blocked=False)
    rank = next((r["rank"] for r in board if r["id"] == user_id), None)

    per_game = db.execute(
        """
        SELECT g.id AS game_id, g.order_index, g.title, g.category, g.is_official, g.max_points,
               COALESCE(s.points, 0) AS official_score,
               s.admin_adjusted, s.adjustment_reason,
               (SELECT COUNT(*) FROM game_attempts ga WHERE ga.user_id = ? AND ga.game_id = g.id) AS attempt_count,
               (SELECT MAX(ga.completed_at) FROM game_attempts ga WHERE ga.user_id = ? AND ga.game_id = g.id AND ga.status = 'completed') AS last_completed_at,
               (SELECT COALESCE(SUM(ga.time_spent_seconds), 0) FROM game_attempts ga WHERE ga.user_id = ? AND ga.game_id = g.id) AS total_time
        FROM games g
        LEFT JOIN scores s ON s.game_id = g.id AND s.user_id = ?
        ORDER BY g.order_index ASC
        """,
        (user_id, user_id, user_id, user_id),
    ).fetchall()

    attempts = db.execute(
        """
        SELECT ga.*, g.title AS game_title
        FROM game_attempts ga
        JOIN games g ON g.id = ga.game_id
        WHERE ga.user_id = ?
        ORDER BY ga.id DESC
        """,
        (user_id,),
    ).fetchall()

    activities = db.execute(
        "SELECT * FROM player_activity WHERE user_id = ? ORDER BY id DESC LIMIT 40",
        (user_id,),
    ).fetchall()

    total_score = sum(r["official_score"] for r in per_game if r["is_official"])

    return render_template(
        "admin/player_detail.html",
        player=player,
        rank=rank,
        total_score=total_score,
        per_game=[dict(r) for r in per_game],
        attempts=[dict(r) for r in attempts],
        activities=[dict(r) for r in activities],
    )


@admin_bp.route("/players/<int:user_id>/toggle-block", methods=["POST"])
@admin_required
def toggle_block_player(user_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    user_row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user_row:
        abort(404)

    new_state = 0 if user_row["is_blocked"] else 1
    reason = request.form.get("reason", "").strip() or (
        "Blocked by administrator" if new_state else "Unblocked by administrator"
    )
    db.execute(
        "UPDATE users SET is_blocked = ?, blocked_reason = ? WHERE id = ?",
        (new_state, reason if new_state else "", user_id),
    )
    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        "block_player" if new_state else "unblock_player",
        "user",
        str(user_id),
        f"Player @{user_row['username']} {'blocked' if new_state else 'unblocked'}",
        reason,
    )
    db.commit()
    flash(
        f"Player @{user_row['username']} has been {'blocked' if new_state else 'unblocked'}.",
        "success",
    )
    return redirect(request.referrer or url_for("admin.player_detail", user_id=user_id))


@admin_bp.route("/players/<int:user_id>/remove", methods=["POST"])
@admin_required
def remove_player(user_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    user_row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user_row:
        abort(404)

    username = user_row["username"]
    reason = request.form.get("reason", "").strip() or "Removed by administrator"

    # Cleanly remove player's attempts, scores, and activity logs
    for tbl in ("attempts", "game_attempts", "scores", "player_activity"):
        db.execute(f"DELETE FROM {tbl} WHERE user_id = ?", (user_id,))
    db.execute(
        "UPDATE competition_settings SET winner_username = '', is_announced = 0 WHERE id = 1 AND winner_username = ?",
        (username,),
    )
    db.execute("DELETE FROM users WHERE id = ?", (user_id,))

    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        "remove_player",
        "user",
        str(user_id),
        f"Permanently removed player @{username} ({user_row['display_name']})",
        reason,
    )
    db.commit()
    flash(f"Player @{username} has been permanently removed.", "success")
    return redirect(url_for("admin.players"))


# ---------------------------------------------------------------------------
# 3. LIVE LEADERBOARD & SCORE ADJUSTMENTS
# ---------------------------------------------------------------------------
@admin_bp.route("/leaderboard")
@admin_required
def leaderboard():
    db = _get_db()
    rows = get_leaderboard_rows(db, include_blocked=True)
    score_history = [
        dict(r)
        for r in db.execute(
            """
            SELECT ga.id, ga.user_id, u.username, u.display_name, g.title AS game_title,
                   ga.attempt_number, ga.score_obtained, ga.speed_bonus, ga.status,
                   ga.completed_at, ga.time_spent_seconds, ga.is_suspicious
            FROM game_attempts ga
            JOIN users u ON u.id = ga.user_id
            JOIN games g ON g.id = ga.game_id
            ORDER BY ga.id DESC LIMIT 30
            """
        ).fetchall()
    ]
    audit_scores = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM admin_audit_logs WHERE action_type = 'adjust_score' ORDER BY id DESC LIMIT 20"
        ).fetchall()
    ]
    return render_template(
        "admin/leaderboard.html",
        rows=rows,
        score_history=score_history,
        audit_scores=audit_scores,
    )


@admin_bp.route("/scores/adjust", methods=["POST"])
@admin_required
def adjust_score():
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    try:
        user_id = int(request.form.get("user_id", 0))
        game_id = int(request.form.get("game_id", 0))
        new_points = int(request.form.get("points", 0))
    except ValueError:
        flash("Invalid score adjustment input.", "error")
        return redirect(request.referrer or url_for("admin.leaderboard"))

    reason = request.form.get("reason", "").strip()
    if not reason:
        flash("A reason is mandatory for any score modification.", "error")
        return redirect(request.referrer or url_for("admin.player_detail", user_id=user_id))

    game = db.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not game or not user:
        abort(404)

    clamped = max(0, min(int(game["max_points"]), new_points))
    existing = db.execute(
        "SELECT * FROM scores WHERE user_id = ? AND game_id = ?", (user_id, game_id)
    ).fetchone()
    old_pts = existing["points"] if existing else 0
    now = ist_now_iso()

    if existing:
        db.execute(
            """
            UPDATE scores SET points = ?, admin_adjusted = 1, adjustment_reason = ?, updated_at = ?
            WHERE id = ?
            """,
            (clamped, reason, now, existing["id"]),
        )
    else:
        db.execute(
            """
            INSERT INTO scores (user_id, game_id, points, completion_time_seconds, admin_adjusted, adjustment_reason, updated_at)
            VALUES (?, ?, ?, 0, 1, ?, ?)
            """,
            (user_id, game_id, clamped, reason, now),
        )

    # Keep legacy attempts table aligned if a row exists
    legacy = db.execute(
        "SELECT id FROM attempts WHERE user_id = ? AND challenge_id = ?", (user_id, game_id)
    ).fetchone()
    if legacy:
        db.execute("UPDATE attempts SET points_earned = ? WHERE id = ?", (clamped, legacy["id"]))
    else:
        db.execute(
            """
            INSERT INTO attempts (user_id, challenge_id, points_earned, correct_count, total_count, duration_seconds, completed_at)
            VALUES (?, ?, ?, ?, 10, 0, ?)
            """,
            (user_id, game_id, clamped, clamped // 10, now),
        )

    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        "adjust_score",
        "score",
        f"user={user_id},game={game_id}",
        f"@{user['username']} | {game['title']}: {old_pts} -> {clamped} pts",
        reason,
    )
    db.commit()
    flash(f"Updated @{user['username']}'s score on {game['title']} to {clamped} pts (audit logged).", "success")
    return redirect(request.referrer or url_for("admin.player_detail", user_id=user_id))


# ---------------------------------------------------------------------------
# 4. GAME ANALYTICS
# ---------------------------------------------------------------------------
@admin_bp.route("/analytics")
@admin_required
def analytics():
    db = _get_db()
    period = request.args.get("period", "all")
    if period not in ("today", "7d", "30d", "all"):
        period = "all"
    cutoff = _cutoff_for_period(period)

    time_filter_ga = "AND ga.started_at >= ?" if cutoff else ""
    params_ga = (cutoff,) if cutoff else ()

    per_game = [
        dict(r)
        for r in db.execute(
            f"""
            SELECT g.id, g.order_index, g.title, g.max_points,
                   COUNT(DISTINCT CASE WHEN ga.status='completed' {time_filter_ga} THEN ga.user_id END) AS players_count,
                   COUNT(CASE WHEN ga.id IS NOT NULL {time_filter_ga} THEN 1 END) AS attempts_count,
                   COALESCE(ROUND(AVG(CASE WHEN ga.status='completed' {time_filter_ga} THEN ga.score_obtained END), 1), 0) AS avg_score,
                   COALESCE(MAX(CASE WHEN ga.status='completed' {time_filter_ga} THEN ga.score_obtained END), 0) AS highest_score
            FROM games g
            LEFT JOIN game_attempts ga ON ga.game_id = g.id
            GROUP BY g.id
            ORDER BY g.order_index ASC
            """,
            params_ga * 4,
        ).fetchall()
    ]

    total_users = max(1, db.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"])
    for g_row in per_game:
        g_row["completion_pct"] = round((g_row["players_count"] / total_users) * 100, 1)

    # Daily registrations
    reg_where = "WHERE created_at >= ?" if cutoff else ""
    daily_regs = [
        dict(r)
        for r in db.execute(
            f"""
            SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS cnt
            FROM users
            {reg_where}
            GROUP BY day ORDER BY day ASC LIMIT 30
            """,
            (cutoff,) if cutoff else (),
        ).fetchall()
    ]

    # Daily game activity
    act_where = "WHERE started_at >= ?" if cutoff else ""
    daily_activity = [
        dict(r)
        for r in db.execute(
            f"""
            SELECT substr(started_at, 1, 10) AS day, COUNT(*) AS cnt
            FROM game_attempts
            {act_where}
            GROUP BY day ORDER BY day ASC LIMIT 30
            """,
            (cutoff,) if cutoff else (),
        ).fetchall()
    ]

    # Score distribution buckets (official total score out of dynamic max, e.g. 1500)
    totals = [
        r["total_score"]
        for r in db.execute(
            """
            SELECT u.id, COALESCE(SUM(CASE WHEN g.is_official = 1 THEN s.points ELSE 0 END), 0) AS total_score
            FROM users u
            LEFT JOIN scores s ON s.user_id = u.id
            LEFT JOIN games g ON g.id = s.game_id
            GROUP BY u.id
            """
        ).fetchall()
    ]
    buckets = {"0-299": 0, "300-599": 0, "600-899": 0, "900-1199": 0, "1200-1500": 0}
    for sc in totals:
        if sc < 300:
            buckets["0-299"] += 1
        elif sc < 600:
            buckets["300-599"] += 1
        elif sc < 900:
            buckets["600-899"] += 1
        elif sc < 1200:
            buckets["900-1199"] += 1
        else:
            buckets["1200-1500"] += 1

    chart_payload = {
        "gameLabels": [f"#{g_row['order_index']} {g_row['title'][:16]}" for g_row in per_game],
        "playersPerGame": [g_row["players_count"] for g_row in per_game],
        "attemptsPerGame": [g_row["attempts_count"] for g_row in per_game],
        "avgScorePerGame": [g_row["avg_score"] for g_row in per_game],
        "completionPctPerGame": [g_row["completion_pct"] for g_row in per_game],
        "regDays": [r["day"] for r in daily_regs],
        "regCounts": [r["cnt"] for r in daily_regs],
        "actDays": [r["day"] for r in daily_activity],
        "actCounts": [r["cnt"] for r in daily_activity],
        "distLabels": list(buckets.keys()),
        "distCounts": list(buckets.values()),
    }

    return render_template(
        "admin/analytics.html",
        period=period,
        per_game=per_game,
        chart_json=json.dumps(chart_payload),
    )


# ---------------------------------------------------------------------------
# 5. GAME ATTEMPTS & SUSPICIOUS SUBMISSIONS
# ---------------------------------------------------------------------------
@admin_bp.route("/attempts")
@admin_required
def attempts():
    db = _get_db()
    game_filter = request.args.get("game_id", "all")
    status_filter = request.args.get("status", "all")
    suspicious_only = request.args.get("suspicious", "0") == "1"

    clauses = []
    params = []
    if game_filter != "all" and game_filter.isdigit():
        clauses.append("ga.game_id = ?")
        params.append(int(game_filter))
    if status_filter in ("in_progress", "completed"):
        clauses.append("ga.status = ?")
        params.append(status_filter)
    if suspicious_only:
        clauses.append("ga.is_suspicious = 1")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = [
        dict(r)
        for r in db.execute(
            f"""
            SELECT ga.*, u.username, u.display_name, g.title AS game_title, g.order_index
            FROM game_attempts ga
            JOIN users u ON u.id = ga.user_id
            JOIN games g ON g.id = ga.game_id
            {where_sql}
            ORDER BY ga.id DESC
            LIMIT 200
            """,
            params,
        ).fetchall()
    ]
    games_list = [
        dict(r) for r in db.execute("SELECT id, order_index, title FROM games ORDER BY order_index").fetchall()
    ]
    return render_template(
        "admin/attempts.html",
        attempts=rows,
        games=games_list,
        game_filter=game_filter,
        status_filter=status_filter,
        suspicious_only=suspicious_only,
    )


@admin_bp.route("/attempts/<int:attempt_id>/review", methods=["POST"])
@admin_required
def review_attempt(attempt_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    attempt = db.execute("SELECT * FROM game_attempts WHERE id = ?", (attempt_id,)).fetchone()
    if not attempt:
        abort(404)

    action = request.form.get("action", "clear")
    reason = request.form.get("reason", "").strip() or "Reviewed by admin"
    if action == "flag":
        db.execute(
            "UPDATE game_attempts SET is_suspicious = 1, review_note = ? WHERE id = ?",
            (reason, attempt_id),
        )
    else:
        db.execute(
            "UPDATE game_attempts SET is_suspicious = 0, review_note = ? WHERE id = ?",
            (reason, attempt_id),
        )

    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        f"attempt_{action}",
        "game_attempt",
        str(attempt_id),
        f"Attempt #{attempt_id} marked {'suspicious' if action == 'flag' else 'verified'}",
        reason,
    )
    db.commit()
    flash(f"Attempt #{attempt_id} updated.", "success")
    return redirect(request.referrer or url_for("admin.attempts"))


# ---------------------------------------------------------------------------
# 6. ACTIVITY MONITOR
# ---------------------------------------------------------------------------
@admin_bp.route("/activity")
@admin_required
def activity():
    db = _get_db()
    settings = get_competition_settings(db)
    timeout_mins = int(settings.get("active_timeout_minutes") or 15)
    active_cutoff = (ist_now() - timedelta(minutes=timeout_mins)).strftime("%Y-%m-%d %H:%M:%S")

    online_players = [
        dict(r)
        for r in db.execute(
            """
            SELECT id, username, display_name, avatar_id, last_login_at, last_active_at
            FROM users
            WHERE is_blocked = 0 AND last_active_at >= ?
            ORDER BY last_active_at DESC
            """,
            (active_cutoff,),
        ).fetchall()
    ]
    for p in online_players:
        p["avatar"] = AVATAR_MAP.get(p["avatar_id"], AVATARS[0])

    event_filter = request.args.get("event", "all")
    where_sql = "WHERE event_type = ?" if event_filter != "all" else ""
    params = (event_filter,) if event_filter != "all" else ()
    events = [
        dict(r)
        for r in db.execute(
            f"SELECT * FROM player_activity {where_sql} ORDER BY id DESC LIMIT 120", params
        ).fetchall()
    ]

    return render_template(
        "admin/activity.html",
        online_players=online_players,
        events=events,
        event_filter=event_filter,
        timeout_mins=timeout_mins,
    )


def _normalize_youtube_embed(url: str) -> str:
    raw = (url or "").strip()
    if not raw:
        return ""
    if "youtube.com/embed/" in raw:
        return raw
    parsed = urlparse(raw)
    if "youtu.be" in parsed.netloc and parsed.path.strip("/"):
        vid = parsed.path.strip("/").split("/")[0]
        return f"https://www.youtube.com/embed/{vid}"
    if "youtube.com" in parsed.netloc:
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return f"https://www.youtube.com/embed/{qs['v'][0]}"
    return raw


def _save_uploaded_cinema_media(file_storage) -> str:
    if not file_storage or not file_storage.filename:
        return ""
    if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"):
        flash(
            "Direct file uploads are not saved on Vercel's read-only filesystem. Paste a hosted image URL or YouTube embed URL instead.",
            "error",
        )
        return ""
    filename = secure_filename(file_storage.filename)
    ext = Path(filename).suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif"):
        return ""
    try:
        upload_dir = Path(__file__).resolve().parent / "static" / "uploads" / "cinema"
        upload_dir.mkdir(parents=True, exist_ok=True)
        final_name = f"{secrets.token_hex(6)}_{filename}"
        file_storage.save(upload_dir / final_name)
        return f"/static/uploads/cinema/{final_name}"
    except OSError:
        flash(
            "Filesystem is read-only; paste a hosted image URL or YouTube link instead.",
            "error",
        )
        return ""


# ---------------------------------------------------------------------------
# 7. MANAGE GAMES, ARCADE SETTINGS & MALAYALAM CINEMA CMS
# ---------------------------------------------------------------------------
@admin_bp.route("/games")
@admin_required
def manage_games():
    db = _get_db()
    games_list = [
        dict(r)
        for r in db.execute(
            """
            SELECT g.*,
                   (SELECT COUNT(*) FROM questions q WHERE q.challenge_id = g.id) AS question_count,
                   (SELECT COUNT(*) FROM cinema_questions cq WHERE cq.game_id = g.id) AS cinema_count,
                   (SELECT COUNT(*) FROM game_puzzles gp WHERE gp.game_id = g.id) AS puzzle_count,
                   (SELECT COUNT(*) FROM game_attempts ga WHERE ga.game_id = g.id) AS attempt_count
            FROM games g ORDER BY g.order_index ASC
            """
        ).fetchall()
    ]
    selected_id = request.args.get("game_id", type=int) or (games_list[0]["id"] if games_list else 1)
    selected_game = db.execute("SELECT * FROM games WHERE id = ?", (selected_id,)).fetchone()
    selected_game_dict = dict(selected_game) if selected_game else None
    questions = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM questions WHERE challenge_id = ? ORDER BY id ASC", (selected_id,)
        ).fetchall()
    ]
    cinema_questions = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM cinema_questions WHERE game_id = ? ORDER BY id ASC", (selected_id,)
        ).fetchall()
    ]
    game_puzzles = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM game_puzzles WHERE game_id = ? ORDER BY sort_order ASC, id ASC", (selected_id,)
        ).fetchall()
    ]
    official_count = sum(1 for gm in games_list if gm["is_official"])
    return render_template(
        "admin/games.html",
        games=games_list,
        selected_game=selected_game_dict,
        questions=questions,
        cinema_questions=cinema_questions,
        game_puzzles=game_puzzles,
        official_count=official_count,
    )


@admin_bp.route("/games/<int:game_id>/update", methods=["POST"])
@admin_required
def update_game(game_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    game = db.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
    if not game:
        abort(404)

    title = request.form.get("title", "").strip() or game["title"]
    short_desc = request.form.get("short_desc", "").strip() or game["short_desc"]
    difficulty = request.form.get("difficulty", "").strip() or (game["difficulty"] or "Medium")
    if difficulty not in ("Easy", "Medium", "Hard", "Very Hard"):
        difficulty = game["difficulty"] or "Medium"
    is_active = 1 if request.form.get("is_active") == "1" else 0
    is_official = 1 if request.form.get("is_official") == "1" else 0
    max_points = max(10, min(100, int(request.form.get("max_points", 100) or 100)))
    config_raw = request.form.get("config_json", "").strip() or (game["config_json"] or "{}")
    try:
        json.loads(config_raw)
    except Exception:
        flash("Invalid JSON in Arcade / Game Settings. Kept previous settings.", "error")
        config_raw = game["config_json"] or "{}"

    # Enforce 15-official-challenge (1,500-pt) cap
    if is_official and not game["is_official"]:
        current_official = db.execute(
            "SELECT COUNT(*) AS c FROM games WHERE is_official = 1 AND id != ?", (game_id,)
        ).fetchone()["c"]
        if current_official >= 15:
            flash("Cannot mark more than 15 games as Official (1,500-point cap). Mark another game as Bonus first.", "error")
            is_official = 0

    db.execute(
        "UPDATE games SET title = ?, short_desc = ?, max_points = ?, difficulty = ?, is_active = ?, is_official = ?, config_json = ? WHERE id = ?",
        (title, short_desc, max_points, difficulty, is_active, is_official, config_raw, game_id),
    )
    db.execute(
        "UPDATE challenges SET title = ?, short_desc = ?, max_points = ?, difficulty = ?, is_active = ?, is_official = ? WHERE id = ?",
        (title, short_desc, max_points, difficulty, is_active, is_official, game_id),
    )
    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        "update_game",
        "game",
        str(game_id),
        f"Updated {title} (active={is_active}, official={is_official}, difficulty={difficulty}, max={max_points})",
        "Game settings edited via Manage Games",
    )
    db.commit()
    flash(f"Updated game '{title}'.", "success")
    return redirect(url_for("admin.manage_games", game_id=game_id))


@admin_bp.route("/games/<int:game_id>/puzzles/add", methods=["POST"])
@admin_required
def add_game_puzzle(game_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    game = db.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
    if not game:
        abort(404)

    title = request.form.get("title", "").strip()
    difficulty = request.form.get("difficulty", "Hard").strip()
    prompt = request.form.get("prompt", "").strip()
    payload_raw = request.form.get("payload_json", "{}").strip()
    solution_raw = request.form.get("solution_json", "{}").strip()
    explanation = request.form.get("explanation", "").strip()
    sort_order = max(1, int(request.form.get("sort_order", 1) or 1))

    if not title or not prompt:
        flash("Puzzle title and prompt are required.", "error")
        return redirect(url_for("admin.manage_games", game_id=game_id))
    try:
        json.loads(payload_raw)
        json.loads(solution_raw)
    except Exception:
        flash("Payload JSON and Solution JSON must be valid JSON.", "error")
        return redirect(url_for("admin.manage_games", game_id=game_id))

    db.execute(
        """
        INSERT INTO game_puzzles (game_id, sort_order, title, difficulty, prompt, payload_json, solution_json, explanation, is_active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (game_id, sort_order, title, difficulty, prompt, payload_raw, solution_raw, explanation, ist_now_iso()),
    )
    log_admin_audit(
        db, g.admin["id"], g.admin["username"], "add_puzzle", "game", str(game_id),
        f"Added puzzle '{title}' to {game['title']}", "Added puzzle content",
    )
    db.commit()
    flash(f"Added puzzle item '{title}' to {game['title']}.", "success")
    return redirect(url_for("admin.manage_games", game_id=game_id))


@admin_bp.route("/puzzles/<int:puzzle_id>/edit", methods=["POST"])
@admin_required
def edit_game_puzzle(puzzle_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    pz = db.execute("SELECT * FROM game_puzzles WHERE id = ?", (puzzle_id,)).fetchone()
    if not pz:
        abort(404)

    title = request.form.get("title", "").strip() or pz["title"]
    difficulty = request.form.get("difficulty", "").strip() or pz["difficulty"]
    prompt = request.form.get("prompt", "").strip() or pz["prompt"]
    payload_raw = request.form.get("payload_json", "").strip() or pz["payload_json"]
    solution_raw = request.form.get("solution_json", "").strip() or pz["solution_json"]
    explanation = request.form.get("explanation", "").strip()
    is_active = 1 if request.form.get("is_active") == "1" else 0
    sort_order = max(1, int(request.form.get("sort_order", pz["sort_order"]) or pz["sort_order"]))

    try:
        json.loads(payload_raw)
        json.loads(solution_raw)
    except Exception:
        flash(f"Invalid JSON in Puzzle #{puzzle_id}. Changes rejected.", "error")
        return redirect(url_for("admin.manage_games", game_id=pz["game_id"]))

    db.execute(
        """
        UPDATE game_puzzles
        SET sort_order = ?, title = ?, difficulty = ?, prompt = ?, payload_json = ?, solution_json = ?, explanation = ?, is_active = ?
        WHERE id = ?
        """,
        (sort_order, title, difficulty, prompt, payload_raw, solution_raw, explanation, is_active, puzzle_id),
    )
    log_admin_audit(
        db, g.admin["id"], g.admin["username"], "edit_puzzle", "game_puzzle", str(puzzle_id),
        f"Edited puzzle #{puzzle_id} ({title})", "Edited puzzle content via Admin CMS",
    )
    db.commit()
    flash(f"Updated puzzle #{puzzle_id} ('{title}').", "success")
    return redirect(url_for("admin.manage_games", game_id=pz["game_id"]))


@admin_bp.route("/games/<int:game_id>/cinema/add", methods=["POST"])
@admin_required
def add_cinema_question(game_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    game = db.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
    if not game:
        abort(404)

    mode_map = {
        "cinema_actor": "actor",
        "cinema_movie": "movie",
        "cinema_scene": "scene",
        "cinema_blur": "blur",
    }
    mode = mode_map.get(game["game_type"], "movie")
    prompt = request.form.get("prompt", "").strip()
    title_hint = request.form.get("title_hint", "").strip()
    opt_a = request.form.get("option_a", "").strip()
    opt_b = request.form.get("option_b", "").strip()
    opt_c = request.form.get("option_c", "").strip()
    opt_d = request.form.get("option_d", "").strip()
    correct = request.form.get("correct_option", "A").strip().upper()
    explanation = request.form.get("explanation", "").strip()

    uploaded_url = _save_uploaded_cinema_media(request.files.get("media_file"))
    raw_url = request.form.get("media_url", "").strip()
    media_url = uploaded_url or (_normalize_youtube_embed(raw_url) if mode == "scene" else raw_url)
    media_type = "youtube" if ("youtube.com/embed" in media_url) else ("image" if media_url else "card")

    if not prompt or not opt_a or not opt_b or not opt_c or not opt_d or correct not in ("A", "B", "C", "D"):
        flash("Please provide prompt, all 4 Malayalam Cinema options (A–D), and the correct option.", "error")
        return redirect(url_for("admin.manage_games", game_id=game_id))

    db.execute(
        """
        INSERT INTO cinema_questions
            (game_id, mode, title_hint, prompt, media_url, media_type, fallback_badge, fallback_tagline,
             option_a, option_b, option_c, option_d, correct_option, explanation, is_active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, '🎬', ?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (game_id, mode, title_hint, prompt, media_url, media_type, title_hint, opt_a, opt_b, opt_c, opt_d, correct, explanation, ist_now_iso()),
    )
    log_admin_audit(
        db, g.admin["id"], g.admin["username"], "add_cinema_question", "cinema_question", str(game_id),
        f"Added Mollywood {mode} question: {prompt[:60]}", "Cinema content added",
    )
    db.commit()
    flash("Malayalam Cinema question added!", "success")
    return redirect(url_for("admin.manage_games", game_id=game_id))


@admin_bp.route("/cinema/<int:cq_id>/edit", methods=["POST"])
@admin_required
def edit_cinema_question(cq_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    cq = db.execute("SELECT * FROM cinema_questions WHERE id = ?", (cq_id,)).fetchone()
    if not cq:
        abort(404)

    prompt = request.form.get("prompt", "").strip() or cq["prompt"]
    title_hint = request.form.get("title_hint", "").strip()
    opt_a = request.form.get("option_a", "").strip() or cq["option_a"]
    opt_b = request.form.get("option_b", "").strip() or cq["option_b"]
    opt_c = request.form.get("option_c", "").strip() or cq["option_c"]
    opt_d = request.form.get("option_d", "").strip() or cq["option_d"]
    correct = request.form.get("correct_option", cq["correct_option"]).strip().upper()
    if correct not in ("A", "B", "C", "D"):
        correct = cq["correct_option"]
    explanation = request.form.get("explanation", "").strip()
    is_active = 1 if request.form.get("is_active", "1") == "1" else 0

    uploaded_url = _save_uploaded_cinema_media(request.files.get("media_file"))
    raw_url = request.form.get("media_url", "").strip()
    media_url = uploaded_url or (_normalize_youtube_embed(raw_url) if cq["mode"] == "scene" else raw_url)
    media_type = "youtube" if ("youtube.com/embed" in media_url) else ("image" if media_url else "card")

    db.execute(
        """
        UPDATE cinema_questions
        SET title_hint=?, prompt=?, media_url=?, media_type=?, option_a=?, option_b=?, option_c=?, option_d=?,
            correct_option=?, explanation=?, is_active=?
        WHERE id=?
        """,
        (title_hint, prompt, media_url, media_type, opt_a, opt_b, opt_c, opt_d, correct, explanation, is_active, cq_id),
    )
    log_admin_audit(
        db, g.admin["id"], g.admin["username"], "edit_cinema_question", "cinema_question", str(cq_id),
        f"Updated Mollywood question #{cq_id} (active={is_active})", "Cinema content updated",
    )
    db.commit()
    flash(f"Cinema question #{cq_id} updated.", "success")
    return redirect(url_for("admin.manage_games", game_id=cq["game_id"]))


@admin_bp.route("/games/<int:game_id>/questions/add", methods=["POST"])
@admin_required
def add_question(game_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    prompt = request.form.get("prompt", "").strip()
    opt_a = request.form.get("option_a", "").strip()
    opt_b = request.form.get("option_b", "").strip()
    opt_c = request.form.get("option_c", "").strip()
    opt_d = request.form.get("option_d", "").strip()
    correct = request.form.get("correct_option", "A").strip().upper()
    explanation = request.form.get("explanation", "").strip()

    if not prompt or not opt_a or not opt_b or correct not in ("A", "B", "C", "D"):
        flash("Please fill prompt, options A & B, and a valid correct option.", "error")
        return redirect(url_for("admin.manage_games", game_id=game_id))

    db.execute(
        """
        INSERT INTO questions (challenge_id, prompt, option_a, option_b, option_c, option_d, correct_option, explanation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (game_id, prompt, opt_a, opt_b, opt_c, opt_d, correct, explanation),
    )
    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        "add_question",
        "question",
        str(game_id),
        f"Added question to game #{game_id}: {prompt[:60]}",
        "Question bank addition",
    )
    db.commit()
    flash("New question added successfully!", "success")
    return redirect(url_for("admin.manage_games", game_id=game_id))


@admin_bp.route("/questions/<int:question_id>/edit", methods=["POST"])
@admin_required
def edit_question(question_id: int):
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    q = db.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
    if not q:
        abort(404)

    prompt = request.form.get("prompt", "").strip() or q["prompt"]
    opt_a = request.form.get("option_a", "").strip() or q["option_a"]
    opt_b = request.form.get("option_b", "").strip() or q["option_b"]
    opt_c = request.form.get("option_c", "").strip()
    opt_d = request.form.get("option_d", "").strip()
    correct = request.form.get("correct_option", q["correct_option"]).strip().upper()
    explanation = request.form.get("explanation", "").strip()
    if correct not in ("A", "B", "C", "D"):
        correct = q["correct_option"]

    db.execute(
        """
        UPDATE questions
        SET prompt=?, option_a=?, option_b=?, option_c=?, option_d=?, correct_option=?, explanation=?
        WHERE id=?
        """,
        (prompt, opt_a, opt_b, opt_c, opt_d, correct, explanation, question_id),
    )
    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        "edit_question",
        "question",
        str(question_id),
        f"Edited question #{question_id}",
        "Question updated via Manage Games",
    )
    db.commit()
    flash(f"Question #{question_id} updated.", "success")
    return redirect(url_for("admin.manage_games", game_id=q["challenge_id"]))


# ---------------------------------------------------------------------------
# 8. INVITATION CODES
# ---------------------------------------------------------------------------
@admin_bp.route("/invitations", methods=["GET", "POST"])
@admin_required
def invitations():
    db = _get_db()
    if request.method == "POST":
        if not _validate_admin_csrf():
            abort(403)
        action = request.form.get("action", "create")
        if action == "create":
            code = (request.form.get("code", "").strip().upper() or f"XMAS-{secrets.token_hex(3).upper()}")
            label = request.form.get("label", "").strip() or "Festive Invite"
            max_uses = max(0, int(request.form.get("max_uses", 50) or 0))
            expires_at = request.form.get("expires_at", "").strip()
            existing = db.execute("SELECT id FROM invitation_codes WHERE code = ?", (code,)).fetchone()
            if existing:
                flash(f"Invitation code '{code}' already exists.", "error")
            else:
                db.execute(
                    """
                    INSERT INTO invitation_codes (code, label, max_uses, used_count, is_active, expires_at, created_by, created_at)
                    VALUES (?, ?, ?, 0, 1, ?, ?, ?)
                    """,
                    (code, label, max_uses, expires_at, g.admin["username"], ist_now_iso()),
                )
                log_admin_audit(
                    db,
                    g.admin["id"],
                    g.admin["username"],
                    "create_invite",
                    "invitation_code",
                    code,
                    f"Created invite code {code} (max_uses={max_uses})",
                    "Invitation code generated",
                )
                db.commit()
                flash(f"Invitation code '{code}' created!", "success")
        elif action == "toggle":
            code_id = int(request.form.get("code_id", 0))
            row = db.execute("SELECT * FROM invitation_codes WHERE id = ?", (code_id,)).fetchone()
            if row:
                new_active = 0 if row["is_active"] else 1
                db.execute("UPDATE invitation_codes SET is_active = ? WHERE id = ?", (new_active, code_id))
                log_admin_audit(
                    db,
                    g.admin["id"],
                    g.admin["username"],
                    "toggle_invite",
                    "invitation_code",
                    row["code"],
                    f"Set {row['code']} active={new_active}",
                    "Admin toggled invitation code status",
                )
                db.commit()
                flash(f"Code '{row['code']}' {'activated' if new_active else 'paused'}.", "success")
        return redirect(url_for("admin.invitations"))

    codes = [
        dict(r)
        for r in db.execute("SELECT * FROM invitation_codes ORDER BY id DESC").fetchall()
    ]
    return render_template("admin/invitations.html", codes=codes)


# ---------------------------------------------------------------------------
# 9. WINNER ANNOUNCEMENT
# ---------------------------------------------------------------------------
@admin_bp.route("/winner", methods=["GET", "POST"])
@admin_required
def winner():
    db = _get_db()
    if request.method == "POST":
        if not _validate_admin_csrf():
            abort(403)
        winner_username = request.form.get("winner_username", "").strip()
        winner_note = request.form.get("winner_note", "").strip()
        is_announced = 1 if request.form.get("is_announced") == "1" else 0
        reason = request.form.get("reason", "").strip() or "Updated official winner announcement"

        db.execute(
            """
            UPDATE competition_settings
            SET winner_username = ?, winner_note = ?, is_announced = ?
            WHERE id = 1
            """,
            (winner_username, winner_note, is_announced),
        )
        log_admin_audit(
            db,
            g.admin["id"],
            g.admin["username"],
            "winner_announcement",
            "competition_settings",
            "1",
            f"Winner={winner_username or 'None'}, announced={is_announced}",
            reason,
        )
        db.commit()
        flash("Winner announcement updated!", "success")
        return redirect(url_for("admin.winner"))

    settings = get_competition_settings(db)
    top_candidates = get_leaderboard_rows(db, include_blocked=False)[:10]
    return render_template("admin/winner.html", settings=settings, candidates=top_candidates)


# ---------------------------------------------------------------------------
# 10. EXPORT REPORTS (CSV)
# ---------------------------------------------------------------------------
@admin_bp.route("/exports")
@admin_required
def exports():
    db = _get_db()
    counts = {
        "players": db.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"],
        "leaderboard": len(get_leaderboard_rows(db, include_blocked=True)),
        "attempts": db.execute("SELECT COUNT(*) AS c FROM game_attempts").fetchone()["c"],
    }
    return render_template("admin/exports.html", counts=counts)


@admin_bp.route("/export/players.csv")
@admin_required
def export_players_csv():
    db = _get_db()
    board = get_leaderboard_rows(db, include_blocked=False)
    rank_map = {r["id"]: r["rank"] for r in board}
    rows = db.execute(
        """
        SELECT u.*,
               COALESCE((SELECT SUM(s.points) FROM scores s JOIN games g ON g.id = s.game_id WHERE s.user_id = u.id AND g.is_official = 1), 0) AS total_score,
               (SELECT COUNT(DISTINCT ga.game_id) FROM game_attempts ga WHERE ga.user_id = u.id) AS games_played,
               (SELECT COUNT(DISTINCT ga.game_id) FROM game_attempts ga JOIN games g ON g.id = ga.game_id WHERE ga.user_id = u.id AND ga.status='completed' AND g.is_official = 1) AS games_completed,
               (SELECT COUNT(*) FROM game_attempts ga WHERE ga.user_id = u.id) AS total_attempts
        FROM users u ORDER BY total_score DESC, u.id ASC
        """
    ).fetchall()

    totals = get_official_competition_totals(db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Player ID", "Username", "Display Name", "Email", "Registered At",
        f"Total Score (out of {totals['official_max_xp']})", "Leaderboard Rank", "Games Played",
        "Games Completed", "Total Attempts", "Last Active", "Account Status", "Invitation Code",
    ])
    for r in rows:
        writer.writerow([
            r["id"], r["username"], r["display_name"], r["email"], r["created_at"],
            r["total_score"], rank_map.get(r["id"], "Unranked"), r["games_played"],
            r["games_completed"], r["total_attempts"], r["last_active_at"] or "",
            "Blocked" if r["is_blocked"] else "Active", r["invitation_code"] or "",
        ])

    log_admin_audit(
        db, g.admin["id"], g.admin["username"], "export_csv", "players", "all",
        f"Exported {len(rows)} players to CSV", "Admin report export",
    )
    db.commit()
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=christmas_challenge_2026_players.csv"},
    )


@admin_bp.route("/export/leaderboard.csv")
@admin_required
def export_leaderboard_csv():
    db = _get_db()
    rows = get_leaderboard_rows(db, include_blocked=True)
    totals = get_official_competition_totals(db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Rank", "Player ID", "Username", "Display Name", f"Total Score (out of {totals['official_max_xp']})",
        "Games Completed", "Total Attempts", "Total Time (s)", "Last Completed", "Status",
    ])
    for r in rows:
        writer.writerow([
            r["rank"], r["id"], r["username"], r["display_name"], r["total_points"],
            r["completed_count"], r["total_attempts"], r["total_time_seconds"],
            r["last_completed_at"] or "", "Blocked" if r["is_blocked"] else "Active",
        ])

    log_admin_audit(
        db, g.admin["id"], g.admin["username"], "export_csv", "leaderboard", "all",
        f"Exported {len(rows)} leaderboard entries to CSV", "Admin leaderboard export",
    )
    db.commit()
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=christmas_challenge_2026_leaderboard.csv"},
    )


@admin_bp.route("/export/attempts.csv")
@admin_required
def export_attempts_csv():
    db = _get_db()
    rows = db.execute(
        """
        SELECT ga.*, u.username, g.title AS game_title
        FROM game_attempts ga
        JOIN users u ON u.id = ga.user_id
        JOIN games g ON g.id = ga.game_id
        ORDER BY ga.id DESC
        """
    ).fetchall()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Attempt ID", "Player", "Game", "Attempt #", "Status", "Started At",
        "Completed At", "Score", "Max Score", "Correct", "Wrong", "Speed Bonus",
        "Distance / Bricks", "Gifts Collected", "Time Spent (s)", "Suspicious",
    ])
    for r in rows:
        writer.writerow([
            r["id"], r["username"], r["game_title"], r["attempt_number"], r["status"],
            r["started_at"], r["completed_at"], r["score_obtained"], r["max_score"],
            r["correct_answers"], r["wrong_answers"], r["speed_bonus"],
            r["distance_travelled"], r["gifts_collected"],
            r["time_spent_seconds"], "Yes" if r["is_suspicious"] else "No",
        ])

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=christmas_challenge_2026_attempts.csv"},
    )


# ---------------------------------------------------------------------------
# 11. SETTINGS & AUDIT LOG
# ---------------------------------------------------------------------------
@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    db = _get_db()
    if request.method == "POST":
        if not _validate_admin_csrf():
            abort(403)
        title = request.form.get("title", "").strip() or "Christmas Challenge 2026"
        starts_at = request.form.get("starts_at", "").strip() or "2026-12-01T00:00:00+05:30"
        closes_at = request.form.get("closes_at", "").strip() or "2026-12-25T23:59:59+05:30"
        require_invite = 1 if request.form.get("require_invite_code") == "1" else 0
        timeout_mins = max(1, min(120, int(request.form.get("active_timeout_minutes", 15) or 15)))

        db.execute(
            """
            UPDATE competition_settings
            SET title = ?, starts_at = ?, closes_at = ?, require_invite_code = ?, active_timeout_minutes = ?
            WHERE id = 1
            """,
            (title, starts_at, closes_at, require_invite, timeout_mins),
        )
        log_admin_audit(
            db,
            g.admin["id"],
            g.admin["username"],
            "update_settings",
            "competition_settings",
            "1",
            f"Updated title/dates (starts={starts_at}, closes={closes_at}, invite_req={require_invite}, timeout={timeout_mins}m)",
            "Competition settings updated",
        )
        db.commit()
        flash("Competition settings saved!", "success")
        return redirect(url_for("admin.settings"))

    comp = get_competition_settings(db)
    audit_logs = [
        dict(r) for r in db.execute("SELECT * FROM admin_audit_logs ORDER BY id DESC LIMIT 60").fetchall()
    ]
    return render_template("admin/settings.html", settings=comp, audit_logs=audit_logs)


# ---------------------------------------------------------------------------
# 12. DAILY GAME RELEASE MANAGER (15 DAYS - 15 GAMES)
# ---------------------------------------------------------------------------
@admin_bp.route("/releases")
@admin_required
def daily_releases():
    db = _get_db()
    settings = get_competition_settings(db)
    schedule_rows = get_daily_schedule_rows(db)
    all_games = [
        dict(r) for r in db.execute("SELECT * FROM games ORDER BY order_index ASC").fetchall()
    ]
    assigned_map = {
        r["game_id"]: r["day_number"] for r in schedule_rows if r["game_id"] is not None
    }
    status_counts = {s: 0 for s in VALID_RELEASE_STATUSES}
    for row in schedule_rows:
        status_counts[row["release_status"]] = status_counts.get(row["release_status"], 0) + 1

    return render_template(
        "admin/releases.html",
        schedule_rows=schedule_rows,
        all_games=all_games,
        assigned_map=assigned_map,
        status_counts=status_counts,
        auto_release_enabled=int(settings.get("auto_release_enabled", 0) or 0),
    )


@admin_bp.route("/releases/auto-policy", methods=["POST"])
@admin_required
def toggle_auto_release():
    if not _validate_admin_csrf():
        abort(403)
    db = _get_db()
    enabled = 1 if request.form.get("auto_release_enabled") == "1" else 0
    db.execute(
        "UPDATE competition_settings SET auto_release_enabled = ? WHERE id = 1",
        (enabled,),
    )
    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        "auto_release_policy",
        "competition_settings",
        "1",
        f"Set auto_release_enabled={enabled}",
        "Updated daily release automation policy",
    )
    db.commit()
    flash(
        "Automatic date-based release ENABLED for SCHEDULED games."
        if enabled
        else "Automatic release DISABLED (Manual Admin release only).",
        "success",
    )
    return redirect(url_for("admin.daily_releases"))


@admin_bp.route("/releases/<int:day_number>/save", methods=["POST"])
@admin_required
def save_daily_schedule(day_number: int):
    if not _validate_admin_csrf():
        abort(403)
    if day_number < 1 or day_number > 15:
        abort(404)

    db = _get_db()
    current = db.execute(
        "SELECT * FROM daily_game_schedule WHERE day_number = ?", (day_number,)
    ).fetchone()
    if not current:
        abort(404)

    raw_gid = request.form.get("game_id", "").strip()
    new_gid = int(raw_gid) if raw_gid.isdigit() else None
    scheduled_date = request.form.get("scheduled_date", "").strip()[:10]
    req_status = request.form.get("release_status", "").strip().upper()

    if new_gid is not None:
        game_row = db.execute("SELECT id, title FROM games WHERE id = ?", (new_gid,)).fetchone()
        if not game_row:
            flash("Selected game does not exist.", "error")
            return redirect(url_for("admin.daily_releases"))

        if current["release_status"] == "LIVE" and current["game_id"] != new_gid:
            flash(
                f"Day {day_number:02d} is currently LIVE. Unpublish or lock it before changing the assigned game.",
                "error",
            )
            return redirect(url_for("admin.daily_releases"))

        conflict = db.execute(
            "SELECT day_number FROM daily_game_schedule WHERE game_id = ? AND day_number != ?",
            (new_gid, day_number),
        ).fetchone()
        if conflict:
            flash(
                f"'{game_row['title']}' is already assigned to Day {conflict['day_number']:02d}. Each competition day must have at most one unique game.",
                "error",
            )
            return redirect(url_for("admin.daily_releases"))

    # Keep manual admin decisions in charge: Save Schedule NEVER auto-publishes to LIVE
    next_status = current["release_status"]
    if req_status in ("DRAFT", "SCHEDULED", "UNPUBLISHED", "LOCKED"):
        next_status = req_status
    elif next_status == "DRAFT" and new_gid is not None and scheduled_date:
        next_status = "SCHEDULED"

    now_iso = ist_now_iso()
    db.execute(
        """
        UPDATE daily_game_schedule
        SET game_id = ?, scheduled_date = ?, release_status = ?, updated_at = ?
        WHERE day_number = ?
        """,
        (new_gid, scheduled_date, next_status, now_iso, day_number),
    )
    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        "save_daily_schedule",
        "daily_game_schedule",
        f"day_{day_number:02d}",
        f"game_id={new_gid}, scheduled_date={scheduled_date}, status={next_status}",
        f"Saved Day {day_number:02d} schedule",
    )
    db.commit()
    flash(f"Saved schedule for Day {day_number:02d}.", "success")
    return redirect(url_for("admin.daily_releases"))


@admin_bp.route("/releases/<int:day_number>/action", methods=["POST"])
@admin_required
def daily_release_action(day_number: int):
    if not _validate_admin_csrf():
        abort(403)
    if day_number < 1 or day_number > 15:
        abort(404)

    db = _get_db()
    row = db.execute(
        """
        SELECT dgs.*, g.title AS game_title
        FROM daily_game_schedule dgs
        LEFT JOIN games g ON g.id = dgs.game_id
        WHERE dgs.day_number = ?
        """,
        (day_number,),
    ).fetchone()
    if not row:
        abort(404)

    action = request.form.get("action", "").strip().lower()
    now_iso = ist_now_iso()
    game_label = row["game_title"] or f"Day {day_number:02d}"

    if action in ("publish", "release_now"):
        if not row["game_id"]:
            flash(f"Assign a game to Day {day_number:02d} before publishing.", "error")
            return redirect(url_for("admin.daily_releases"))
        sched_date = row["scheduled_date"] or ist_now().strftime("%Y-%m-%d")
        db.execute(
            """
            UPDATE daily_game_schedule
            SET release_status = 'LIVE',
                scheduled_date = ?,
                published_at = ?,
                locked_at = '',
                updated_at = ?
            WHERE day_number = ?
            """,
            (sched_date, now_iso, now_iso, day_number),
        )
        msg = (
            f"Day {day_number:02d} ({game_label}) released early and is now LIVE!"
            if action == "release_now"
            else f"Day {day_number:02d} ({game_label}) is now LIVE for players!"
        )
    elif action == "unpublish":
        db.execute(
            """
            UPDATE daily_game_schedule
            SET release_status = 'UNPUBLISHED', updated_at = ?
            WHERE day_number = ?
            """,
            (now_iso, day_number),
        )
        msg = f"Day {day_number:02d} ({game_label}) unpublished and hidden from players."
    elif action == "lock":
        db.execute(
            """
            UPDATE daily_game_schedule
            SET release_status = 'LOCKED', locked_at = ?, updated_at = ?
            WHERE day_number = ?
            """,
            (now_iso, now_iso, day_number),
        )
        msg = f"Day {day_number:02d} ({game_label}) is now LOCKED (no longer playable)."
    elif action == "unlock":
        if not row["game_id"]:
            next_st = "DRAFT"
            pub_at = ""
        else:
            next_st = "LIVE"
            pub_at = row["published_at"] or now_iso
        db.execute(
            """
            UPDATE daily_game_schedule
            SET release_status = ?, published_at = ?, locked_at = '', updated_at = ?
            WHERE day_number = ?
            """,
            (next_st, pub_at, now_iso, day_number),
        )
        msg = f"Day {day_number:02d} ({game_label}) unlocked and set to {next_st}."
    else:
        flash("Unsupported release action.", "error")
        return redirect(url_for("admin.daily_releases"))

    log_admin_audit(
        db,
        g.admin["id"],
        g.admin["username"],
        f"daily_release_{action}",
        "daily_game_schedule",
        f"day_{day_number:02d}",
        f"action={action}, game={game_label}",
        msg,
    )
    db.commit()
    flash(msg, "success")
    return redirect(url_for("admin.daily_releases"))
