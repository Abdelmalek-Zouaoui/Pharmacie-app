"""
model/supplier_model.py
-----------------------
Supplier data model — Smart Pharmacy Management System.

DB tables:
    suppliers          (supplier_id, name, company, phone, email,
                        address, wilaya, notes, created_at)
    supplier_medicines (id, supplier_id, medicine_type, brand_names,
                        unit_price, last_order_date, notes)
"""


class SupplierModel:
    def __init__(self, db_manager):
        self.db = db_manager
        self._ensure_tables()

    # ── Schema bootstrap ─────────────────────────────────────────────

    def _ensure_tables(self):
        self.db.execute_query("""
            CREATE TABLE IF NOT EXISTS suppliers (
                supplier_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                name         TEXT    NOT NULL,
                company      TEXT    DEFAULT '',
                phone        TEXT    DEFAULT '',
                email        TEXT    DEFAULT '',
                address      TEXT    DEFAULT '',
                wilaya       TEXT    DEFAULT '',
                notes        TEXT    DEFAULT '',
                created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """, ())

        self.db.execute_query("""
            CREATE TABLE IF NOT EXISTS supplier_medicines (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                supplier_id     INTEGER NOT NULL,
                medicine_type   TEXT    NOT NULL,
                brand_names     TEXT    DEFAULT '',
                unit_price      REAL    DEFAULT 0,
                last_order_date TEXT    DEFAULT '',
                notes           TEXT    DEFAULT '',
                FOREIGN KEY (supplier_id) REFERENCES suppliers (supplier_id)
                    ON DELETE CASCADE
            )
        """, ())

    # ── Suppliers CRUD ───────────────────────────────────────────────

    def add_supplier(self, name: str, company: str = "", phone: str = "",
                     email: str = "", address: str = "", wilaya: str = "",
                     notes: str = "") -> int | None:
        """Insert a new supplier. Returns the new supplier_id or None."""
        ok = self.db.execute_query(
            """INSERT INTO suppliers
               (name, company, phone, email, address, wilaya, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (name, company, phone, email, address, wilaya, notes)
        )
        if not ok:
            return None
        row = self.db.fetch_one(
            "SELECT MAX(supplier_id) FROM suppliers", ()
        )
        return row[0] if row else None

    def get_all_suppliers(self) -> list[dict]:
        rows = self.db.fetch_all(
            """SELECT supplier_id, name, company, phone, email,
                      address, wilaya, notes, created_at
               FROM suppliers ORDER BY name""", ()
        )
        return [self._supplier_row(r) for r in (rows or [])]

    def get_supplier(self, supplier_id: int) -> dict | None:
        row = self.db.fetch_one(
            """SELECT supplier_id, name, company, phone, email,
                      address, wilaya, notes, created_at
               FROM suppliers WHERE supplier_id = ?""", (supplier_id,)
        )
        return self._supplier_row(row) if row else None

    def update_supplier(self, supplier_id: int, name: str, company: str,
                        phone: str, email: str, address: str,
                        wilaya: str, notes: str) -> bool:
        return bool(self.db.execute_query(
            """UPDATE suppliers
               SET name=?, company=?, phone=?, email=?,
                   address=?, wilaya=?, notes=?
               WHERE supplier_id=?""",
            (name, company, phone, email, address, wilaya, notes, supplier_id)
        ))

    def delete_supplier(self, supplier_id: int) -> bool:
        return bool(self.db.execute_query(
            "DELETE FROM suppliers WHERE supplier_id = ?", (supplier_id,)
        ))

    def supplier_exists_by_name(self, name: str) -> bool:
        row = self.db.fetch_one(
            "SELECT 1 FROM suppliers WHERE LOWER(name)=LOWER(?)", (name,)
        )
        return row is not None

    # ── Supplier medicines CRUD ──────────────────────────────────────

    def add_supplier_medicine(self, supplier_id: int, medicine_type: str,
                              brand_names: str = "", unit_price: float = 0,
                              last_order_date: str = "", notes: str = "") -> bool:
        return bool(self.db.execute_query(
            """INSERT INTO supplier_medicines
               (supplier_id, medicine_type, brand_names,
                unit_price, last_order_date, notes)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (supplier_id, medicine_type, brand_names,
             unit_price, last_order_date, notes)
        ))

    def get_supplier_medicines(self, supplier_id: int) -> list[dict]:
        rows = self.db.fetch_all(
            """SELECT id, supplier_id, medicine_type, brand_names,
                      unit_price, last_order_date, notes
               FROM supplier_medicines
               WHERE supplier_id = ?
               ORDER BY medicine_type""",
            (supplier_id,)
        )
        return [self._med_row(r) for r in (rows or [])]

    def delete_supplier_medicine(self, row_id: int) -> bool:
        return bool(self.db.execute_query(
            "DELETE FROM supplier_medicines WHERE id = ?", (row_id,)
        ))

    def get_supplier_medicine_summary(self) -> list[dict]:
        """
        Returns one row per supplier with a comma-joined list of
        medicine types they supply — used for the main table overview.
        """
        rows = self.db.fetch_all(
            """SELECT s.supplier_id, s.name, s.company, s.phone,
                      s.wilaya,
                      GROUP_CONCAT(sm.medicine_type, ', ') AS types,
                      COUNT(sm.id) AS product_count
               FROM suppliers s
               LEFT JOIN supplier_medicines sm
                      ON s.supplier_id = sm.supplier_id
               GROUP BY s.supplier_id
               ORDER BY s.name""", ()
        )
        if not rows:
            return []
        return [
            {
                "supplier_id":   r[0],
                "name":          r[1] or "",
                "company":       r[2] or "",
                "phone":         r[3] or "",
                "wilaya":        r[4] or "",
                "types":         r[5] or "—",
                "product_count": r[6] or 0,
            }
            for r in rows
        ]

    # ── Private helpers ──────────────────────────────────────────────

    @staticmethod
    def _supplier_row(r) -> dict:
        return {
            "supplier_id": r[0], "name":      r[1] or "",
            "company":     r[2] or "",        "phone":   r[3] or "",
            "email":       r[4] or "",        "address": r[5] or "",
            "wilaya":      r[6] or "",        "notes":   r[7] or "",
            "created_at":  r[8] or "",
        }

    @staticmethod
    def _med_row(r) -> dict:
        return {
            "id":              r[0], "supplier_id":    r[1],
            "medicine_type":   r[2] or "", "brand_names": r[3] or "",
            "unit_price":      float(r[4] or 0),
            "last_order_date": r[5] or "",  "notes":       r[6] or "",
        }