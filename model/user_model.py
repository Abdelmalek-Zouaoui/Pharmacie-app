"""
model/user_model.py
-------------------
User / Authentication model — Smart Pharmacy Management System.

DB table expected:
    users (user_id INTEGER PK, username TEXT UNIQUE, password BLOB,
           role TEXT, full_name TEXT, phone TEXT, notes TEXT)

The full_name, phone, notes columns are added automatically by
_ensure_columns() if they don't exist yet (safe migration).
"""

import bcrypt


class UserModel:
    def __init__(self, db_manager):
        self.db = db_manager
        self._ensure_columns()

    # ── Safe schema migration ────────────────────────────────────────

    def _ensure_columns(self):
        """
        Add optional columns that may be missing in older databases.
        Uses db._safe_add_column() which silently ignores 'duplicate column'
        errors — no console noise on every startup after the first.
        """
        extra = [
            ("full_name", "TEXT DEFAULT ''"),
            ("phone",     "TEXT DEFAULT ''"),
            ("notes",     "TEXT DEFAULT ''"),
        ]
        for col, typedef in extra:
            self.db._safe_add_column("users", col, typedef)

    # ── Password helpers ─────────────────────────────────────────────

    def _hash_password(self, password: str) -> bytes:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

    # ── CRUD ─────────────────────────────────────────────────────────

    def add_user(self, username: str, password: str, role: str,
                 full_name: str = "", phone: str = "", notes: str = "") -> bool:
        """Insert a new user. Returns True on success."""
        hashed = self._hash_password(password)
        query = """
            INSERT INTO users (username, password, role, full_name, phone, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        return bool(self.db.execute_query(
            query, (username, hashed, role, full_name, phone, notes)
        ))

    def authenticate(self, username: str, password: str):
        """
        Verify credentials.
        Returns (user_id, username, role) on success, or None on failure.
        """
        query = "SELECT user_id, username, password, role FROM users WHERE username = ?"
        user  = self.db.fetch_one(query, (username,))
        if user:
            user_id, uname, hashed_pw, role = user
            if bcrypt.checkpw(password.encode("utf-8"), hashed_pw):
                return (user_id, uname, role)
        return None

    def user_exists(self, username: str) -> bool:
        """Return True if a user with this username already exists."""
        row = self.db.fetch_one(
            "SELECT 1 FROM users WHERE username = ?", (username,)
        )
        return row is not None

    def get_all_users(self) -> list[dict]:
        """
        Return all users as a list of dicts.
        Keys: user_id, username, role, full_name, phone, notes
        (password hash is intentionally excluded)
        """
        rows = self.db.fetch_all(
            "SELECT user_id, username, role, full_name, phone, notes FROM users",
            ()
        )
        if not rows:
            return []
        return [
            {
                "user_id":   r[0],
                "username":  r[1],
                "role":      r[2],
                "full_name": r[3] or "",
                "phone":     r[4] or "",
                "notes":     r[5] or "",
            }
            for r in rows
        ]

    def delete_user(self, user_id: int) -> bool:
        """
        Delete a user by ID.
        Refuses to delete the last admin account (safety guard).
        Returns True on success, False if blocked or not found.
        """
        # Safety: never delete the last admin
        row = self.db.fetch_one(
            "SELECT role FROM users WHERE user_id = ?", (user_id,)
        )
        if not row:
            return False
        if row[0] == "admin":
            admin_count = self.db.fetch_one(
                "SELECT COUNT(*) FROM users WHERE role = 'admin'", ()
            )
            if admin_count and admin_count[0] <= 1:
                return False   # last admin — refuse

        return bool(self.db.execute_query(
            "DELETE FROM users WHERE user_id = ?", (user_id,)
        ))

    def update_password(self, user_id: int, new_password: str) -> bool:
        """Change a user's password (hashed)."""
        hashed = self._hash_password(new_password)
        return bool(self.db.execute_query(
            "UPDATE users SET password = ? WHERE user_id = ?", (hashed, user_id)
        ))