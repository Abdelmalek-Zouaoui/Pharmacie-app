"""model/disposal_model.py — Expired / damaged medicine write-off log."""
from datetime import datetime

REASONS = ["Expired", "Damaged", "Contaminated", "Recalled", "Other"]

class DisposalModel:
    def __init__(self, db):
        self.db = db

    def log_disposal(self, barcode, name, quantity, reason, disposed_by, notes=""):
        return bool(self.db.execute_query(
            "INSERT INTO disposal_log (barcode,name,quantity,reason,disposed_by,notes) "
            "VALUES (?,?,?,?,?,?)",
            (barcode, name, int(quantity), reason, disposed_by, notes.strip())))

    def get_all(self):
        rows = self.db.fetch_all(
            """SELECT d.id, d.barcode, d.name, d.quantity, d.reason,
                      u.username, d.disposed_at, d.notes
               FROM disposal_log d
               LEFT JOIN users u ON u.user_id = d.disposed_by
               ORDER BY d.disposed_at DESC""")
        return [{"id":r[0],"barcode":r[1],"name":r[2],"quantity":r[3],
                 "reason":r[4],"disposed_by":r[5] or "—","disposed_at":r[6],"notes":r[7] or ""}
                for r in (rows or [])]

    def get_monthly_summary(self, year, month):
        first = f"{year}-{month:02d}-01"
        last  = f"{year}-{month+1:02d}-01" if month < 12 else f"{year+1}-01-01"
        rows = self.db.fetch_all(
            "SELECT barcode,name,SUM(quantity),reason FROM disposal_log "
            "WHERE disposed_at >= ? AND disposed_at < ? GROUP BY barcode,reason",
            (first, last))
        return [{"barcode":r[0],"name":r[1],"total_qty":r[2],"reason":r[3]} for r in (rows or [])]