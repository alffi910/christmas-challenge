"""SQLite database initialization, migrations, IST helpers, scoring & analytics queries."""

import base64
import hashlib
import hmac
import json
import os
import re
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

from challenge_data import ACHIEVEMENTS, AVATARS, CHALLENGES_SEED, FUN_MESSAGES, GAME_PUZZLES_SEED
from cinema_data import CINEMA_QUESTIONS_SEED

DB_PATH = Path(__file__).resolve().parent / "db.sqlite3"
AVATAR_MAP = {a["id"]: a for a in AVATARS}
IST = timezone(timedelta(hours=5, minutes=30))
_INIT_LOCK = threading.Lock()
_DB_INITIALIZED = False

POSTGRES_SEQUENCE_TABLES = (
    "users",
    "admin_users",
    "challenges",
    "games",
    "questions",
    "attempts",
    "game_attempts",
    "scores",
    "player_activity",
    "invitation_codes",
    "admin_audit_logs",
    "cinema_questions",
    "daily_game_schedule",
    "game_puzzles",
)


def is_vercel_env() -> bool:
    return bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))


def get_database_url() -> str:
    for key in ("DATABASE_URL", "POSTGRES_URL", "POSTGRES_PRISMA_URL", "POSTGRES_URL_NON_POOLING"):
        val = (os.environ.get(key) or "").strip()
        if val:
            if val.startswith("postgres://"):
                val = "postgresql://" + val[len("postgres://"):]
            if (
                val.startswith("postgresql://")
                and "sslmode=" not in val.lower()
                and "@localhost" not in val.lower()
                and "@127.0.0.1" not in val.lower()
            ):
                sep = "&" if "?" in val else "?"
                val = f"{val}{sep}sslmode=require"
            return val
    return ""


def is_postgres_mode() -> bool:
    url = get_database_url().lower()
    return url.startswith("postgresql://") or url.startswith("postgres://")


def get_db_backend_name() -> str:
    return "postgresql" if is_postgres_mode() else "sqlite"


