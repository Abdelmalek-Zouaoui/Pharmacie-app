"""model/customer_model.py — Customer / Patient records."""
class CustomerModel:
    def __init__(self, db):
        self.db = db

    def add_customer(self, name, phone="", email="", address="", notes=""):
        ok = self.db.execute_query(
            "INSERT INTO customers (name,phone,email,address,notes) VALUES (?,?,?,?,?)",
            (name.strip(), phone.strip(), email.strip(), address.strip(), notes.strip()))
        if ok:
            row = self.db.fetch_one("SELECT last_insert_rowid()")
            return row[0] if row else None
        return None

    def get_all_customers(self):
        rows = self.db.fetch_all(
            "SELECT customer_id,name,phone,email,address,notes,created_at FROM customers ORDER BY name")
        return [{"customer_id":r[0],"name":r[1],"phone":r[2],"email":r[3],
                 "address":r[4],"notes":r[5],"created_at":r[6]} for r in (rows or [])]

    def search_customers(self, q):
        like = f"%{q}%"
        rows = self.db.fetch_all(
            "SELECT customer_id,name,phone,email,address,notes,created_at FROM customers "
            "WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? ORDER BY name",
            (like, like, like))
        return [{"customer_id":r[0],"name":r[1],"phone":r[2],"email":r[3],
                 "address":r[4],"notes":r[5],"created_at":r[6]} for r in (rows or [])]

    def get_customer(self, customer_id):
        r = self.db.fetch_one(
            "SELECT customer_id,name,phone,email,address,notes FROM customers WHERE customer_id=?",
            (customer_id,))
        if not r: return None
        return {"customer_id":r[0],"name":r[1],"phone":r[2],"email":r[3],"address":r[4],"notes":r[5]}

    def update_customer(self, customer_id, name, phone="", email="", address="", notes=""):
        return bool(self.db.execute_query(
            "UPDATE customers SET name=?,phone=?,email=?,address=?,notes=? WHERE customer_id=?",
            (name.strip(), phone.strip(), email.strip(), address.strip(), notes.strip(), customer_id)))

    def delete_customer(self, customer_id):
        return bool(self.db.execute_query(
            "DELETE FROM customers WHERE customer_id=?", (customer_id,)))

    def link_sale_to_customer(self, sale_id, customer_id):
        self.db.execute_query(
            "INSERT OR REPLACE INTO sale_customers (sale_id,customer_id) VALUES (?,?)",
            (sale_id, customer_id))

    def get_customer_sales(self, customer_id):
        rows = self.db.fetch_all(
            "SELECT s.sale_id, s.sale_date, s.total_amount FROM sales s "
            "JOIN sale_customers sc ON sc.sale_id=s.sale_id "
            "WHERE sc.customer_id=? ORDER BY s.sale_date DESC", (customer_id,))
        return [{"sale_id":r[0],"sale_date":r[1],"total_amount":r[2]} for r in (rows or [])]

    def get_total_purchases(self, customer_id):
        r = self.db.fetch_one(
            "SELECT COALESCE(SUM(s.total_amount),0) FROM sales s "
            "JOIN sale_customers sc ON sc.sale_id=s.sale_id WHERE sc.customer_id=?",
            (customer_id,))
        return float(r[0]) if r else 0.0