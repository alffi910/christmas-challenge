"""Safely migrate existing local SQLite data (db.sqlite3) into production PostgreSQL without overwriting existing rows."""

import argparse
import os
import sqlite3
import sys
from pathlib import Path

from database import (
    DB_PATH,
    PostgresConnectionWrapper,
    _sync_postgres_sequences,
    ensure_schema_only,
    get_database_url,
    init_db,
)

# Dependency-safe table migration order preserving exact primary keys and foreign keys
MIGRATION_TABLES = [
    ("users", "id"),
    ("admin_users", "id"),
    ("challenges", "id"),
    ("games", "id"),
    ("questions", "id"),
    ("cinema_questions", "id"),
    ("game_puzzles", "id"),
    ("daily_game_schedule", "id"),
    ("competition_settings", "id"),
    ("invitation_codes", "id"),
    ("game_attempts", "id"),
    ("scores", "id"),
    ("attempts", "id"),
    ("player_activity", "id"),
    ("admin_audit_logs", "id"),
]


def create_postgres_schema_only(pg_conn: PostgresConnectionWrapper) -> None:
    """Create PostgreSQL tables & columns without pre-populating default seeds that could conflict."""
    ensure_schema_only(pg_conn)
    pg_conn.commit()


def normalize_pg_url(raw_url: str) -> str:
    url = (raw_url or "").strip()
    if url.lower().startswith("psql "):
        url = url[5:].strip()
    url = url.strip("'\"")
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


def migrate(sqlite_path: Path, pg_url: str, dry_run: bool = False) -> dict[str, tuple[int, int]]:
    if not sqlite_path.exists():
        raise FileNotFoundError(f"SQLite file not found: {sqlite_path}")
    pg_url = normalize_pg_url(pg_url)
    if not dry_run:
        if not pg_url or "YOUR_NEON" in pg_url or not pg_url.startswith("postgresql://"):
            raise ValueError(
                "Invalid DATABASE_URL. Copy your real 'postgresql://user:pass@ep-...neon.tech/neondb?sslmode=require' string from Neon Dashboard -> Connect."
            )

    src = sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)
    src.row_factory = sqlite3.Row

    if dry_run:
        summary = {}
        try:
            for tbl, _ in MIGRATION_TABLES:
                cnt = src.execute(f"SELECT COUNT(*) AS c FROM {tbl}").fetchone()["c"]
                summary[tbl] = (cnt, cnt)
                print(f"[DRY-RUN] {tbl}: {cnt} local SQLite rows ready to migrate")
            return summary
        finally:
            src.close()

    pg = PostgresConnectionWrapper(pg_url)
    summary = {}
    try:
        create_postgres_schema_only(pg)
        for tbl, _ in MIGRATION_TABLES:
            rows = [dict(r) for r in src.execute(f"SELECT * FROM {tbl} ORDER BY id ASC").fetchall()]
            if not rows:
                target_cnt = pg.execute(f"SELECT COUNT(*) AS c FROM {tbl}").fetchone()["c"]
                summary[tbl] = (0, target_cnt)
                print(f"{tbl}: 0 local rows -> target total {target_cnt}")
                continue

            cols = list(rows[0].keys())
            pg_cols = {
                r["name"]
                for r in pg.execute(
                    "SELECT column_name AS name FROM information_schema.columns WHERE table_schema = current_schema() AND table_name = ?",
                    (tbl,),
                ).fetchall()
            }
            valid_cols = [c for c in cols if c in pg_cols]
            col_list = ", ".join(valid_cols)
            placeholders = ", ".join("?" for _ in valid_cols)
            sql = f"INSERT INTO {tbl} ({col_list}) VALUES ({placeholders}) ON CONFLICT DO NOTHING"

            for r in rows:
                pg.execute(sql, tuple(r[c] for c in valid_cols))

            target_cnt = pg.execute(f"SELECT COUNT(*) AS c FROM {tbl}").fetchone()["c"]
            summary[tbl] = (len(rows), target_cnt)
            print(f"{tbl}: migrated/checked {len(rows)} rows -> target total {target_cnt}")

        _sync_postgres_sequences(pg)
        pg.commit()
    finally:
        src.close()
        pg.close()

    # Run idempotent schema & seed verifier against PostgreSQL
    os.environ["DATABASE_URL"] = pg_url
    init_db()
    print("Sequence synchronization and idempotent init_db() verification completed.")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Safe SQLite-to-PostgreSQL migration for Christmas Challenge 2026")
    parser.add_argument("--sqlite", default=str(DB_PATH), help="Path to local db.sqlite3")
    parser.add_argument("--database-url", default="", help="Target PostgreSQL DATABASE_URL")
    parser.add_argument("--dry-run", action="store_true", help="Inspect local SQLite counts without connecting to Postgres")
    args = parser.parse_args()

    pg_url = normalize_pg_url(args.database_url or get_database_url())

    try:
        migrate(Path(args.sqlite), pg_url, dry_run=args.dry_run)
    except Exception as exc:
        print(f"Migration aborted safely (no data erased): {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
