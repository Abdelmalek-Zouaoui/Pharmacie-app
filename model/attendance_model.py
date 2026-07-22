"""
model/attendance_model.py
-------------------------
Attendance & work-hours tracking model.
Smart Pharmacy Management System — Algeria.

DB Schema
---------
attendance (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER  NOT NULL  REFERENCES users(user_id),
    date           TEXT     NOT NULL,          -- ISO date  YYYY-MM-DD
    check_in_time  TEXT     DEFAULT NULL,      -- HH:MM:SS
    check_out_time TEXT     DEFAULT NULL,      -- HH:MM:SS
    status         TEXT     NOT NULL           -- 'Present' | 'Late' | 'Absent'
                   CHECK(status IN ('Present','Late','Absent')),
    notes          TEXT     DEFAULT ''
)

A "Late" record is created automatically when an employee checks in
after LATE_THRESHOLD_HOUR (09:00 by default).
"""

from datetime import datetime, date, timedelta

LATE_THRESHOLD_HOUR   = 9    # check-ins after 09:00 are marked Late
LATE_THRESHOLD_MINUTE = 0


class AttendanceModel:
    def __init__(self, db_manager):
        self.db = db_manager
        self._ensure_table()

    # ── Schema ───────────────────────────────────────────────────────

    def _ensure_table(self):
        self.db.execute_query("""
            CREATE TABLE IF NOT EXISTS attendance (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id        INTEGER NOT NULL,
                date           TEXT    NOT NULL,
                check_in_time  TEXT    DEFAULT NULL,
                check_out_time TEXT    DEFAULT NULL,
                status         TEXT    NOT NULL
                               CHECK(status IN ('Present','Late','Absent'))
                               DEFAULT 'Present',
                notes          TEXT    DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(user_id)
                    ON DELETE CASCADE
            )
        """, ())

    # ── Check-in ─────────────────────────────────────────────────────

    def check_in(self, user_id: int) -> dict | None:
        """
        Create (or update) today's attendance record for user_id.
        Returns the row dict on success, None on error.

        Rules
        -----
        • If a record already exists for today, do NOT overwrite the
          check_in_time (handles page navigation without losing the
          original login time).
        • Status is 'Late' if the check-in hour >= LATE_THRESHOLD_HOUR,
          otherwise 'Present'.
        """
        today     = date.today().isoformat()          # "YYYY-MM-DD"
        now_dt    = datetime.now()
        now_time  = now_dt.strftime("%H:%M:%S")

        # Is there already a record for today?
        existing = self.db.fetch_one(
            "SELECT id, check_in_time FROM attendance "
            "WHERE user_id = ? AND date = ?",
            (user_id, today)
        )
        if existing:
            # Already checked in — return the existing record without change
            return self.get_today_record(user_id)

        # Determine status
        if (now_dt.hour > LATE_THRESHOLD_HOUR or
                (now_dt.hour == LATE_THRESHOLD_HOUR
                 and now_dt.minute > LATE_THRESHOLD_MINUTE)):
            status = "Late"
        else:
            status = "Present"

        ok = self.db.execute_query(
            """INSERT INTO attendance (user_id, date, check_in_time, status)
               VALUES (?, ?, ?, ?)""",
            (user_id, today, now_time, status)
        )
        return self.get_today_record(user_id) if ok else None

    # ── Check-out ────────────────────────────────────────────────────

    def check_out(self, user_id: int) -> dict | None:
        """
        Record the check-out time for today's attendance row.
        Does nothing if no check-in record exists for today.
        Returns the updated row dict on success, None otherwise.
        """
        today    = date.today().isoformat()
        now_time = datetime.now().strftime("%H:%M:%S")

        existing = self.db.fetch_one(
            "SELECT id FROM attendance WHERE user_id = ? AND date = ?",
            (user_id, today)
        )
        if not existing:
            return None

        self.db.execute_query(
            "UPDATE attendance SET check_out_time = ? "
            "WHERE user_id = ? AND date = ?",
            (now_time, user_id, today)
        )
        return self.get_today_record(user_id)

    # ── Read helpers ─────────────────────────────────────────────────

    def get_today_record(self, user_id: int) -> dict | None:
        today = date.today().isoformat()
        row = self.db.fetch_one(
            """SELECT id, user_id, date, check_in_time,
                      check_out_time, status, notes
               FROM attendance WHERE user_id = ? AND date = ?""",
            (user_id, today)
        )
        return self._row_to_dict(row) if row else None

    def get_all_today(self) -> list[dict]:
        """
        Returns every user's attendance record for today,
        joined with the users table for display names.
        Includes users with NO record today (so the admin can see absences).
        """
        today = date.today().isoformat()
        rows = self.db.fetch_all(
            """
            SELECT
                u.user_id,
                u.username,
                u.full_name,
                u.role,
                a.id          AS att_id,
                a.date,
                a.check_in_time,
                a.check_out_time,
                a.status,
                a.notes
            FROM users u
            LEFT JOIN attendance a
                   ON a.user_id = u.user_id
                  AND a.date    = ?
            ORDER BY u.full_name, u.username
            """,
            (today,)
        )
        result = []
        for r in (rows or []):
            result.append({
                "user_id":        r[0],
                "username":       r[1] or "",
                "full_name":      r[2] or "",
                "role":           r[3] or "",
                "att_id":         r[4],           # None if no record today
                "date":           r[5] or today,
                "check_in_time":  r[6] or "",
                "check_out_time": r[7] or "",
                "status":         r[8] or "Absent",
                "notes":          r[9] or "",
                "hours_worked":   self._calc_duration(r[6], r[7]),
            })
        return result

    def get_monthly_summary(self, year: int, month: int) -> list[dict]:
        """
        Per-user summary for a given year/month:
            user_id, username, full_name, role,
            present_days, late_days, absent_days, total_hours
        """
        first = f"{year}-{month:02d}-01"
        # Last day of month
        if month == 12:
            last = f"{year + 1}-01-01"
        else:
            last = f"{year}-{month + 1:02d}-01"

        rows = self.db.fetch_all(
            """
            SELECT
                u.user_id,
                u.username,
                u.full_name,
                u.role,
                SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END),
                SUM(CASE WHEN a.status = 'Late'    THEN 1 ELSE 0 END),
                SUM(CASE WHEN a.status = 'Absent'  THEN 1 ELSE 0 END),
                GROUP_CONCAT(a.check_in_time  || '|' || COALESCE(a.check_out_time,''))
            FROM users u
            LEFT JOIN attendance a
                   ON a.user_id = u.user_id
                  AND a.date >= ?
                  AND a.date <  ?
            GROUP BY u.user_id
            ORDER BY u.full_name, u.username
            """,
            (first, last)
        )
        result = []
        for r in (rows or []):
            # Calculate total hours from concatenated in/out pairs
            total_mins = 0
            if r[7]:
                for pair in r[7].split(","):
                    parts = pair.split("|")
                    if len(parts) == 2:
                        total_mins += self._duration_minutes(parts[0], parts[1])
            h, m = divmod(total_mins, 60)
            result.append({
                "user_id":      r[0],
                "username":     r[1] or "",
                "full_name":    r[2] or "",
                "role":         r[3] or "",
                "present_days": int(r[4] or 0),
                "late_days":    int(r[5] or 0),
                "absent_days":  int(r[6] or 0),
                "total_hours":  f"{h}h {m:02d}m",
            })
        return result

    def get_employee_history(self, user_id: int,
                             days: int = 30) -> list[dict]:
        """Last *days* attendance records for one employee, newest first."""
        since = (date.today() - timedelta(days=days)).isoformat()
        rows = self.db.fetch_all(
            """SELECT id, user_id, date, check_in_time,
                      check_out_time, status, notes
               FROM attendance
               WHERE user_id = ? AND date >= ?
               ORDER BY date DESC""",
            (user_id, since)
        )
        result = []
        for r in (rows or []):
            d = self._row_to_dict(r)
            d["hours_worked"] = self._calc_duration(d["check_in_time"],
                                                    d["check_out_time"])
            result.append(d)
        return result

    # ── Admin manual edits ───────────────────────────────────────────

    def mark_absent(self, user_id: int, target_date: str) -> bool:
        """
        Upsert an 'Absent' record for user_id on target_date.
        Clears any existing check-in/out times.
        """
        existing = self.db.fetch_one(
            "SELECT id FROM attendance WHERE user_id = ? AND date = ?",
            (user_id, target_date)
        )
        if existing:
            return bool(self.db.execute_query(
                """UPDATE attendance
                   SET status = 'Absent', check_in_time = NULL,
                       check_out_time = NULL
                   WHERE user_id = ? AND date = ?""",
                (user_id, target_date)
            ))
        return bool(self.db.execute_query(
            """INSERT INTO attendance (user_id, date, status)
               VALUES (?, ?, 'Absent')""",
            (user_id, target_date)
        ))

    def update_record(self, att_id: int, check_in: str,
                      check_out: str, status: str, notes: str) -> bool:
        """
        Full manual update of a single attendance row.
        Used by the admin edit dialog.
        """
        # Coerce empty strings → NULL for time fields
        ci = check_in.strip()  or None
        co = check_out.strip() or None
        return bool(self.db.execute_query(
            """UPDATE attendance
               SET check_in_time  = ?,
                   check_out_time = ?,
                   status         = ?,
                   notes          = ?
               WHERE id = ?""",
            (ci, co, status, notes.strip(), att_id)
        ))

    def upsert_today_absent(self, user_id: int) -> bool:
        """Mark today as Absent for user_id (convenience wrapper)."""
        return self.mark_absent(user_id, date.today().isoformat())

    # ── Duration calculation ─────────────────────────────────────────

    @staticmethod
    def _duration_minutes(check_in: str, check_out: str) -> int:
        """
        Return total worked minutes between two HH:MM:SS strings.
        Returns 0 if either is missing or malformed.
        """
        if not check_in or not check_out:
            return 0
        try:
            fmt = "%H:%M:%S"
            ci  = datetime.strptime(check_in.strip(),  fmt)
            co  = datetime.strptime(check_out.strip(), fmt)
            diff = (co - ci).total_seconds()
            return max(0, int(diff // 60))
        except (ValueError, TypeError):
            return 0

    @classmethod
    def _calc_duration(cls, check_in: str, check_out: str) -> str:
        """
        Human-readable duration string  e.g. "7h 30m".
        Returns "—" if check-in or check-out is absent.
        """
        mins = cls._duration_minutes(check_in, check_out)
        if mins == 0:
            return "—"
        h, m = divmod(mins, 60)
        return f"{h}h {m:02d}m"

    # ── Private ──────────────────────────────────────────────────────

    @staticmethod
    def _row_to_dict(r) -> dict:
        return {
            "id":             r[0],
            "user_id":        r[1],
            "date":           r[2] or "",
            "check_in_time":  r[3] or "",
            "check_out_time": r[4] or "",
            "status":         r[5] or "Present",
            "notes":          r[6] or "",
        }