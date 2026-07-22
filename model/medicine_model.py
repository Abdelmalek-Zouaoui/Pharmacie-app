import os
import shutil

class MedicineModel:
    def __init__(self, db_manager):
        self.db = db_manager
        self.img_folder = 'assets/medicines'
        os.makedirs(self.img_folder, exist_ok=True)

    def add_medicine(self, barcode, name, generic_name, price, quantity, expiry_date, source_img=None):
        """إضافة دواء جديد مع معالجة الصورة"""
        final_img_path = 'assets/medicines/default.png'
        
        if source_img and os.path.exists(source_img):
            ext = os.path.splitext(source_img)[1]
            filename = f"{barcode}{ext}"
            final_img_path = os.path.join(self.img_folder, filename)
            shutil.copy(source_img, final_img_path)

        query = """INSERT INTO medicines (barcode, name, generic_name, price, quantity, expiry_date, image_path) 
                   VALUES (?, ?, ?, ?, ?, ?, ?)"""
        return self.db.execute_query(query, (barcode, name, generic_name, price, quantity, expiry_date, final_img_path))

    def get_all_medicines(self):
        """جلب كل الأدوية بتنسيق يفهمه الـ View"""
        query = "SELECT barcode, name, generic_name, price, quantity, expiry_date FROM medicines"
        rows = self.db.fetch_all(query)
        # تحويل الصفوف إلى قائمة قواميس (Key-Value)
        return [
            {
                "barcode": r[0], "name": r[1], "generic_name": r[2],
                "price": r[3], "quantity": r[4], "expiry_date": r[5]
            } for r in rows
        ]

    def search_medicine(self, search_term):
        """البحث وتحويل النتائج لقواميس"""
        query = """SELECT barcode, name, generic_name, price, quantity, expiry_date 
                   FROM medicines WHERE name LIKE ? OR generic_name LIKE ? OR barcode = ?"""
        like_term = f"%{search_term}%"
        rows = self.db.fetch_all(query, (like_term, like_term, search_term))
        return [
            {
                "barcode": r[0], "name": r[1], "generic_name": r[2],
                "price": r[3], "quantity": r[4], "expiry_date": r[5]
            } for r in rows
        ]
    def update_medicine(self, barcode, name, generic_name, price,
                         quantity, expiry_date, source_img=None):
        """Update an existing medicine record identified by barcode."""
        # Optionally update the image
        image_update_sql = ""
        params_extra = []
        if source_img and os.path.exists(source_img):
            ext = os.path.splitext(source_img)[1]
            filename = f"{barcode}{ext}"
            final_img_path = os.path.join(self.img_folder, filename)
            shutil.copy(source_img, final_img_path)
            image_update_sql = ", image_path = ?"
            params_extra = [final_img_path]

        query = f"""
            UPDATE medicines
            SET name = ?, generic_name = ?, price = ?, quantity = ?, expiry_date = ?
                {image_update_sql}
            WHERE barcode = ?
        """
        params = [name, generic_name, price, quantity, expiry_date] + params_extra + [barcode]
        return self.db.execute_query(query, params)

    def medicine_exists(self, barcode) -> bool:
        """Return True if a medicine with this barcode already exists."""
        row = self.db.fetch_one(
            "SELECT 1 FROM medicines WHERE barcode = ?", (barcode,)
        )
        return row is not None

    def get_today_sales_total(self) -> float:
        """Sum total_amount from sales table for today. Returns 0.0 if none."""
        row = self.db.fetch_one(
            "SELECT COALESCE(SUM(total_amount), 0) FROM sales WHERE DATE(sale_date) = DATE('now')"
        )
        return float(row[0]) if row else 0.0

    def reduce_stock(self, barcode, quantity_sold):
        """تحديث المخزن بخصم الكمية المباعة"""
        # التأكد أولاً من توفر الكمية
        query_check = "SELECT quantity FROM medicines WHERE barcode = ?"
        current_qty = self.db.fetch_one(query_check, (barcode,))
        
        if current_qty and current_qty[0] >= quantity_sold:
            new_qty = current_qty[0] - quantity_sold
            query_update = "UPDATE medicines SET quantity = ? WHERE barcode = ?"
            return self.db.execute_query(query_update, (new_qty, barcode))
        return False

    def delete_medicine(self, barcode):
        """حذف دواء بواسطة الباركود"""
        query = "DELETE FROM medicines WHERE barcode = ?"
        return self.db.execute_query(query, (barcode,))

    # ── Notification / Alert helpers ─────────────────────────────────

    def get_notifications(self,
                          expiry_warn_days: int = 60,
                          low_stock_threshold: int = 5) -> list:
        """
        Scan the medicines table and return a list of alert dicts.

        Each dict:
            level   : "critical" | "warning"
            type    : "expired" | "expiring" | "out_of_stock" | "low_stock"
            barcode, name, detail (str), days (int|None), qty (int)

        Ordering: critical first, then by days_until_expiry ascending.
        """
        from datetime import date, timedelta
        today       = date.today()
        rows        = self.db.fetch_all(
            "SELECT barcode, name, quantity, expiry_date FROM medicines"
        )
        alerts = []

        for barcode, name, qty, expiry_raw in (rows or []):
            qty = int(qty or 0)

            # ── Parse expiry ──────────────────────────────────────────
            exp_date  = None
            days_left = None
            try:
                s = str(expiry_raw or "").strip()
                if "-" in s:
                    exp_date = date.fromisoformat(s)
                elif "/" in s:
                    from datetime import datetime as _dt
                    exp_date = _dt.strptime(s, "%d/%m/%Y").date()
                if exp_date:
                    days_left = (exp_date - today).days
            except Exception:
                pass

            # ── Expiry alerts ─────────────────────────────────────────
            if exp_date is not None:
                if days_left < 0:
                    alerts.append({
                        "level": "critical", "type": "expired",
                        "barcode": barcode, "name": name,
                        "detail": f"Expired {abs(days_left)}d ago"
                                  f"  ({exp_date.strftime('%d/%m/%Y')})",
                        "days": days_left, "qty": qty,
                    })
                elif days_left == 0:
                    alerts.append({
                        "level": "critical", "type": "expired",
                        "barcode": barcode, "name": name,
                        "detail": "Expires TODAY",
                        "days": 0, "qty": qty,
                    })
                elif days_left <= expiry_warn_days:
                    level = "critical" if days_left <= 7 else "warning"
                    alerts.append({
                        "level": level, "type": "expiring",
                        "barcode": barcode, "name": name,
                        "detail": f"Expires in {days_left}d"
                                  f"  ({exp_date.strftime('%d/%m/%Y')})",
                        "days": days_left, "qty": qty,
                    })

            # ── Stock alerts ──────────────────────────────────────────
            if qty == 0:
                alerts.append({
                    "level": "critical", "type": "out_of_stock",
                    "barcode": barcode, "name": name,
                    "detail": "Out of stock — 0 units remaining",
                    "days": days_left, "qty": 0,
                })
            elif qty < low_stock_threshold:
                alerts.append({
                    "level": "warning", "type": "low_stock",
                    "barcode": barcode, "name": name,
                    "detail": f"Low stock — only {qty} unit"
                              f"{'s' if qty != 1 else ''} left",
                    "days": days_left, "qty": qty,
                })

        def _sort_key(a):
            return (0 if a["level"] == "critical" else 1,
                    a["days"] if a["days"] is not None else 9999)

        alerts.sort(key=_sort_key)
        return alerts

    def is_medicine_expired(self, barcode: str) -> bool:
        """Return True if the medicine's expiry_date is today or in the past."""
        from datetime import date
        row = self.db.fetch_one(
            "SELECT expiry_date FROM medicines WHERE barcode = ?", (barcode,)
        )
        if not row:
            return False
        try:
            s = str(row[0] or "").strip()
            if "-" in s:
                exp = date.fromisoformat(s)
            elif "/" in s:
                from datetime import datetime as _dt
                exp = _dt.strptime(s, "%d/%m/%Y").date()
            else:
                return False
            return exp <= date.today()
        except Exception:
            return False