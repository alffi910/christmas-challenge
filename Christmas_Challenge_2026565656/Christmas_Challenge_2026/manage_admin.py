"""CLI utility to create or update a secret admin account in admin_users."""

import argparse
from getpass import getpass

from database import get_connection, hash_password, init_db, ist_now_iso


def main():
    parser = argparse.ArgumentParser(description="Manage Christmas Challenge 2026 Admin Users")
    parser.add_argument("--username", required=True, help="Admin username")
    parser.add_argument("--display-name", default="Tournament Owner", help="Display name")
    parser.add_argument("--password", default="", help="Password (prompted securely if omitted)")
    args = parser.parse_args()

    init_db()
    username = args.username.strip().lower()
    password = args.password or getpass("Enter new admin password: ")
    if len(password) < 6:
        raise SystemExit("Error: Admin password must be at least 6 characters.")

    conn = get_connection()
    existing = conn.execute("SELECT id FROM admin_users WHERE username = ?", (username,)).fetchone()
    if existing:
        conn.execute(
            "UPDATE admin_users SET password_hash = ?, display_name = ?, is_active = 1 WHERE id = ?",
            (hash_password(password), args.display_name, existing["id"]),
        )
        print(f"Updated password for admin '{username}'.")
    else:
        conn.execute(
            """
            INSERT INTO admin_users (username, display_name, password_hash, is_active, created_at)
            VALUES (?, ?, ?, 1, ?)
            """,
            (username, args.display_name, hash_password(password), ist_now_iso()),
        )
        print(f"Created admin account '{username}'.")
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