def _translate_sql_to_postgres(sql: str) -> tuple[str, bool]:
    """Translate SQLite '?' placeholders, INSERT OR IGNORE, and RETURNING id for PostgreSQL."""
    out = []
    in_single = False
    in_double = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'" and not in_double:
            out.append(ch)
            if in_single and i + 1 < n and sql[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            in_single = not in_single
        elif ch == '"' and not in_single:
            out.append(ch)
            in_double = not in_double
        elif ch == "?" and not in_single and not in_double:
            out.append("%s")
        elif ch == "%" and not in_single and not in_double:
            out.append("%%")
        else:
            out.append(ch)
        i += 1

    translated = "".join(out).strip().rstrip(";")
    is_or_ignore = bool(re.match(r"^\s*INSERT\s+OR\s+IGNORE\s+INTO\b", translated, re.IGNORECASE))
    if is_or_ignore:
        translated = re.sub(
            r"^\s*INSERT\s+OR\s+IGNORE\s+INTO\b",
            "INSERT INTO",
            translated,
            count=1,
            flags=re.IGNORECASE,
        )
        if "ON CONFLICT" not in translated.upper():
            translated = f"{translated} ON CONFLICT DO NOTHING"
        return translated, False

    is_plain_insert = bool(re.match(r"^\s*INSERT\s+INTO\b", translated, re.IGNORECASE))
    if is_plain_insert and "RETURNING" not in translated.upper() and "ON CONFLICT" not in translated.upper():
        return f"{translated} RETURNING id", True

    return translated, False


def _coerce_pg_value(val):
    if isinstance(val, Decimal):
        return int(val) if val == val.to_integral_value() else float(val)
    return val


def _coerce_pg_row(row):
    if row is None:
        return None
    return {k: _coerce_pg_value(v) for k, v in dict(row).items()}


class PostgresCursorWrapper:
    """SQLite-compatible cursor facade backed by psycopg / psycopg2."""

    def __init__(self, driver_name: str, raw_cursor):
        self._driver = driver_name
        self._cur = raw_cursor
        self.lastrowid = None
        self._cached_rows = None
        self._cached_one = None

    def fetchone(self):
        if self._cached_one is not None:
            row = self._cached_one
            self._cached_one = None
            return row
        if self._cached_rows is not None:
            return self._cached_rows.pop(0) if self._cached_rows else None
        return _coerce_pg_row(self._cur.fetchone())

    def fetchall(self):
        if self._cached_rows is not None:
            rows = self._cached_rows
            self._cached_rows = []
            return rows
        return [_coerce_pg_row(r) for r in self._cur.fetchall()]

    def close(self):
        try:
            self._cur.close()
        except Exception:
            pass


class PostgresConnectionWrapper:
    """SQLite-compatible connection facade for PostgreSQL serverless/persistent DBs."""

    backend = "postgresql"

    def __init__(self, db_url: str):
        self._driver = None
        self._conn = None
        try:
            import psycopg
            from psycopg.rows import dict_row

            self._driver = "psycopg"
            # Disable auto-prepared statements so Neon PgBouncer transaction poolers never collide
            self._conn = psycopg.connect(
                db_url,
                row_factory=dict_row,
                connect_timeout=10,
                prepare_threshold=None,
            )
        except ImportError as exc:
            try:
                import psycopg2
                import psycopg2.extras

                self._driver = "psycopg2"
                self._conn = psycopg2.connect(
                    db_url, cursor_factory=psycopg2.extras.RealDictCursor, connect_timeout=10
                )
            except ImportError:
                raise RuntimeError(
                    "psycopg 3 driver is not installed. Ensure psycopg[binary]>=3.2,<4.0 is in requirements.txt."
                ) from exc

    def _raw_cursor(self):
        return self._conn.cursor()

    def execute(self, sql: str, params=()):
        pg_sql, want_id = _translate_sql_to_postgres(sql)
        cur = self._raw_cursor()
        wrapper = PostgresCursorWrapper(self._driver, cur)
        cur.execute(pg_sql, tuple(params) if params is not None else ())
        if want_id:
            try:
                row = cur.fetchone()
                wrapper.lastrowid = row["id"] if row and "id" in row else None
            except Exception:
                wrapper.lastrowid = None
        return wrapper

    def executescript(self, script_sql: str):
        pg_script = re.sub(
            r"\bINTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT\b",
            "SERIAL PRIMARY KEY",
            script_sql,
            flags=re.IGNORECASE,
        )
        statements = [s.strip() for s in pg_script.split(";") if s.strip()]
        for stmt in statements:
            self.execute(stmt)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        try:
            self._conn.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type:
            self.rollback()
        else:
            self.commit()
        self.close()


def ist_now() -> datetime:
    return datetime.now(IST)


def ist_now_iso() -> str:
    return ist_now().strftime("%Y-%m-%d %H:%M:%S")


def format_ist(ts_str: str | None) -> str:
    """Format stored timestamp strings cleanly in Indian Standard Time (IST)."""
    if not ts_str:
        return "—"
    raw = str(ts_str).strip()
    try:
        # Handle ISO strings with timezone offset (e.g. 2026-12-25T23:59:59+05:30)
        if "T" in raw or "+" in raw or raw.endswith("Z"):
            norm = raw.replace("Z", "+00:00")
            dt = datetime.fromisoformat(norm)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=IST)
            else:
                dt = dt.astimezone(IST)
            return dt.strftime("%d %b %Y, %I:%M:%S %p IST")
        # Legacy Django auth_user UTC timestamps often include microseconds
        if "." in raw:
            dt = datetime.strptime(raw.split(".")[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            return dt.astimezone(IST).strftime("%d %b %Y, %I:%M:%S %p IST")
        dt = datetime.strptime(raw[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
        return dt.strftime("%d %b %Y, %I:%M:%S %p IST")
    except Exception:
        return raw


def get_connection():
    """Return PostgreSQL connection in production/when DATABASE_URL is set, or SQLite locally."""
    db_url = get_database_url()
    if db_url:
        return PostgresConnectionWrapper(db_url)
    if is_vercel_env():
        raise RuntimeError(
            "DATABASE_URL is not set in Vercel Environment Variables. Configure a persistent PostgreSQL database (Neon, Supabase, or Vercel Postgres)."
        )
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def verify_password(stored_hash: str, password: str) -> bool:
    """Verify Werkzeug hashes or legacy Django pbkdf2_sha256 hashes."""
    if not stored_hash or not password:
        return False
    if stored_hash.startswith("pbkdf2_sha256$"):
        parts = stored_hash.split("$", 3)
        if len(parts) != 4:
            return False
        _, iterations_str, salt, expected_b64 = parts
        try:
            iterations = int(iterations_str)
        except ValueError:
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
        computed_b64 = base64.b64encode(dk).decode("ascii")
        return hmac.compare_digest(computed_b64, expected_b64)
    return check_password_hash(stored_hash, password)


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def _ensure_column(conn, table: str, column: str, definition: str) -> None:
    if getattr(conn, "backend", "sqlite") == "postgresql":
        cols = {
            r["name"]
            for r in conn.execute(
                "SELECT column_name AS name FROM information_schema.columns WHERE table_schema = current_schema() AND table_name = ?",
                (table,),
            ).fetchall()
        }
    else:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _sync_postgres_sequences(conn) -> None:
    if getattr(conn, "backend", "sqlite") != "postgresql":
        return
    for tbl in POSTGRES_SEQUENCE_TABLES:
        row = conn.execute(f"SELECT MAX(id) AS mx FROM {tbl}").fetchone()
        max_id = row["mx"] if row else None
        if max_id is not None:
            conn.execute(
                f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), ?, true)",
                (int(max_id),),
            )
        else:
            conn.execute(f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), 1, false)")


def ensure_db_initialized() -> None:
    """Thread-safe one-time schema & seed check per process (safe on Vercel serverless)."""
    global _DB_INITIALIZED
    if _DB_INITIALIZED:
        return
    with _INIT_LOCK:
        if _DB_INITIALIZED:
            return
        init_db()
        _DB_INITIALIZED = True


def ensure_schema_only(conn) -> None:
    """Create tables and run column migrations cleanly without populating default seed rows."""
    conn.executescript(
        """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                display_name TEXT NOT NULL,
                email TEXT DEFAULT '',
                password_hash TEXT NOT NULL,
                avatar_id TEXT DEFAULT 'crown-elf',
                is_admin INTEGER DEFAULT 0,
                is_blocked INTEGER DEFAULT 0,
                blocked_reason TEXT DEFAULT '',
                last_login_at TEXT DEFAULT '',
                last_active_at TEXT DEFAULT '',
                invitation_code TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admin_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                last_login_at TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS challenges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                order_index INTEGER NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                game_type TEXT NOT NULL,
                short_desc TEXT NOT NULL,
                max_points INTEGER NOT NULL,
                icon TEXT NOT NULL,
                gradient TEXT NOT NULL,
                accent TEXT NOT NULL,
                is_active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS games (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                order_index INTEGER NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                game_type TEXT NOT NULL,
                short_desc TEXT NOT NULL,
                max_points INTEGER NOT NULL DEFAULT 100,
                icon TEXT NOT NULL,
                gradient TEXT NOT NULL,
                accent TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                challenge_id INTEGER NOT NULL,
                prompt TEXT NOT NULL,
                option_a TEXT NOT NULL,
                option_b TEXT NOT NULL,
                option_c TEXT DEFAULT '',
                option_d TEXT DEFAULT '',
                correct_option TEXT NOT NULL,
                explanation TEXT DEFAULT '',
                FOREIGN KEY (challenge_id) REFERENCES challenges(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                challenge_id INTEGER NOT NULL,
                points_earned INTEGER NOT NULL,
                correct_count INTEGER NOT NULL,
                total_count INTEGER NOT NULL,
                duration_seconds INTEGER DEFAULT 0,
                completed_at TEXT NOT NULL,
                UNIQUE (user_id, challenge_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (challenge_id) REFERENCES challenges(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS game_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt_token TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                game_id INTEGER NOT NULL,
                attempt_number INTEGER NOT NULL DEFAULT 1,
                started_at TEXT NOT NULL,
                completed_at TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'in_progress',
                score_obtained INTEGER NOT NULL DEFAULT 0,
                max_score INTEGER NOT NULL DEFAULT 100,
                correct_answers INTEGER NOT NULL DEFAULT 0,
                wrong_answers INTEGER NOT NULL DEFAULT 0,
                speed_bonus INTEGER NOT NULL DEFAULT 0,
                time_spent_seconds INTEGER NOT NULL DEFAULT 0,
                is_suspicious INTEGER NOT NULL DEFAULT 0,
                review_note TEXT DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                game_id INTEGER NOT NULL,
                points INTEGER NOT NULL DEFAULT 0,
                best_attempt_id INTEGER,
                completion_time_seconds INTEGER NOT NULL DEFAULT 0,
                admin_adjusted INTEGER NOT NULL DEFAULT 0,
                adjustment_reason TEXT DEFAULT '',
                updated_at TEXT NOT NULL,
                UNIQUE (user_id, game_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE,
                FOREIGN KEY (best_attempt_id) REFERENCES game_attempts(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS player_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT NOT NULL,
                event_type TEXT NOT NULL,
                game_id INTEGER,
                game_title TEXT DEFAULT '',
                details TEXT DEFAULT '',
                ip_address TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS invitation_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                label TEXT DEFAULT '',
                max_uses INTEGER NOT NULL DEFAULT 0,
                used_count INTEGER NOT NULL DEFAULT 0,
                is_active INTEGER NOT NULL DEFAULT 1,
                expires_at TEXT DEFAULT '',
                created_by TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admin_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER NOT NULL,
                admin_username TEXT NOT NULL,
                action_type TEXT NOT NULL,
                target_type TEXT NOT NULL,
                target_id TEXT DEFAULT '',
                details TEXT DEFAULT '',
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (admin_id) REFERENCES admin_users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS competition_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                title TEXT NOT NULL,
                starts_at TEXT DEFAULT '2026-12-01T00:00:00+05:30',
                closes_at TEXT NOT NULL,
                winner_username TEXT DEFAULT '',
                winner_note TEXT DEFAULT '',
                is_announced INTEGER DEFAULT 0,
                require_invite_code INTEGER DEFAULT 0,
                active_timeout_minutes INTEGER DEFAULT 15
            );

            CREATE TABLE IF NOT EXISTS cinema_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id INTEGER NOT NULL,
                mode TEXT NOT NULL,
                title_hint TEXT DEFAULT '',
                prompt TEXT NOT NULL,
                media_url TEXT DEFAULT '',
                media_type TEXT NOT NULL DEFAULT 'image',
                fallback_badge TEXT DEFAULT '🎬',
                fallback_tagline TEXT DEFAULT '',
                option_a TEXT NOT NULL,
                option_b TEXT NOT NULL,
                option_c TEXT NOT NULL,
                option_d TEXT NOT NULL,
                correct_option TEXT NOT NULL,
                explanation TEXT DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS daily_game_schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_number INTEGER UNIQUE NOT NULL CHECK (day_number BETWEEN 1 AND 15),
                game_id INTEGER UNIQUE,
                scheduled_date TEXT NOT NULL DEFAULT '',
                release_status TEXT NOT NULL DEFAULT 'DRAFT'
                    CHECK (release_status IN ('DRAFT', 'SCHEDULED', 'LIVE', 'LOCKED', 'UNPUBLISHED')),
                published_at TEXT DEFAULT '',
                locked_at TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS game_puzzles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id INTEGER NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 1,
                title TEXT NOT NULL,
                difficulty TEXT NOT NULL DEFAULT 'Hard',
                prompt TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                solution_json TEXT NOT NULL,
                explanation TEXT DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
            FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
        );
        """
    )

    # Safe column migrations for pre-existing tables
    _ensure_column(conn, "users", "is_blocked", "INTEGER DEFAULT 0")
    _ensure_column(conn, "users", "blocked_reason", "TEXT DEFAULT ''")
    _ensure_column(conn, "users", "last_login_at", "TEXT DEFAULT ''")
    _ensure_column(conn, "users", "last_active_at", "TEXT DEFAULT ''")
    _ensure_column(conn, "users", "invitation_code", "TEXT DEFAULT ''")

    _ensure_column(conn, "games", "arena_zone", "TEXT NOT NULL DEFAULT 'quiz'")
    _ensure_column(conn, "games", "is_official", "INTEGER NOT NULL DEFAULT 1")
    _ensure_column(conn, "games", "config_json", "TEXT DEFAULT '{}'")
    _ensure_column(conn, "games", "difficulty", "TEXT NOT NULL DEFAULT 'Medium'")
    _ensure_column(conn, "challenges", "arena_zone", "TEXT NOT NULL DEFAULT 'quiz'")
    _ensure_column(conn, "challenges", "is_official", "INTEGER NOT NULL DEFAULT 1")
    _ensure_column(conn, "challenges", "difficulty", "TEXT NOT NULL DEFAULT 'Medium'")

    _ensure_column(conn, "game_attempts", "game_type", "TEXT DEFAULT ''")
    _ensure_column(conn, "game_attempts", "distance_travelled", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(conn, "game_attempts", "gifts_collected", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(conn, "game_attempts", "coins_collected", "INTEGER NOT NULL DEFAULT 0")
    _ensure_column(conn, "game_attempts", "level_reached", "INTEGER NOT NULL DEFAULT 1")

    _ensure_column(conn, "competition_settings", "starts_at", "TEXT DEFAULT '2026-12-01T00:00:00+05:30'")
    _ensure_column(conn, "competition_settings", "require_invite_code", "INTEGER DEFAULT 0")
    _ensure_column(conn, "competition_settings", "active_timeout_minutes", "INTEGER DEFAULT 15")
    _ensure_column(conn, "competition_settings", "auto_release_enabled", "INTEGER NOT NULL DEFAULT 0")


def init_db() -> None:
    """Create/upgrade SQLite or PostgreSQL tables safely while preserving existing records."""
    conn = get_connection()
    try:
        ensure_schema_only(conn)

        # Preserve legacy Django auth_user records when migrating locally from SQLite
        if getattr(conn, "backend", "sqlite") == "sqlite":
            has_auth_user = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='auth_user'"
            ).fetchone()
            if has_auth_user:
                legacy_users = conn.execute(
                    "SELECT username, first_name, email, password, is_superuser, date_joined FROM auth_user"
                ).fetchall()
                for row in legacy_users:
                    display = (row["first_name"] or "").strip() or row["username"]
                    created = row["date_joined"] or ist_now_iso()
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO users (username, display_name, email, password_hash, avatar_id, is_admin, created_at)
                        VALUES (?, ?, ?, ?, 'santa-knight', ?, ?)
                        """,
                        (row["username"], display, row["email"] or "", row["password"], int(row["is_superuser"] or 0), created),
                    )

        # Seed secret owner admin account from environment variables ONLY if admin_users table is empty
        admin_cnt = conn.execute("SELECT COUNT(*) AS c FROM admin_users").fetchone()["c"]
        if admin_cnt == 0:
            owner_user = (os.environ.get("CHRISTMAS_ADMIN_USER") or "xmas_owner").strip().lower()
            owner_pass = (os.environ.get("CHRISTMAS_ADMIN_PASS") or "").strip()
            if owner_pass:
                conn.execute(
                    """
                    INSERT INTO admin_users (username, display_name, password_hash, is_active, created_at)
                    VALUES (?, 'Tournament Owner', ?, 1, ?)
                    """,
                    (owner_user, hash_password(owner_pass), ist_now_iso()),
                )

        # Seed competition settings
        conn.execute(
            """
            INSERT OR IGNORE INTO competition_settings
                (id, title, starts_at, closes_at, winner_username, winner_note, is_announced, require_invite_code, active_timeout_minutes)
            VALUES
                (1, 'Christmas Challenge 2026', '2026-12-01T00:00:00+05:30', '2026-12-25T23:59:59+05:30', '',
                 'Grand Champion earns the Artisan Christmas Celebration Cake!', 0, 0, 15)
            """
        )

        # Fast-path skip on PostgreSQL serverless cold starts once all seed counts are already present
        if getattr(conn, "backend", "sqlite") == "postgresql":
            counts = conn.execute(
                """
                SELECT (SELECT COUNT(*) FROM games) AS g,
                       (SELECT COUNT(*) FROM cinema_questions) AS cq,
                       (SELECT COUNT(*) FROM game_puzzles) AS pz,
                       (SELECT COUNT(*) FROM daily_game_schedule) AS sc,
                       (SELECT COUNT(*) FROM invitation_codes) AS iv
                """
            ).fetchone()
            if (
                counts
                and counts["g"] >= len(CHALLENGES_SEED)
                and counts["cq"] >= len(CINEMA_QUESTIONS_SEED)
                and counts["pz"] >= len(GAME_PUZZLES_SEED)
                and counts["sc"] >= 15
                and counts["iv"] >= 1
            ):
                conn.commit()
                return

        # Seed / sync all official & bonus games (supports 15 official = 1,500 max + bonus games)
        for item in CHALLENGES_SEED:
            arena_zone = item.get("arena_zone", "quiz")
            is_official = int(item.get("is_official", 1))
            cfg_json = json.dumps(item.get("config", {}))
            diff_val = item.get("difficulty", "Hard" if item["order_index"] >= 18 else "Medium")

            existing = conn.execute("SELECT id FROM challenges WHERE slug = ?", (item["slug"],)).fetchone()
            if existing:
                challenge_id = existing["id"]
                conn.execute(
                    """
                    UPDATE challenges
                    SET order_index=?, title=?, category=?, arena_zone=?, is_official=?, game_type=?, short_desc=?, max_points=?, icon=?, gradient=?, accent=?
                    WHERE id=?
                    """,
                    (
                        item["order_index"],
                        item["title"],
                        item["category"],
                        arena_zone,
                        is_official,
                        item["game_type"],
                        item["short_desc"],
                        item["max_points"],
                        item["icon"],
                        item["gradient"],
                        item["accent"],
                        challenge_id,
                    ),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO challenges (slug, order_index, title, category, arena_zone, is_official, game_type, short_desc, max_points, icon, gradient, accent, difficulty, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        item["slug"],
                        item["order_index"],
                        item["title"],
                        item["category"],
                        arena_zone,
                        is_official,
                        item["game_type"],
                        item["short_desc"],
                        item["max_points"],
                        item["icon"],
                        item["gradient"],
                        item["accent"],
                        diff_val,
                    ),
                )
                challenge_id = cur.lastrowid

            # Mirror into games table preserving exact ID & admin-edited config/difficulty/status
            existing_game = conn.execute("SELECT id, config_json, difficulty FROM games WHERE id = ?", (challenge_id,)).fetchone()
            if existing_game:
                keep_cfg = existing_game["config_json"] if existing_game["config_json"] not in (None, "", "{}") else cfg_json
                keep_diff = existing_game["difficulty"] if existing_game["difficulty"] not in (None, "") else diff_val
                if item["order_index"] >= 18 and existing_game["difficulty"] == "Medium":
                    keep_diff = diff_val
                conn.execute(
                    """
                    UPDATE games
                    SET slug=?, order_index=?, title=?, category=?, arena_zone=?, is_official=?, game_type=?, short_desc=?, max_points=?, icon=?, gradient=?, accent=?, config_json=?, difficulty=?
                    WHERE id=?
                    """,
                    (
                        item["slug"],
                        item["order_index"],
                        item["title"],
                        item["category"],
                        arena_zone,
                        is_official,
                        item["game_type"],
                        item["short_desc"],
                        item["max_points"],
                        item["icon"],
                        item["gradient"],
                        item["accent"],
                        keep_cfg,
                        keep_diff,
                        challenge_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO games (id, slug, order_index, title, category, arena_zone, is_official, game_type, short_desc, max_points, icon, gradient, accent, config_json, difficulty, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        challenge_id,
                        item["slug"],
                        item["order_index"],
                        item["title"],
                        item["category"],
                        arena_zone,
                        is_official,
                        item["game_type"],
                        item["short_desc"],
                        item["max_points"],
                        item["icon"],
                        item["gradient"],
                        item["accent"],
                        cfg_json,
                        diff_val,
                    ),
                )

            # Append missing questions without deleting existing ones
            if item["questions"]:
                existing_prompts = {
                    r["prompt"]
                    for r in conn.execute(
                        "SELECT prompt FROM questions WHERE challenge_id = ?", (challenge_id,)
                    ).fetchall()
                }
                for q in item["questions"]:
                    if q["prompt"] not in existing_prompts:
                        conn.execute(
                            """
                            INSERT INTO questions (challenge_id, prompt, option_a, option_b, option_c, option_d, correct_option, explanation)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                challenge_id,
                                q["prompt"],
                                q["option_a"],
                                q["option_b"],
                                q["option_c"],
                                q["option_d"],
                                q["correct_option"],
                                q["explanation"],
                            ),
                        )

        # Seed Malayalam Cinema questions idempotently
        slug_to_id = {
            r["slug"]: r["id"] for r in conn.execute("SELECT id, slug FROM games").fetchall()
        }
        now_ts = ist_now_iso()
        for cq in CINEMA_QUESTIONS_SEED:
            gid = slug_to_id.get(cq["game_slug"])
            if not gid:
                continue
            exists_cq = conn.execute(
                "SELECT id FROM cinema_questions WHERE game_id = ? AND prompt = ?",
                (gid, cq["prompt"]),
            ).fetchone()
            if not exists_cq:
                conn.execute(
                    """
                    INSERT INTO cinema_questions
                        (game_id, mode, title_hint, prompt, media_url, media_type, fallback_badge, fallback_tagline,
                         option_a, option_b, option_c, option_d, correct_option, explanation, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (
                        gid,
                        cq["mode"],
                        cq["title_hint"],
                        cq["prompt"],
                        cq["media_url"],
                        cq["media_type"],
                        cq["fallback_badge"],
                        cq["fallback_tagline"],
                        cq["option_a"],
                        cq["option_b"],
                        cq["option_c"],
                        cq["option_d"],
                        cq["correct_option"],
                        cq["explanation"],
                        now_ts,
                    ),
                )

        # Seed custom puzzles/cases/rooms for Games 11-14 idempotently
        for pz in GAME_PUZZLES_SEED:
            gid = slug_to_id.get(pz["game_slug"])
            if not gid:
                continue
            exists_pz = conn.execute(
                "SELECT id FROM game_puzzles WHERE game_id = ? AND title = ?",
                (gid, pz["title"]),
            ).fetchone()
            if not exists_pz:
                conn.execute(
                    """
                    INSERT INTO game_puzzles
                        (game_id, sort_order, title, difficulty, prompt, payload_json, solution_json, explanation, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (
                        gid,
                        pz["sort_order"],
                        pz["title"],
                        pz["difficulty"],
                        pz["prompt"],
                        json.dumps(pz["payload"]),
                        json.dumps(pz["solution"]),
                        pz.get("explanation", ""),
                        now_ts,
                    ),
                )

        # Backfill legacy attempts into game_attempts & scores if needed
        old_attempts = conn.execute("SELECT * FROM attempts").fetchall()
        for old in old_attempts:
            has_score = conn.execute(
                "SELECT id FROM scores WHERE user_id = ? AND game_id = ?",
                (old["user_id"], old["challenge_id"]),
            ).fetchone()
            if not has_score:
                token = f"legacy-{old['id']}-{uuid.uuid4().hex[:8]}"
                wrong = max(0, int(old["total_count"]) - int(old["correct_count"]))
                cur_ga = conn.execute(
                    """
                    INSERT INTO game_attempts
                        (attempt_token, user_id, game_id, attempt_number, started_at, completed_at, status,
                         score_obtained, max_score, correct_answers, wrong_answers, speed_bonus, time_spent_seconds)
                    VALUES (?, ?, ?, 1, ?, ?, 'completed', ?, 100, ?, ?, 0, ?)
                    """,
                    (
                        token,
                        old["user_id"],
                        old["challenge_id"],
                        old["completed_at"],
                        old["completed_at"],
                        min(100, int(old["points_earned"])),
                        old["correct_count"],
                        wrong,
                        old["duration_seconds"] or 0,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO scores (user_id, game_id, points, best_attempt_id, completion_time_seconds, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        old["user_id"],
                        old["challenge_id"],
                        min(100, int(old["points_earned"])),
                        cur_ga.lastrowid,
                        old["duration_seconds"] or 0,
                        old["completed_at"],
                    ),
                )

        # Seed default invitation code if none exist
        inv_cnt = conn.execute("SELECT COUNT(*) AS c FROM invitation_codes").fetchone()["c"]
        if inv_cnt == 0:
            conn.execute(
                """
                INSERT INTO invitation_codes (code, label, max_uses, used_count, is_active, expires_at, created_by, created_at)
                VALUES ('XMAS2026', 'Festive Open Invite', 100, 0, 1, '2026-12-25 23:59:59', 'system', ?)
                """,
                (ist_now_iso(),),
            )

        # Seed 15-day release schedule idempotently (do NOT auto-publish all 15 games)
        sched_cnt = conn.execute("SELECT COUNT(*) AS c FROM daily_game_schedule").fetchone()["c"]
        if sched_cnt == 0:
            seed_games = conn.execute(
                "SELECT id FROM games WHERE is_active = 1 ORDER BY is_official DESC, order_index ASC LIMIT 15"
            ).fetchall()
            base_date = datetime(2026, 12, 4, tzinfo=IST).date()
            now_sched = ist_now_iso()
            for day_num in range(1, 16):
                gid = seed_games[day_num - 1]["id"] if day_num - 1 < len(seed_games) else None
                sched_date = (base_date + timedelta(days=day_num - 1)).strftime("%Y-%m-%d")
                if day_num == 1 and gid is not None:
                    rel_status = "LIVE"
                    pub_at = now_sched
                elif day_num <= 11:
                    rel_status = "SCHEDULED"
                    pub_at = ""
                else:
                    rel_status = "DRAFT"
                    pub_at = ""
                conn.execute(
                    """
                    INSERT INTO daily_game_schedule
                        (day_number, game_id, scheduled_date, release_status, published_at, locked_at, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, '', ?, ?)
                    """,
                    (day_num, gid, sched_date, rel_status, pub_at, now_sched, now_sched),
                )

        _sync_postgres_sequences(conn)
        conn.commit()
    finally:
        conn.close()


def log_activity(
    conn: sqlite3.Connection,
    user_id: int | None,
    username: str,
    event_type: str,
    game_id: int | None = None,
    game_title: str = "",
    details: str = "",
    ip_address: str = "",
) -> None:
    conn.execute(
        """
        INSERT INTO player_activity (user_id, username, event_type, game_id, game_title, details, ip_address, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, username, event_type, game_id, game_title, details, ip_address, ist_now_iso()),
    )


def log_admin_audit(
    conn: sqlite3.Connection,
    admin_id: int,
    admin_username: str,
    action_type: str,
    target_type: str,
    target_id: str,
    details: str,
    reason: str,
) -> None:
    conn.execute(
        """
        INSERT INTO admin_audit_logs (admin_id, admin_username, action_type, target_type, target_id, details, reason, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (admin_id, admin_username, action_type, target_type, str(target_id), details, reason, ist_now_iso()),
    )


def compute_speed_bonus(duration_seconds: int, earned_base: int) -> int:
    """Award up to +5 speed bonus when valid answers are earned quickly."""
    if earned_base <= 0 or duration_seconds <= 0:
        return 0
    if duration_seconds <= 45:
        return 5
    if duration_seconds <= 90:
        return 3
    if duration_seconds <= 140:
        return 1
    return 0


def compute_quiz_score(correct_count: int, total_count: int, duration_seconds: int, max_points: int = 100) -> tuple[int, int]:
    """Correct=+10 pts, Wrong=0 pts, Speed bonus<=+5, total strictly capped at max_points (100)."""
    base = max(0, correct_count) * 10
    bonus = compute_speed_bonus(duration_seconds, base)
    total = min(max_points, base + bonus)
    actual_bonus = max(0, total - min(max_points, base))
    return total, actual_bonus


def compute_minigame_score(raw_score: int, duration_seconds: int, max_points: int = 100) -> tuple[int, int]:
    """Validate mini-game score server-side with <=+5 speed bonus and 100-point cap."""
    base = max(0, min(max_points, int(raw_score)))
    bonus = compute_speed_bonus(duration_seconds, base)
    total = min(max_points, base + bonus)
    actual_bonus = max(0, total - base)
    return total, actual_bonus


def compute_arcade_telemetry_score(
    game_type: str, telemetry: dict, duration_seconds: int, config: dict | None = None, max_points: int = 100
) -> tuple[int, int, int, int, int, bool]:
    """Server-side authoritative calculation & anti-cheat validation for HTML5 Arcade games.
    Returns: (total_score, speed_bonus, distance, gifts, level_reached, is_suspicious)
    """
    cfg = config or {}
    dur = max(1, int(duration_seconds or 1))
    dist = max(0, int(telemetry.get("distance_m", 0) or 0))
    gifts = max(0, int(telemetry.get("gifts_collected", 0) or 0))
    coins = max(0, int(telemetry.get("coins_collected", 0) or 0))
    bricks = max(0, int(telemetry.get("bricks_broken", 0) or 0))
    levels = max(1, int(telemetry.get("levels_cleared", 0) or 0) + 1)
    finished = bool(telemetry.get("finished_course", False))
    suspicious = False

    if game_type == "hill_rider":
        target = max(400, int(cfg.get("target_distance", 1200)))
        max_plausible_dist = dur * 55 + 120
        if dist > max_plausible_dist or gifts > 30:
            suspicious = True
            dist = min(dist, max_plausible_dist)
            gifts = min(gifts, 20)
        dist_pts = min(65, int(round((min(dist, target) / target) * 65)))
        collect_pts = min(30, gifts * 3 + coins)
        base = min(95, dist_pts + collect_pts + (5 if finished else 0))
        bonus = 5 if (finished and dur <= 55) else (3 if (finished and dur <= 85) else 0)
        total = min(max_points, base + bonus)
        return total, max(0, total - base), dist, gifts, 1, suspicious

    if game_type == "santa_jump":
        target = max(300, int(cfg.get("target_distance", 900)))
        max_plausible_dist = dur * 45 + 90
        if dist > max_plausible_dist or gifts > 35:
            suspicious = True
            dist = min(dist, max_plausible_dist)
            gifts = min(gifts, 25)
        dist_pts = min(60, int(round((min(dist, target) / target) * 60)))
        collect_pts = min(35, gifts * 4 + coins * 2)
        base = min(95, dist_pts + collect_pts)
        bonus = 5 if (dist >= target and dur <= 50) else (2 if base >= 50 and dur <= 60 else 0)
        total = min(max_points, base + bonus)
        return total, max(0, total - base), dist, gifts, 1, suspicious

    if game_type == "gift_breaker":
        levels_cleared = max(0, min(3, int(telemetry.get("levels_cleared", 0) or 0)))
        if bricks > 90 or (levels_cleared >= 3 and dur < 8):
            suspicious = True
            bricks = min(bricks, 72)
        brick_pts = min(70, bricks * 2)
        level_pts = min(25, levels_cleared * 9)
        base = min(95, brick_pts + level_pts)
        bonus = 5 if (levels_cleared >= 3 and dur <= 75) else (3 if levels_cleared >= 2 and dur <= 90 else 0)
        total = min(max_points, base + bonus)
        return total, max(0, total - base), bricks, gifts or bricks, max(1, levels_cleared + (1 if levels_cleared < 3 else 0)), suspicious

    if game_type == "impossible_reflex":
        rounds_total = max(1, min(30, int(telemetry.get("rounds_total", 16) or 16)))
        rounds_correct = max(0, min(rounds_total, int(telemetry.get("rounds_correct", 0) or 0)))
        avg_rx = max(0, int(telemetry.get("avg_reaction_ms", 1800) or 1800))
        best_streak = max(0, min(rounds_total, int(telemetry.get("best_streak", 0) or 0)))
        if (rounds_correct >= 8 and avg_rx > 0 and avg_rx < 75) or (rounds_correct >= rounds_total and dur < 6):
            suspicious = True
        acc_pts = int(round((rounds_correct / rounds_total) * 80))
        streak_pts = min(15, best_streak * 2)
        rx_bonus = 5 if (rounds_correct >= 12 and 120 <= avg_rx <= 850) else (3 if (rounds_correct >= 10 and avg_rx <= 1250) else 0)
        base = min(95, acc_pts + streak_pts)
        total = min(max_points, base + rx_bonus)
        return total, max(0, total - base), avg_rx, rounds_correct, best_streak, suspicious

    # Fallback for catcher / other skill games
    total, bonus = compute_minigame_score(int(telemetry.get("score", 0) or 0), dur, max_points)
    return total, bonus, dist, gifts, 1, dur < 3 and total >= 80


def get_competition_settings(conn: sqlite3.Connection) -> dict:
    row = conn.execute("SELECT * FROM competition_settings WHERE id = 1").fetchone()
    if row:
        return dict(row)
    return {
        "title": "Christmas Challenge 2026",
        "starts_at": "2026-12-01T00:00:00+05:30",
        "closes_at": "2026-12-25T23:59:59+05:30",
        "winner_username": "",
        "winner_note": "Grand Champion earns the Artisan Christmas Celebration Cake!",
        "is_announced": 0,
        "require_invite_code": 0,
        "active_timeout_minutes": 15,
        "auto_release_enabled": 0,
    }


VALID_RELEASE_STATUSES = ("DRAFT", "SCHEDULED", "LIVE", "LOCKED", "UNPUBLISHED")


def apply_auto_release_if_enabled(conn: sqlite3.Connection) -> None:
    """Publish SCHEDULED games whose date has arrived ONLY when admin explicitly enabled auto-release."""
    settings = get_competition_settings(conn)
    if not int(settings.get("auto_release_enabled", 0) or 0):
        return
    today_str = ist_now().strftime("%Y-%m-%d")
    now_iso = ist_now_iso()
    due_rows = conn.execute(
        """
        SELECT day_number, game_id
        FROM daily_game_schedule
        WHERE release_status = 'SCHEDULED'
          AND game_id IS NOT NULL
          AND scheduled_date != ''
          AND scheduled_date <= ?
        """,
        (today_str,),
    ).fetchall()
    if due_rows:
        for row in due_rows:
            conn.execute(
                """
                UPDATE daily_game_schedule
                SET release_status = 'LIVE',
                    published_at = CASE WHEN published_at = '' THEN ? ELSE published_at END,
                    updated_at = ?
                WHERE day_number = ?
                """,
                (now_iso, now_iso, row["day_number"]),
            )
        conn.commit()


def _format_sched_date(date_str: str | None) -> str:
    if not date_str:
        return "TBA"
    try:
        dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
        return dt.strftime("%d %b %Y")
    except Exception:
        return str(date_str)


def get_daily_schedule_rows(conn: sqlite3.Connection) -> list[dict]:
    """Return all 15 competition days with assigned game metadata for Admin control."""
    apply_auto_release_if_enabled(conn)
    rows = conn.execute(
        """
        SELECT dgs.*,
               g.slug AS game_slug,
               g.title AS game_title,
               g.category AS game_category,
               g.arena_zone AS game_zone,
               g.game_type AS game_type,
               g.max_points AS game_max_points,
               g.is_official AS game_is_official,
               g.is_active AS game_is_active,
               g.icon AS game_icon
        FROM daily_game_schedule dgs
        LEFT JOIN games g ON g.id = dgs.game_id
        ORDER BY dgs.day_number ASC
        """
    ).fetchall()

    visibility_labels = {
        "DRAFT": "Hidden (Draft)",
        "SCHEDULED": "Hidden / Locked until released",
        "LIVE": "Visible & Playable",
        "LOCKED": "Closed (No longer playable)",
        "UNPUBLISHED": "Hidden by Admin",
    }
    result = []
    for r in rows:
        item = dict(r)
        st = item["release_status"]
        if st == "LIVE" and item["game_id"] and not item["game_is_active"]:
            item["player_visibility"] = "Hidden (Game Disabled)"
        elif not item["game_id"]:
            item["player_visibility"] = "Unassigned (Hidden)"
        else:
            item["player_visibility"] = visibility_labels.get(st, "Hidden")
        item["scheduled_date_display"] = _format_sched_date(item["scheduled_date"])
        result.append(item)
    return result


def get_official_competition_totals(conn: sqlite3.Connection) -> dict:
    """Dynamic official challenge count & max possible leaderboard XP (1,500 when all 15 are active)."""
    row = conn.execute(
        "SELECT COUNT(*) AS cnt, COALESCE(SUM(max_points), 0) AS max_xp FROM games WHERE is_active = 1 AND is_official = 1"
    ).fetchone()
    return {
        "official_count": int(row["cnt"] or 0),
        "official_max_xp": int(row["max_xp"] or 0),
    }


def get_player_daily_progression(conn: sqlite3.Connection, user_id: int | None) -> dict:
    """Compute independent daily completion count (max 2 official/day) & completed game IDs."""
    if not user_id:
        return {
            "completed_game_ids": set(),
            "today_official_completed": 0,
            "daily_cap": 2,
            "daily_cap_reached": False,
        }
    today_prefix = ist_now().strftime("%Y-%m-%d")
    rows = conn.execute(
        """
        SELECT s.game_id, s.updated_at, g.is_official
        FROM scores s
        JOIN games g ON g.id = s.game_id
        WHERE s.user_id = ?
        """,
        (user_id,),
    ).fetchall()
    completed_ids = {r["game_id"] for r in rows}
    today_official = sum(
        1
        for r in rows
        if int(r["is_official"] or 0) == 1 and str(r["updated_at"] or "")[:10] == today_prefix
    )
    return {
        "completed_game_ids": completed_ids,
        "today_official_completed": today_official,
        "daily_cap": 2,
        "daily_cap_reached": today_official >= 2,
    }


def get_daily_schedule_for_players(conn: sqlite3.Connection, user_id: int | None = None) -> list[dict]:
    """Return 15-day sanitized schedule cards with independent sequential unlock & 2-per-day cap."""
    apply_auto_release_if_enabled(conn)
    score_map = {}
    if user_id:
        for s in conn.execute(
            "SELECT *, points AS points_earned FROM scores WHERE user_id = ?", (user_id,)
        ).fetchall():
            score_map[s["game_id"]] = dict(s)

    prog = get_player_daily_progression(conn, user_id)
    completed_ids = prog["completed_game_ids"]
    today_official_cnt = prog["today_official_completed"]
    daily_cap_reached = prog["daily_cap_reached"]

    rows = conn.execute(
        """
        SELECT dgs.id, dgs.day_number, dgs.game_id, dgs.scheduled_date, dgs.release_status,
               dgs.published_at, dgs.locked_at,
               g.slug, g.title, g.category, g.arena_zone, g.is_official, g.game_type,
               g.short_desc, g.max_points, g.difficulty, g.icon, g.gradient, g.accent, g.is_active
        FROM daily_game_schedule dgs
        LEFT JOIN games g ON g.id = dgs.game_id
        ORDER BY dgs.day_number ASC
        """
    ).fetchall()

    cards = []
    prior_live_incomplete_day = None
    for r in rows:
        row = dict(r)
        status = row["release_status"]
        has_active_game = bool(row["game_id"] and row["is_active"])
        date_disp = _format_sched_date(row["scheduled_date"])
        attempt = score_map.get(row["game_id"]) if row["game_id"] else None
        is_completed = bool(row["game_id"] in completed_ids)

        if status == "LIVE" and has_active_game:
            is_official = int(row.get("is_official", 1) or 0) == 1
            prog_locked = False
            prog_reason = ""
            if user_id and is_official and not is_completed:
                if daily_cap_reached:
                    prog_locked = True
                    prog_reason = "Daily Limit (2/2 Today) — Unlocks Tomorrow"
                elif prior_live_incomplete_day is not None:
                    prog_locked = True
                    prog_reason = f"Complete Day {prior_live_incomplete_day:02d} First"

            cards.append(
                {
                    "day_number": row["day_number"],
                    "scheduled_date": row["scheduled_date"],
                    "scheduled_date_display": date_disp,
                    "release_status": "LIVE",
                    "status_label": "PLAYABLE" if not prog_locked else "PROGRESSION LOCKED",
                    "card_state": "locked" if prog_locked else "live",
                    "is_playable": not prog_locked,
                    "is_progression_locked": prog_locked,
                    "progression_note": prog_reason,
                    "is_hidden": False,
                    "game_title": row["title"],
                    "short_desc": row["short_desc"],
                    "category": row["category"],
                    "difficulty": row.get("difficulty") or "Medium",
                    "arena_zone": row["arena_zone"],
                    "is_official": row["is_official"],
                    "max_points": row["max_points"],
                    "icon": row["icon"],
                    "gradient": row["gradient"],
                    "accent": row["accent"],
                    "slug": None if prog_locked else row["slug"],
                    "attempt": attempt,
                    "today_official_completed": today_official_cnt,
                }
            )
            if is_official and not is_completed and prior_live_incomplete_day is None:
                prior_live_incomplete_day = row["day_number"]
        elif status == "LOCKED" and row["game_id"]:
            cards.append(
                {
                    "day_number": row["day_number"],
                    "scheduled_date": row["scheduled_date"],
                    "scheduled_date_display": date_disp,
                    "release_status": "LOCKED",
                    "status_label": "LOCKED",
                    "card_state": "locked",
                    "is_playable": False,
                    "is_progression_locked": False,
                    "progression_note": "",
                    "is_hidden": False,
                    "game_title": row["title"],
                    "short_desc": "Competition window closed for this challenge. Saved leaderboard points remain.",
                    "category": row["category"],
                    "difficulty": row.get("difficulty") or "Medium",
                    "arena_zone": row["arena_zone"],
                    "is_official": row["is_official"],
                    "max_points": row["max_points"],
                    "icon": row["icon"],
                    "gradient": row["gradient"],
                    "accent": row["accent"],
                    "slug": None,
                    "attempt": attempt,
                    "today_official_completed": today_official_cnt,
                }
            )
        elif status == "SCHEDULED":
            cards.append(
                {
                    "day_number": row["day_number"],
                    "scheduled_date": row["scheduled_date"],
                    "scheduled_date_display": date_disp,
                    "release_status": "SCHEDULED",
                    "status_label": "SCHEDULED",
                    "card_state": "scheduled",
                    "is_playable": False,
                    "is_progression_locked": False,
                    "progression_note": "",
                    "is_hidden": True,
                    "game_title": f"Day {row['day_number']:02d} Surprise Challenge",
                    "short_desc": f"Scheduled for {date_disp}. Remains locked until released by the Admin.",
                    "category": "Upcoming",
                    "difficulty": "Hidden",
                    "arena_zone": "scheduled",
                    "is_official": 1,
                    "max_points": row["max_points"] or 100,
                    "icon": "gift",
                    "gradient": "linear-gradient(135deg, #072A21 0%, #0D4B3B 100%)",
                    "accent": "#F5C451",
                    "slug": None,
                    "attempt": None,
                    "today_official_completed": today_official_cnt,
                }
            )
        else:
            label = "UNPUBLISHED" if status == "UNPUBLISHED" else "DRAFT"
            cards.append(
                {
                    "day_number": row["day_number"],
                    "scheduled_date": row["scheduled_date"],
                    "scheduled_date_display": date_disp if row["scheduled_date"] else "TBA",
                    "release_status": label,
                    "status_label": "HIDDEN" if label == "UNPUBLISHED" else "COMING SOON",
                    "card_state": "hidden",
                    "is_playable": False,
                    "is_progression_locked": False,
                    "progression_note": "",
                    "is_hidden": True,
                    "game_title": f"Day {row['day_number']:02d} Secret Challenge",
                    "short_desc": "Hidden by the Competition Admin. Check back when the challenge goes live!",
                    "category": "Hidden",
                    "difficulty": "Hidden",
                    "arena_zone": "hidden",
                    "is_official": 1,
                    "max_points": 100,
                    "icon": "star",
                    "gradient": "linear-gradient(135deg, #041F19 0%, #092E25 100%)",
                    "accent": "#94A3B8",
                    "slug": None,
                    "attempt": None,
                    "today_official_completed": today_official_cnt,
                }
            )
    return cards


def get_live_games(conn: sqlite3.Connection, user_id: int | None = None) -> list[dict]:
    """Return LIVE active games enriched with per-player progression unlock metadata."""
    apply_auto_release_if_enabled(conn)
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT g.*, dgs.day_number, dgs.scheduled_date, dgs.release_status
            FROM games g
            INNER JOIN daily_game_schedule dgs ON dgs.game_id = g.id
            WHERE g.is_active = 1 AND dgs.release_status = 'LIVE'
            ORDER BY dgs.day_number ASC, g.order_index ASC
            """
        ).fetchall()
    ]
    if user_id:
        for item in rows:
            av = get_game_availability(conn, item, user_id=user_id)
            item["progression_unlocked"] = av["is_playable"]
            item["progression_reason"] = av["reason"]
    else:
        for item in rows:
            item["progression_unlocked"] = True
            item["progression_reason"] = ""
    return rows


def get_game_availability(conn: sqlite3.Connection, game: dict, user_id: int | None = None) -> dict:
    """Authoritative backend check: Admin Release status + Sequential Unlock + 2-Official-Games/Day limit."""
    apply_auto_release_if_enabled(conn)
    if not game or not int(game.get("is_active", 0)):
        return {
            "is_playable": False,
            "status": "UNPUBLISHED",
            "day_number": None,
            "scheduled_date": "",
            "is_hidden_status": True,
            "reason": "This challenge is currently disabled and hidden by the admin.",
        }

    sched = conn.execute(
        "SELECT * FROM daily_game_schedule WHERE game_id = ?", (game["id"],)
    ).fetchone()
    if not sched:
        return {
            "is_playable": False,
            "status": "UNPUBLISHED",
            "day_number": None,
            "scheduled_date": "",
            "is_hidden_status": True,
            "reason": "This game has not been assigned and released in the 15-Day schedule yet.",
        }

    st = sched["release_status"]
    day_num = sched["day_number"]
    date_disp = _format_sched_date(sched["scheduled_date"])
    if st == "LIVE":
        # Per-player sequential unlocking & max-2-official-games/day enforcement
        if user_id and int(game.get("is_official", 1) or 0) == 1:
            prog = get_player_daily_progression(conn, user_id)
            completed_ids = prog["completed_game_ids"]
            if game["id"] not in completed_ids:
                # 1. Check 2 completed official games per competition day cap
                if prog["daily_cap_reached"]:
                    return {
                        "is_playable": False,
                        "status": "DAILY_LIMIT",
                        "day_number": day_num,
                        "scheduled_date": date_disp,
                        "is_hidden_status": False,
                        "reason": "Daily progression limit reached! You have already completed 2 official challenges today. Further progression locks until the next competition day (IST).",
                    }
                # 2. Check earlier LIVE official days must be completed sequentially
                earlier_live = conn.execute(
                    """
                    SELECT dgs.day_number, g.id AS gid
                    FROM daily_game_schedule dgs
                    JOIN games g ON g.id = dgs.game_id
                    WHERE dgs.day_number < ?
                      AND dgs.release_status = 'LIVE'
                      AND g.is_active = 1
                      AND g.is_official = 1
                    ORDER BY dgs.day_number ASC
                    """,
                    (day_num,),
                ).fetchall()
                for prev in earlier_live:
                    if prev["gid"] not in completed_ids:
                        return {
                            "is_playable": False,
                            "status": "PROGRESSION_LOCKED",
                            "day_number": day_num,
                            "scheduled_date": date_disp,
                            "is_hidden_status": False,
                            "reason": f"Complete Day {prev['day_number']:02d} first to unlock Day {day_num:02d} ({game['title']})!",
                        }
        return {
            "is_playable": True,
            "status": "LIVE",
            "day_number": day_num,
            "scheduled_date": date_disp,
            "is_hidden_status": False,
            "reason": "",
        }
    if st == "LOCKED":
        return {
            "is_playable": False,
            "status": "LOCKED",
            "day_number": day_num,
            "scheduled_date": date_disp,
            "is_hidden_status": False,
            "reason": f"Day {day_num:02d} ({game['title']}) has been locked by the admin and is no longer playable.",
        }
    if st == "SCHEDULED":
        return {
            "is_playable": False,
            "status": "SCHEDULED",
            "day_number": day_num,
            "scheduled_date": date_disp,
            "is_hidden_status": True,
            "reason": f"Day {day_num:02d} is scheduled for {date_disp} and remains locked until the admin publishes it.",
        }
    return {
        "is_playable": False,
        "status": st,
        "day_number": day_num,
        "scheduled_date": date_disp,
        "is_hidden_status": True,
        "reason": f"Day {day_num:02d} is currently hidden by the Competition Admin.",
    }


def get_or_create_attempt_session(conn: sqlite3.Connection, user_id: int, game: dict, ip_address: str = "") -> dict:
    """Reuse an active in_progress attempt on page refresh, or create a new attempt when starting fresh."""
    active = conn.execute(
        """
        SELECT * FROM game_attempts
        WHERE user_id = ? AND game_id = ? AND status = 'in_progress'
        ORDER BY id DESC LIMIT 1
        """,
        (user_id, game["id"]),
    ).fetchone()
    if active:
        return dict(active)

    prev_count = conn.execute(
        "SELECT COUNT(*) AS c FROM game_attempts WHERE user_id = ? AND game_id = ?",
        (user_id, game["id"]),
    ).fetchone()["c"]
    attempt_number = prev_count + 1
    token = uuid.uuid4().hex
    now = ist_now_iso()
    cur = conn.execute(
        """
        INSERT INTO game_attempts
            (attempt_token, user_id, game_id, game_type, attempt_number, started_at, status, max_score)
        VALUES (?, ?, ?, ?, ?, ?, 'in_progress', ?)
        """,
        (token, user_id, game["id"], game.get("game_type", ""), attempt_number, now, game["max_points"]),
    )
    user_row = conn.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
    uname = user_row["username"] if user_row else f"user_{user_id}"
    log_activity(
        conn,
        user_id,
        uname,
        "start_challenge",
        game["id"],
        game["title"],
        f"Started attempt #{attempt_number}",
        ip_address,
    )
    conn.commit()
    return dict(conn.execute("SELECT * FROM game_attempts WHERE id = ?", (cur.lastrowid,)).fetchone())


def get_leaderboard_rows(conn: sqlite3.Connection, include_blocked: bool = False) -> list[dict]:
    where_clause = "" if include_blocked else "WHERE u.is_blocked = 0"
    rows = conn.execute(
        f"""
        SELECT
            u.id,
            u.username,
            u.display_name,
            u.avatar_id,
            u.is_blocked,
            COALESCE(SUM(CASE WHEN g.is_official = 1 THEN s.points ELSE 0 END), 0) AS total_points,
            COALESCE(SUM(CASE WHEN g.is_official = 1 THEN 1 ELSE 0 END), 0) AS completed_count,
            COALESCE(MAX(CASE WHEN g.arena_zone = 'arcade' THEN s.points END), 0) AS arcade_best,
            COALESCE(SUM(CASE WHEN g.arena_zone = 'arcade' AND g.is_official = 1 THEN s.points ELSE 0 END), 0) AS arcade_official,
            COALESCE(MAX(CASE WHEN g.arena_zone = 'cinema' THEN s.points END), 0) AS cinema_best,
            COALESCE(SUM(CASE WHEN g.arena_zone = 'cinema' AND g.is_official = 1 THEN s.points ELSE 0 END), 0) AS cinema_official,
            COALESCE(SUM(CASE WHEN g.is_official = 0 THEN s.points ELSE 0 END), 0) AS bonus_xp,
            COALESCE(SUM(CASE WHEN g.is_official = 1 THEN s.completion_time_seconds ELSE 0 END), 0) AS total_time_seconds,
            (SELECT COUNT(*) FROM game_attempts ga WHERE ga.user_id = u.id AND ga.status = 'completed') AS total_attempts,
            MAX(s.updated_at) AS last_completed_at
        FROM users u
        INNER JOIN scores s ON s.user_id = u.id
        INNER JOIN games g ON g.id = s.game_id
        {where_clause}
        GROUP BY u.id
        ORDER BY total_points DESC, completed_count DESC, total_time_seconds ASC, last_completed_at ASC, u.username ASC
        """
    ).fetchall()
    result = []
    for idx, row in enumerate(rows, start=1):
        entry = dict(row)
        entry["rank"] = idx
        entry["avatar"] = AVATAR_MAP.get(entry["avatar_id"], AVATARS[0])
        result.append(entry)
    return result


def get_user_rank_and_stats(conn: sqlite3.Connection, user_id: int) -> dict:
    board = get_leaderboard_rows(conn, include_blocked=False)
    rank = None
    for row in board:
        if row["id"] == user_id:
            rank = row["rank"]
            break

    score_rows = conn.execute(
        """
        SELECT s.*, g.title, g.slug, g.category, g.arena_zone, g.is_official, g.game_type, g.max_points, g.icon, g.gradient,
               s.points AS points_earned
        FROM scores s
        JOIN games g ON g.id = s.game_id
        WHERE s.user_id = ?
        ORDER BY s.updated_at DESC
        """,
        (user_id,),
    ).fetchall()
    attempt_list = [dict(a) for a in score_rows]
    official_list = [a for a in attempt_list if a["is_official"]]
    bonus_list = [a for a in attempt_list if not a["is_official"]]

    total_points = sum(a["points"] for a in official_list)
    bonus_points = sum(a["points"] for a in bonus_list)
    completed_count = len(official_list)
    bonus_completed_count = len(bonus_list)
    perfect_count = sum(1 for a in official_list if a["points"] >= a["max_points"])
    arcade_count = sum(1 for a in attempt_list if a["arena_zone"] == "arcade")
    cinema_count = sum(1 for a in attempt_list if a["arena_zone"] == "cinema")
    totals = get_official_competition_totals(conn)
    official_goal_count = max(1, totals["official_count"])
    total_possible_xp = totals["official_max_xp"]
    prog = get_player_daily_progression(conn, user_id)

    recent_history = [
        dict(r)
        for r in conn.execute(
            """
            SELECT ga.*, g.title AS game_title, g.arena_zone, g.is_official
            FROM game_attempts ga
            JOIN games g ON g.id = ga.game_id
            WHERE ga.user_id = ? AND ga.status = 'completed'
            ORDER BY ga.id DESC LIMIT 12
            """,
            (user_id,),
        ).fetchall()
    ]

    unlocked_slugs = set()
    if completed_count + bonus_completed_count >= 1:
        unlocked_slugs.add("first_spark")
    if completed_count >= max(1, official_goal_count // 2):
        unlocked_slugs.add("halfway_hero")
    if perfect_count >= 1:
        unlocked_slugs.add("perfectionist")
    if arcade_count >= 2:
        unlocked_slugs.add("arcade_ace")
    if total_points >= 500:
        unlocked_slugs.add("xp_legend")
    if completed_count >= official_goal_count:
        unlocked_slugs.add("grand_finisher")

    badges = []
    for ach in ACHIEVEMENTS:
        badge = dict(ach)
        badge["unlocked"] = ach["slug"] in unlocked_slugs
        badges.append(badge)

    fun_message = FUN_MESSAGES[0]["text"]
    for msg in FUN_MESSAGES:
        if total_points >= msg["threshold"]:
            fun_message = msg["text"]
    if cinema_count >= 2 and total_points < 600:
        fun_message = "Cinema expert detected! Your Mollywood instincts are unmatched!"

    return {
        "rank": rank,
        "total_players_ranked": len(board),
        "total_points": total_points,
        "bonus_points": bonus_points,
        "total_possible_xp": total_possible_xp,
        "official_goal_count": official_goal_count,
        "completed_count": completed_count,
        "bonus_completed_count": bonus_completed_count,
        "today_official_completed": prog["today_official_completed"],
        "daily_cap": prog["daily_cap"],
        "daily_cap_reached": prog["daily_cap_reached"],
        "progress_pct": min(100, int(round((completed_count / official_goal_count) * 100))) if completed_count else 0,
        "perfect_count": perfect_count,
        "arcade_best": max((a["points"] for a in attempt_list if a["arena_zone"] == "arcade"), default=0),
        "cinema_best": max((a["points"] for a in attempt_list if a["arena_zone"] == "cinema"), default=0),
        "attempts": attempt_list,
        "recent_history": recent_history,
        "attempt_by_challenge": {a["game_id"]: a for a in attempt_list},
        "badges": badges,
        "unlocked_badge_count": len(unlocked_slugs),
        "is_first_place": rank == 1,
        "fun_message": fun_message,
    }
