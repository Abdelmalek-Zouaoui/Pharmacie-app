"""model/report_model.py — Sales report data queries."""
from datetime import date, timedelta

class ReportModel:
    def __init__(self, db):
        self.db = db

    def get_daily_report(self, target_date: str = None):
        """Full sales detail for one date (YYYY-MM-DD). Defaults to today."""
        if not target_date:
            target_date = date.today().isoformat()
        rows = self.db.fetch_all(
            """SELECT s.sale_id, s.sale_date, s.total_amount,
                      u.username,
                      si.quantity, si.unit_price,
                      m.name, m.barcode
               FROM sales s
               LEFT JOIN users u ON u.user_id = s.user_id
               LEFT JOIN sale_items si ON si.sale_id = s.sale_id
               LEFT JOIN medicines m ON m.med_id = si.med_id
               WHERE DATE(s.sale_date) = ?
               ORDER BY s.sale_date""", (target_date,))
        # Group by sale
        sales = {}
        for r in (rows or []):
            sid = r[0]
            if sid not in sales:
                sales[sid] = {"sale_id":sid,"sale_date":r[1],"total":r[2],
                               "cashier":r[3] or "—","items":[]}
            if r[4]:
                sales[sid]["items"].append({
                    "name":r[6] or "—","barcode":r[7] or "—",
                    "qty":r[4],"unit_price":r[5]})
        return list(sales.values())

    def get_period_summary(self, start: str, end: str):
        """Aggregated totals between two ISO dates (inclusive)."""
        row = self.db.fetch_one(
            "SELECT COUNT(*), COALESCE(SUM(total_amount),0) FROM sales "
            "WHERE DATE(sale_date) BETWEEN ? AND ?", (start, end))
        tx_count = row[0] if row else 0
        total    = float(row[1]) if row else 0.0

        # Top 10 selling medicines
        top = self.db.fetch_all(
            """SELECT m.name, m.barcode, SUM(si.quantity) as units,
                      SUM(si.quantity*si.unit_price) as revenue
               FROM sale_items si
               JOIN medicines m ON m.med_id = si.med_id
               JOIN sales s ON s.sale_id = si.sale_id
               WHERE DATE(s.sale_date) BETWEEN ? AND ?
               GROUP BY m.med_id ORDER BY revenue DESC LIMIT 10""", (start, end))

        # Per-day totals
        daily = self.db.fetch_all(
            "SELECT DATE(sale_date), COALESCE(SUM(total_amount),0) FROM sales "
            "WHERE DATE(sale_date) BETWEEN ? AND ? GROUP BY DATE(sale_date) ORDER BY 1",
            (start, end))

        return {
            "start": start, "end": end,
            "tx_count": tx_count, "total_revenue": total,
            "top_medicines": [
                {"name":r[0],"barcode":r[1],"units":r[2],"revenue":float(r[3])}
                for r in (top or [])],
            "daily": {r[0]: float(r[1]) for r in (daily or [])},
        }

    def get_reorder_suggestions(self, low_threshold=10):
        """
        Returns medicines below low_threshold with their known suppliers.
        """
        rows = self.db.fetch_all(
            """SELECT m.barcode, m.name, m.quantity, m.min_stock,
                      GROUP_CONCAT(DISTINCT s.name) as suppliers,
                      GROUP_CONCAT(DISTINCT sm.medicine_type) as types
               FROM medicines m
               LEFT JOIN supplier_medicines sm ON sm.medicine_type IS NOT NULL
               LEFT JOIN suppliers s ON sm.supplier_id = s.supplier_id
               WHERE m.quantity <= ?
               GROUP BY m.med_id
               ORDER BY m.quantity ASC""", (low_threshold,))
        return [{"barcode":r[0],"name":r[1],"qty":r[2],"min_stock":r[3],
                 "suppliers":r[4] or "—","types":r[5] or "—"}
                for r in (rows or [])]