"""
utils/backup_manager.py
-----------------------
Automatic and manual database backup utility.
Smart Pharmacy Management System — Algeria.

Responsibilities
----------------
• auto_backup()        — called on app exit; creates a timestamped copy of
                         pharmacy.db inside  <project_root>/backups/
• manual_backup(dest)  — copies the live DB to a user-chosen folder
                         (e.g. a USB drive); returns (success, message)
• purge_old_backups()  — deletes auto-backups older than RETENTION_DAYS
• get_backup_list()    — returns metadata for every backup in the backups/
                         folder, newest first (used by the Settings view)
• get_backup_stats()   — summary dict for the Settings view header card

All operations are wrapped in try/except; the DB is copied with
sqlite3.backup() (hot-copy, works even while connections are open) and
falls back to shutil.copy2 if that fails.
"""

import os
import shutil
import sqlite3
import logging
from datetime import datetime, timedelta
from pathlib import Path

# ── Module-level logger ───────────────────────────────────────────────
log = logging.getLogger("PharmacyBackup")
if not log.handlers:                        # avoid duplicate handlers on reload
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter(
        "[%(asctime)s] %(levelname)s  %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"))
    log.addHandler(_h)
    log.setLevel(logging.INFO)

RETENTION_DAYS = 30
BACKUP_PREFIX  = "backup_"
BACKUP_EXT     = ".db"


class BackupManager:
    """
    Parameters
    ----------
    db_path     : str | Path
        Absolute or relative path to the live pharmacy.db file.
    backup_dir  : str | Path | None
        Where auto-backups are stored.  Defaults to
        ``<parent of db_path>/backups/``.
    """

    def __init__(self, db_path: str | Path,
                 backup_dir: str | Path | None = None):
        self.db_path   = Path(db_path).resolve()
        if backup_dir is None:
            self.backup_dir = self.db_path.parent.parent / "backups"
        else:
            self.backup_dir = Path(backup_dir).resolve()

    # ══════════════════════════ PUBLIC API ════════════════════════════

    def auto_backup(self) -> tuple[bool, str]:
        """
        Create a timestamped backup in the auto-backup folder.
        Also runs the retention purge afterwards.

        Returns
        -------
        (True, dest_path_str)   on success
        (False, error_message)  on failure
        """
        try:
            self.backup_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            msg = f"Cannot create backup folder: {e}"
            log.error(msg)
            return False, msg

        ts   = datetime.now().strftime("%Y_%m_%d_%H-%M-%S")
        dest = self.backup_dir / f"{BACKUP_PREFIX}{ts}{BACKUP_EXT}"

        ok, msg = self._copy_db(dest)
        if ok:
            log.info(f"Auto-backup saved → {dest}")
            purged = self.purge_old_backups()
            if purged:
                log.info(f"Retention policy: removed {purged} old backup(s).")
        return ok, msg

    def manual_backup(self, dest_folder: str | Path) -> tuple[bool, str]:
        """
        Copy the database to a user-chosen folder (e.g. USB drive).

        Parameters
        ----------
        dest_folder : folder selected by the user via filedialog

        Returns
        -------
        (True, full_dest_path_str)  on success
        (False, error_message)      on failure
        """
        dest_folder = Path(dest_folder).resolve()
        if not dest_folder.exists():
            msg = f"Destination folder does not exist: {dest_folder}"
            log.warning(msg)
            return False, msg

        ts   = datetime.now().strftime("%Y_%m_%d_%H-%M-%S")
        dest = dest_folder / f"pharmacy_backup_{ts}{BACKUP_EXT}"

        ok, msg = self._copy_db(dest)
        if ok:
            log.info(f"Manual backup saved → {dest}")
        return ok, str(dest) if ok else msg

    def purge_old_backups(self) -> int:
        """
        Delete auto-backups in backup_dir older than RETENTION_DAYS.

        Returns the number of files deleted.
        """
        if not self.backup_dir.exists():
            return 0
        cutoff = datetime.now() - timedelta(days=RETENTION_DAYS)
        removed = 0
        for f in self.backup_dir.glob(f"{BACKUP_PREFIX}*{BACKUP_EXT}"):
            try:
                mtime = datetime.fromtimestamp(f.stat().st_mtime)
                if mtime < cutoff:
                    f.unlink()
                    removed += 1
                    log.info(f"Purged old backup: {f.name}")
            except OSError as e:
                log.warning(f"Could not remove {f.name}: {e}")
        return removed

    def get_backup_list(self) -> list[dict]:
        """
        Return metadata for every auto-backup file, newest first.

        Each dict has keys:
            filename, path, size_kb, created_at (datetime), age_days (int)
        """
        if not self.backup_dir.exists():
            return []
        entries = []
        for f in sorted(
            self.backup_dir.glob(f"{BACKUP_PREFIX}*{BACKUP_EXT}"),
            key=lambda p: p.stat().st_mtime, reverse=True
        ):
            try:
                stat       = f.stat()
                created_at = datetime.fromtimestamp(stat.st_mtime)
                age_days   = (datetime.now() - created_at).days
                entries.append({
                    "filename":   f.name,
                    "path":       str(f),
                    "size_kb":    round(stat.st_size / 1024, 1),
                    "created_at": created_at,
                    "age_days":   age_days,
                })
            except OSError:
                pass
        return entries

    def get_backup_stats(self) -> dict:
        """
        Summary used by the Settings view header card.

        Returns dict with:
            total_backups, total_size_kb, last_backup_str, backup_dir_str
        """
        backups = self.get_backup_list()
        total_size = sum(b["size_kb"] for b in backups)
        last_str   = (
            backups[0]["created_at"].strftime("%d/%m/%Y  %H:%M")
            if backups else "No backups yet"
        )
        return {
            "total_backups":  len(backups),
            "total_size_kb":  round(total_size, 1),
            "last_backup_str": last_str,
            "backup_dir_str":  str(self.backup_dir),
        }

    # ══════════════════════ PRIVATE HELPERS ══════════════════════════

    def _copy_db(self, dest: Path) -> tuple[bool, str]:
        """
        Hot-copy the SQLite database to *dest*.

        Strategy
        --------
        1. sqlite3.backup()  — recommended; consistent snapshot even with
                               open write connections
        2. shutil.copy2()    — fallback if the DB file is locked/missing
        """
        if not self.db_path.exists():
            msg = f"Source DB not found: {self.db_path}"
            log.error(msg)
            return False, msg

        # ── Strategy 1: sqlite3 hot-backup ──────────────────────────
        try:
            src_conn  = sqlite3.connect(str(self.db_path))
            dest_conn = sqlite3.connect(str(dest))
            with dest_conn:
                src_conn.backup(dest_conn, pages=256)   # 256 pages ≈ 1 MB chunks
            src_conn.close()
            dest_conn.close()
            return True, str(dest)
        except sqlite3.OperationalError as e:
            log.warning(f"sqlite3.backup() failed ({e}), trying shutil fallback…")

        # ── Strategy 2: plain file copy ─────────────────────────────
        try:
            shutil.copy2(str(self.db_path), str(dest))
            return True, str(dest)
        except (OSError, PermissionError) as e:
            msg = f"Backup failed — DB may be busy/locked: {e}"
            log.error(msg)
            return False, msg