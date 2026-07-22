import customtkinter as ctk
from tkinter import messagebox, filedialog
from model.db_manager import DBManager
from model.user_model import UserModel
from model.medicine_model import MedicineModel
from view.admin.sales_view import SalesView
from view.auth_view import LoginView
from view.admin.dashboard import DashboardView
from view.admin.add_medicine import AddMedicineView
from view.admin.medicine_list import MedicineListView
from view.admin.alert_list_view import AlertListView
from view.admin.user_mgmt import UserMgmtView
from view.admin.supplier_view import SupplierView
from view.admin.settings_view import SettingsView
from view.admin.attendance_view import AttendanceView
from view.admin.customer_view import CustomerView
from view.admin.report_view import ReportView
from view.admin.disposal_view import DisposalView
from view.change_password_dialog import open_change_password
from model.supplier_model import SupplierModel
from model.attendance_model import AttendanceModel
from model.customer_model import CustomerModel
from model.disposal_model import DisposalModel
from model.report_model import ReportModel
from backup_manager import BackupManager
from localization import t, LANG_CODES
import os
import matplotlib.pyplot as plt
import logging
from datetime import datetime, date
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

class PharmacyApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")   
        self.geometry("1280x850")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.db = DBManager()
        self.user_model       = UserModel(self.db)
        self.med_model        = MedicineModel(self.db)
        self.supplier_model   = SupplierModel(self.db)
        self.attendance_model = AttendanceModel(self.db)
        self.customer_model   = CustomerModel(self.db)
        self.disposal_model   = DisposalModel(self.db)
        self.report_model     = ReportModel(self.db)

        # ── Apply saved theme BEFORE drawing anything ───────────────────
        _saved_theme = self.db.get_setting("theme", "dark")
        ctk.set_appearance_mode(_saved_theme)

        # ── Backup manager ──────────────────────────────────────────────
        _db_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "database", "pharmacy.db"
        )
        self.backup_mgr = BackupManager(db_path=_db_path)

        # Intercept the window close button so we can run the auto-backup
        self.protocol("WM_DELETE_WINDOW", self._on_app_close)

        self._cart = {}           # cart lives here — never reset during navigation
        self._selected_image_path = None
        self._edit_mode = False   # True when editing an existing medicine

        # ── Restore saved language (persisted across sessions) ──────────
        self.current_lang = self.db.get_setting("language", "en")

        # ── Session ────────────────────────────────────────────────────
        # Set by on_login(); cleared by show_login_page().
        # Keys: user_id (int), username (str), role (str)
        self.current_user: dict = {}

        self._ensure_default_admin()

        # Set window title from saved app_name (falls back to default)
        self.title(f"⚕  {self.get_app_name()}  —  Smart Pharmacy System")
        self.show_login_page()

    def _ensure_default_admin(self):
        admin_exists = self.db.fetch_one("SELECT * FROM users WHERE username = ?", ('admin',))
        if not admin_exists:
            self.user_model.add_user("admin", "admin123", "admin")

    # ─────────────────────────── App Identity ─────────────────────────

    def get_app_name(self) -> str:
        """Return the current pharmacy / app name from the settings table."""
        return self.db.get_setting("app_name", "ZOUAOUI TECH PHARMA")

    def get_all_identity_settings(self) -> dict:
        """Return all four identity fields as a dict (used by SettingsView)."""
        return {
            "app_name":     self.db.get_setting("app_name",     "ZOUAOUI TECH PHARMA"),
            "app_subtitle": self.db.get_setting("app_subtitle", "Pharmacie — Algeria"),
            "app_address":  self.db.get_setting("app_address",  ""),
            "app_phone":    self.db.get_setting("app_phone",    ""),
        }

    # ─────────────────────────── Theme / Appearance ───────────────────

    def get_current_theme(self) -> str:
        """Return the saved theme: 'dark' | 'light' | 'system'."""
        return self.db.get_setting("theme", "dark")

    def set_theme(self, mode: str):
        """
        Persist and apply a new appearance mode immediately.

        mode : 'dark' | 'light' | 'system'

        Strategy: save to DB → call ctk.set_appearance_mode() → rebuild the
        current page.  Rebuilding is necessary because CTk only applies the
        new appearance mode to *newly constructed* widgets.
        We do NOT touch any existing widget references after rebuild — doing
        so causes TclError because the old widgets are destroyed.
        """
        valid = {"dark", "light", "system"}
        if mode not in valid:
            return
        self.db.set_setting("theme", mode)
        ctk.set_appearance_mode(mode)

        # Rebuild the active page — every widget is re-created in the new mode.
        # The new dashboard's _build_sidebar() reads the saved theme from DB
        # and sets the toggle switch position correctly, so no extra call needed.
        try:
            if self.current_user:
                self.show_dashboard()
            else:
                self.show_login_page()
        except Exception as e:
            logging.warning(f"set_theme rebuild error: {e}")

    def toggle_appearance_mode(self):
        """
        Toggle between dark and light.  'system' counts as dark for toggle purposes.
        Saves to DB and rebuilds the current view.
        """
        current = self.get_current_theme()
        new_mode = "light" if current == "dark" else "dark"
        self.set_theme(new_mode)
        return new_mode

    def on_save_app_identity(self, data: dict):
        """
        Validate and persist all four pharmacy identity fields.
        On success: updates the window title immediately.
        """
        name = data.get("app_name", "").strip()
        if not name:
            if hasattr(self.current_view, "show_identity_message"):
                self.current_view.show_identity_message(
                    "App name cannot be empty.", success=False)
            return

        # Save all four fields
        fields = ["app_name", "app_subtitle", "app_address", "app_phone"]
        errors = []
        for key in fields:
            ok = self.db.set_setting(key, data.get(key, "").strip())
            if not ok:
                errors.append(key)

        if errors:
            if hasattr(self.current_view, "show_identity_message"):
                self.current_view.show_identity_message(
                    f"Failed to save: {', '.join(errors)}", success=False)
            return

        # ── Update window title immediately ──────────────────────
        self.title(f"⚕  {name}  —  Smart Pharmacy System")

        if hasattr(self.current_view, "show_identity_message"):
            self.current_view.show_identity_message(
                f"Saved!  App name is now  '{name}'", success=True)

    def clear_screen(self):
        """
        Destroy all child widgets of the main window.
        Closes any live matplotlib figure first so memory is released
        and the _on_destroy handler on the canvas widget doesn't crash.
        """
        # Close the matplotlib figure if the current view owns one
        if hasattr(self, "current_view"):
            fig = getattr(self.current_view, "_fig", None)
            if fig is not None:
                try:
                    plt.close(fig)
                except Exception:
                    pass
        for widget in self.winfo_children():
            widget.destroy()

    # ────────────────────────── الملاحة (Navigation) ──────────────────────────

    def show_login_page(self):
        self.clear_screen()
        self.current_user = {}   # clear session on logout
        self.current_view = LoginView(parent=self, controller=self)

    def show_dashboard(self):
        self.clear_screen()
        self.current_view = DashboardView(
            parent=self, controller=self,
            lang=self.current_lang,
            role=self.current_user.get("role", "admin"),
            username=self.current_user.get("username", "Admin"),
        )
        self.refresh_dashboard_data()

    def switch_language(self, lang_code: str):
        """
        Called by the dashboard's language selector.
        Persists the choice to the database so it is restored on next login,
        then live-updates the current view without a full page rebuild.
        """
        if lang_code not in ("en", "fr"):
            return                         # ignore unknown codes
        self.current_lang = lang_code
        self.db.set_setting("language", lang_code)   # ← persist across sessions

        # Update in-place — apply_lang() re-labels every translatable widget
        if hasattr(self.current_view, "apply_lang"):
            self.current_view.apply_lang(lang_code)

    def show_medicine_list(self):
        self.clear_screen()
        self.current_view = MedicineListView(parent=self, controller=self)
        self.current_view.render_medicines(self.med_model.get_all_medicines())

    def show_add_medicine(self):
        self.clear_screen()
        self._selected_image_path = None   # reset for each new medicine form
        self._edit_mode = False
        self.current_view = AddMedicineView(parent=self, controller=self)

    def open_edit_medicine(self, med_data: dict):
        """Open AddMedicineView pre-filled with an existing medicine's data."""
        self.clear_screen()
        self._selected_image_path = None
        self._edit_mode = True
        self._editing_barcode = med_data.get("barcode", "")
        self.current_view = AddMedicineView(parent=self, controller=self)
        self.current_view.set_edit_mode(True)
        self.current_view.populate_form(med_data)

    def show_sales_page(self):
        self.clear_screen()
        # Do NOT reset self._cart here — cart persists across UI refreshes
        self.current_view = SalesView(parent=self, controller=self)
        # Re-render whatever is already in the cart (e.g. after navigating back)
        self._update_sales_ui()

    # ── Pages only admins may visit ───────────────────────────────────
    _ADMIN_ONLY_PAGES = {"dashboard", "medicines", "add_medicine",
                         "low_stock", "expiring", "users", "suppliers",
                         "attendance", "customers", "reports",
                         "disposal", "settings"}

    def navigate(self, page_key: str):
        if page_key in self._ADMIN_ONLY_PAGES and not self._is_admin():
            messagebox.showwarning("Access Denied",
                "⛔  Admin privileges required.\n\n"
                f"Your role ({self.current_user.get('role','employee')}) "
                "does not have access to this page.")
            return

        if page_key == "dashboard":      self.show_dashboard()
        elif page_key == "medicines":    self.show_medicine_list()
        elif page_key == "add_medicine": self.show_add_medicine()
        elif page_key == "sales":        self.show_sales_page()
        elif page_key == "low_stock":    self.show_low_stock()
        elif page_key == "expiring":     self.show_expiring()
        elif page_key == "users":        self.show_users()
        elif page_key == "suppliers":    self.show_suppliers()
        elif page_key == "attendance":   self.show_attendance()
        elif page_key == "customers":    self.show_customers()
        elif page_key == "reports":      self.show_reports()
        elif page_key == "disposal":     self.show_disposal()
        elif page_key == "settings":     self.show_settings()
        elif page_key == "change_password":
            self._open_change_password()
        elif page_key == "logout":
            self._do_logout()

    def show_users(self):
        self.clear_screen()
        self.current_view = UserMgmtView(parent=self, controller=self)
        self.current_view.render(self.user_model.get_all_users())

    # ─────────────────────── Password Change ─────────────────────────

    def _open_change_password(self):
        uid      = self.current_user.get("user_id")
        username = self.current_user.get("username", "")
        if uid:
            open_change_password(self, self, uid, username)

    def on_change_password(self, user_id: int, current_pw: str, new_pw: str):
        """Verify current password then update. Returns (ok, error_msg)."""
        username = self.current_user.get("username", "")
        if not self.user_model.authenticate(username, current_pw):
            return False, "Current password is incorrect."
        ok = self.user_model.update_password(user_id, new_pw)
        return (True, "") if ok else (False, "Failed to update password.")

    # ─────────────────────── Customers ───────────────────────────────

    def show_customers(self):
        self.clear_screen()
        self.current_view = CustomerView(parent=self, controller=self)
        self.current_view.render(self.customer_model.get_all_customers())

    def on_add_customer(self, data: dict):
        name = data.get("name", "").strip()
        if not name:
            messagebox.showerror("Error", "Customer name is required.")
            return
        cid = self.customer_model.add_customer(
            name, data.get("phone",""), data.get("email",""),
            data.get("address",""), data.get("notes",""))
        if cid:
            if hasattr(self.current_view, "close_dialog"):
                self.current_view.close_dialog()
            self.current_view.render(self.customer_model.get_all_customers())
        else:
            messagebox.showerror("Error", "Could not save customer.")

    def on_delete_customer(self, customer_id: int):
        self.customer_model.delete_customer(customer_id)
        self.current_view.render(self.customer_model.get_all_customers())

    def on_view_customer(self, customer_id: int):
        c = self.customer_model.get_customer(customer_id)
        sales = self.customer_model.get_customer_sales(customer_id)
        total = self.customer_model.get_total_purchases(customer_id)
        if not c:
            return
        msg = (f"👤  {c['name']}\n"
               f"📞  {c.get('phone') or '—'}\n"
               f"✉️   {c.get('email') or '—'}\n"
               f"📍  {c.get('address') or '—'}\n\n"
               f"Purchases: {len(sales)} transactions\n"
               f"Total spent: {total:,.2f} DA")
        messagebox.showinfo("Customer Details", msg)

    # ─────────────────────── Reports ─────────────────────────────────

    def show_reports(self):
        self.clear_screen()
        self.current_view = ReportView(parent=self, controller=self)
        today = date.today().isoformat()
        self._load_daily_report(today)

    def on_load_report(self, date_str: str, tab: str):
        try:
            date.fromisoformat(date_str)
        except Exception:
            messagebox.showerror("Invalid Date", "Use format YYYY-MM-DD")
            return
        if tab == "daily":
            self._load_daily_report(date_str)
        elif tab == "monthly":
            self._load_monthly_report(date_str)
        elif tab == "reorder":
            self._load_reorder()

    def _load_daily_report(self, date_str: str):
        sales = self.report_model.get_daily_report(date_str)
        if hasattr(self.current_view, "render_daily"):
            self.current_view.render_daily(sales)

    def _load_monthly_report(self, date_str: str):
        y, m = int(date_str[:4]), int(date_str[5:7])
        import calendar as _cal
        last_day = _cal.monthrange(y, m)[1]
        start = f"{y}-{m:02d}-01"
        end   = f"{y}-{m:02d}-{last_day:02d}"
        data = self.report_model.get_period_summary(start, end)
        if hasattr(self.current_view, "render_monthly"):
            self.current_view.render_monthly(data)

    def _load_reorder(self):
        items = self.report_model.get_reorder_suggestions()
        if hasattr(self.current_view, "render_reorder"):
            self.current_view.render_reorder(items)

    def on_export_report_pdf(self, date_str: str, tab: str):
        """Generate a PDF report and open it."""
        try:
            import os
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas as _canvas
            reports_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")
            os.makedirs(reports_dir, exist_ok=True)
            fname = f"report_{tab}_{date_str}.pdf"
            fpath = os.path.join(reports_dir, fname)
            W, H = A4
            c = _canvas.Canvas(fpath, pagesize=A4)
            app_name = self.get_app_name()
            c.setFont("Helvetica-Bold", 16)
            c.drawCentredString(W/2, H-50, app_name.upper())
            c.setFont("Helvetica", 11)
            c.drawCentredString(W/2, H-70, f"Report: {tab.title()} — {date_str}")
            c.line(40, H-85, W-40, H-85)
            y = H - 110
            c.setFont("Helvetica", 10)
            if tab == "daily":
                sales = self.report_model.get_daily_report(date_str)
                total = sum(s["total"] for s in sales)
                c.drawString(40, y, f"Date: {date_str}   Transactions: {len(sales)}   Total: {total:,.2f} DA"); y -= 20
                c.line(40, y, W-40, y); y -= 15
                for s in sales:
                    if y < 60: c.showPage(); y = H-60
                    c.drawString(40, y, f"#{s['sale_id']}  {str(s['sale_date'])[11:16]}  "
                        f"{s.get('cashier','—')}  {len(s['items'])} items  {s['total']:,.2f} DA"); y -= 14
            elif tab == "monthly":
                try:
                    y2, m2 = int(date_str[:4]), int(date_str[5:7])
                    import calendar as _cal
                    last_day = _cal.monthrange(y2, m2)[1]
                    data = self.report_model.get_period_summary(
                        f"{y2}-{m2:02d}-01", f"{y2}-{m2:02d}-{last_day:02d}")
                    c.drawString(40, y, f"Period: {data['start']} → {data['end']}   "
                        f"Transactions: {data['tx_count']}   Revenue: {data['total_revenue']:,.2f} DA"); y -= 20
                    c.line(40, y, W-40, y); y -= 15
                    for i,m in enumerate(data.get("top_medicines",[])):
                        if y < 60: c.showPage(); y = H-60
                        c.drawString(40, y, f"{i+1}. {m['name']}  —  {m['units']} units  —  {m['revenue']:,.2f} DA"); y -= 14
                except Exception: pass
            elif tab == "reorder":
                items = self.report_model.get_reorder_suggestions()
                c.drawString(40, y, f"Reorder List — {len(items)} items"); y -= 20
                c.line(40, y, W-40, y); y -= 15
                for item in items:
                    if y < 60: c.showPage(); y = H-60
                    c.drawString(40, y, f"• {item['name']}  (stock: {item['qty']})  "
                        f"Suppliers: {(item.get('suppliers') or '—')[:40]}"); y -= 14
            c.save()
            try:
                os.startfile(fpath)
            except Exception:
                messagebox.showinfo("Report Saved", f"Saved to:\n{fpath}")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e))

    def on_generate_po(self, barcode: str, name: str):
        """Generate a simple purchase-order PDF for one medicine."""
        try:
            import os
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas as _canvas
            po_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "purchase_orders")
            os.makedirs(po_dir, exist_ok=True)
            fname = f"PO_{barcode}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
            fpath = os.path.join(po_dir, fname)
            W, H = A4
            c = _canvas.Canvas(fpath, pagesize=A4)
            app_name = self.get_app_name()
            c.setFont("Helvetica-Bold", 14)
            c.drawCentredString(W/2, H-50, f"PURCHASE ORDER — {app_name}")
            c.setFont("Helvetica", 11)
            c.drawString(40, H-90, f"Date: {date.today().strftime('%d/%m/%Y')}")
            c.drawString(40, H-110, f"Medicine: {name}")
            c.drawString(40, H-126, f"Barcode: {barcode}")
            med = self.med_model.search_medicine(barcode)
            if med:
                m = med[0]
                c.drawString(40, H-142, f"Current Stock: {m.get('quantity','—')}")
                c.drawString(40, H-158, f"Min Stock: {m.get('min_stock','5')}")
            c.drawString(40, H-180, "Please supply the above medicine at your earliest convenience.")
            c.line(40, H-200, W-40, H-200)
            c.setFont("Helvetica-Oblique", 9)
            c.drawString(40, 40, f"Generated by {app_name} — {datetime.now().strftime('%d/%m/%Y %H:%M')}")
            c.save()
            try:
                os.startfile(fpath)
            except Exception:
                messagebox.showinfo("PO Saved", f"Saved to:\n{fpath}")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e))

    # ─────────────────────── Disposal ────────────────────────────────

    def show_disposal(self):
        self.clear_screen()
        self.current_view = DisposalView(parent=self, controller=self)
        self.current_view.render(self.disposal_model.get_all())

    def on_log_disposal(self, data: dict):
        barcode  = data.get("barcode","").strip()
        name     = data.get("name","").strip()
        reason   = data.get("reason","Expired")
        notes    = data.get("notes","")
        try:
            qty = int(data.get("quantity","0"))
        except ValueError:
            messagebox.showerror("Error", "Quantity must be a number.")
            return
        if not barcode or not name or qty <= 0:
            messagebox.showerror("Error", "Barcode, name and quantity are required.")
            return
        uid = self.current_user.get("user_id")
        ok = self.disposal_model.log_disposal(barcode, name, qty, reason, uid, notes)
        if ok:
            # Reduce stock in medicines table
            self.med_model.reduce_stock(barcode, qty)
            if hasattr(self.current_view, "close_dialog"):
                self.current_view.close_dialog()
            self.current_view.render(self.disposal_model.get_all())
        else:
            messagebox.showerror("Error", "Could not save disposal record.")

    # ─────────────────────── Attendance Management ────────────────────

    def show_attendance(self):
        self.clear_screen()
        self.current_view = AttendanceView(parent=self, controller=self)
        # Populate employee filter for history tab
        users = self.user_model.get_all_users()
        self.current_view.set_employee_filter(users)
        # Load today's data into the default tab
        self.current_view.render_today(self.attendance_model.get_all_today())

    def get_today_attendance(self) -> list:
        return self.attendance_model.get_all_today()

    def get_monthly_attendance(self, year: int, month: int) -> list:
        return self.attendance_model.get_monthly_summary(year, month)

    def get_employee_history(self, user_id: int) -> list:
        return self.attendance_model.get_employee_history(user_id)

    def on_mark_absent_today(self, user_id: int):
        ok = self.attendance_model.upsert_today_absent(user_id)
        if ok:
            # Refresh the today tab
            self.current_view.render_today(self.attendance_model.get_all_today())
        else:
            messagebox.showerror("Error", "Could not update attendance record.")

    def on_update_attendance(self, att_id: int, data: dict):
        ok = self.attendance_model.update_record(
            att_id=att_id,
            check_in=data.get("check_in", ""),
            check_out=data.get("check_out", ""),
            status=data.get("status", "Present"),
            notes=data.get("notes", ""),
        )
        if ok:
            # Refresh whichever tab is active
            if hasattr(self.current_view, "render_today"):
                self.current_view.render_today(self.attendance_model.get_all_today())
        else:
            messagebox.showerror("Error", "Could not save attendance changes.")

    # ─────────────────────── Supplier Management ──────────────────────

    def show_suppliers(self):
        self.clear_screen()
        self.current_view = SupplierView(parent=self, controller=self)
        self._refresh_supplier_roster()

    def _refresh_supplier_roster(self):
        """Reload the full supplier list into the view."""
        if hasattr(self.current_view, "render_suppliers"):
            data = self.supplier_model.get_supplier_medicine_summary()
            self.current_view.render_suppliers(data)

    def on_save_supplier(self, data: dict):
        """Validate and save a new supplier."""
        name = data.get("name", "").strip()
        if not name:
            self.current_view.show_form_message("Supplier name is required.", success=False)
            return
        if len(name) < 3:
            self.current_view.show_form_message("Name must be at least 3 characters.", success=False)
            return
        if self.supplier_model.supplier_exists_by_name(name):
            self.current_view.show_form_message(f"'{name}' already exists.", success=False)
            return

        sid = self.supplier_model.add_supplier(
            name=name,
            company=data.get("company", ""),
            phone=data.get("phone", ""),
            email=data.get("email", ""),
            address=data.get("address", ""),
            wilaya=data.get("wilaya", ""),
            notes=data.get("notes", ""),
        )
        if sid:
            self.current_view.show_form_message(f"Supplier '{name}' added successfully!", success=True)
            self.current_view.clear_supplier_form()
            self._refresh_supplier_roster()
        else:
            self.current_view.show_form_message("Failed to save supplier. Try again.", success=False)

    def on_delete_supplier(self, supplier_id: int, name: str):
        ok = self.supplier_model.delete_supplier(supplier_id)
        if ok:
            self.current_view.show_form_message(f"'{name}' deleted.", success=True)
            if self.current_view._selected_supplier_id == supplier_id:
                self.current_view._selected_supplier_id = None
                self.current_view.render_supplier_medicines([], "")
            self._refresh_supplier_roster()
        else:
            self.current_view.show_form_message("Delete failed.", success=False)

    def on_select_supplier(self, supplier_id: int):
        """Load a supplier's medicine types into the right-hand panel."""
        sup = self.supplier_model.get_supplier(supplier_id)
        meds = self.supplier_model.get_supplier_medicines(supplier_id)
        name = sup["name"] if sup else ""
        self.current_view.render_supplier_medicines(meds, name)
        # Refresh roster to highlight selected row
        self._refresh_supplier_roster()

    def on_add_supplier_medicine(self, data: dict):
        """Add a medicine type to a supplier."""
        med_type = data.get("medicine_type", "").strip()
        sid      = data.get("supplier_id")
        if not med_type or not sid:
            self.current_view.show_form_message("Select a supplier first.", success=False)
            return

        ok = self.supplier_model.add_supplier_medicine(
            supplier_id=sid,
            medicine_type=med_type,
            brand_names=data.get("brand_names", ""),
        )
        if ok:
            meds = self.supplier_model.get_supplier_medicines(sid)
            sup  = self.supplier_model.get_supplier(sid)
            self.current_view.render_supplier_medicines(meds, sup["name"] if sup else "")
            self._refresh_supplier_roster()
        else:
            self.current_view.show_form_message("Could not add medicine type.", success=False)

    def on_delete_supplier_medicine(self, row_id: int, supplier_id: int):
        ok = self.supplier_model.delete_supplier_medicine(row_id)
        if ok:
            meds = self.supplier_model.get_supplier_medicines(supplier_id)
            sup  = self.supplier_model.get_supplier(supplier_id)
            self.current_view.render_supplier_medicines(meds, sup["name"] if sup else "")
            self._refresh_supplier_roster()
        else:
            self.current_view.show_form_message("Could not remove medicine type.", success=False)

    def show_low_stock(self):
        """Show all medicines whose quantity is low (< 10, matching the dashboard card)."""
        self.clear_screen()
        self.current_view = AlertListView(parent=self, controller=self, mode="low_stock")
        low = [m for m in self.med_model.get_all_medicines()
               if int(m.get("quantity", 0)) < 10]
        self.current_view.render(low)

    def show_expiring(self):
        """Show all medicines expiring within 30 days."""
        from datetime import date, timedelta, datetime as _dt
        self.clear_screen()
        self.current_view = AlertListView(parent=self, controller=self, mode="expiring")
        soon = date.today() + timedelta(days=30)
        expiring = []
        for m in self.med_model.get_all_medicines():
            try:
                exp = m.get("expiry_date", "")
                d = date.fromisoformat(str(exp)) if "-" in str(exp) \
                    else _dt.strptime(str(exp), "%d/%m/%Y").date()
                if date.today() <= d <= soon:
                    expiring.append(m)
            except Exception:
                pass
        self.current_view.render(expiring)

    # ────────────────────────── منطق المبيعات (Sales Logic) ──────────────────────────

    def on_add_to_cart(self, barcode):
        print(f"[DEBUG] on_add_to_cart called — barcode: '{barcode}'")

        results = self.med_model.search_medicine(barcode)
        print(f"[DEBUG] search_medicine result: {results}")

        if not results:
            self.current_view.show_feedback(t("msg_not_found", self.current_lang), success=False)
            return

        med   = results[0]
        name  = med.get('name')  or med.get('medicine_name') or "Unknown"
        price = float(med.get('price') or med.get('selling_price') or 0)
        qty_in_stock = int(med.get('quantity') or 0)
        print(f"[DEBUG] Medicine found — name: '{name}', price: {price}, stock: {qty_in_stock}")

        # ── Guard 1: Expired medicine ─────────────────────────────────
        if self.med_model.is_medicine_expired(barcode):
            self.current_view.show_feedback(
                f"⛔  {name} is EXPIRED and cannot be sold.", success=False
            )
            return

        # ── Guard 2: Out of stock ──────────────────────────────────────
        if qty_in_stock <= 0:
            self.current_view.show_feedback(
                f"📦  {name} is out of stock.", success=False
            )
            return

        if barcode in self._cart:
            self._cart[barcode]['qty'] += 1
        else:
            self._cart[barcode] = {
                "barcode": barcode,
                "name":    name,
                "price":   price,
                "qty":     1,
            }

        print(f"[DEBUG] Cart after update: {self._cart}")
        self._update_sales_ui()
        added_msg = t("msg_added", self.current_lang).format(name=name)
        self.current_view.show_feedback(added_msg, success=True)

        # Beep on successful scan (Windows only — safe no-op on other platforms)
        try:
            import winsound
            winsound.Beep(1000, 150)
        except Exception:
            pass

    def on_remove_from_cart(self, barcode):
        if barcode in self._cart:
            del self._cart[barcode]
        self._update_sales_ui()

    def on_qty_change(self, barcode, delta):
        if barcode not in self._cart:
            return
        self._cart[barcode]['qty'] += delta
        if self._cart[barcode]['qty'] <= 0:
            del self._cart[barcode]
        self._update_sales_ui()

    def on_clear_cart(self):
        self._cart = {}
        self.current_view.clear_cart()
        self.current_view.set_total("0.00 DA")

    def _update_sales_ui(self):
        print(f"[DEBUG] _update_sales_ui — rebuilding cart with {len(self._cart)} item(s)")
        self.current_view.clear_cart()
        total_all = 0
        for bc, item in self._cart.items():
            subtotal = item['price'] * item['qty']
            total_all += subtotal
            row = {
                "barcode":  bc,
                "name":     item['name'],
                "price":    f"{item['price']:.2f}",
                "qty":      item['qty'],
                "subtotal": f"{subtotal:.2f}",
            }
            print(f"[DEBUG]   add_cart_row: {row}")
            self.current_view.add_cart_row(row)
        self.current_view.set_total(f"{total_all:.2f} DA")

    def on_checkout(self):
        if not self._cart:
            return

        # Snapshot the view reference now — it may change before the after() fires
        checkout_view = self.current_view
        checkout_view.show_loading(True)

        # 1. Reduce stock for each item
        for bc, item in self._cart.items():
            if hasattr(self.med_model, 'reduce_stock'):
                self.med_model.reduce_stock(bc, item['qty'])

        # 2. Record the sale in the sales table
        grand_total = sum(i['price'] * i['qty'] for i in self._cart.values())
        self.db.execute_query(
            "INSERT INTO sales (total_amount) VALUES (?)", (grand_total,)
        )

        # 3. Finalize after a short delay — pass the view ref so we don't
        #    depend on self.current_view still pointing to the SalesView
        self.after(1000, lambda: self._finalize_checkout(checkout_view))

    def _finalize_checkout(self, sales_view=None):
        """Complete the checkout: generate PDF, reset cart UI, show confirmation."""
        self._generate_pdf_invoice()

        # Use the passed view ref; fall back to current_view if not supplied
        view = sales_view if sales_view is not None else self.current_view

        # Only touch the view if it still exists in the widget tree
        try:
            if view is not None and view.winfo_exists():
                view.show_loading(False)
                view.clear_cart()
                view.set_total("0.00 DA")
        except Exception:
            pass

        self._cart = {}
        messagebox.showinfo(
            t("tx_success_title", self.current_lang),
            t("tx_success", self.current_lang)
        )

    def _generate_pdf_invoice(self):
        # ── Path setup ────────────────────────────────────────────────────
        base_dir     = os.path.dirname(os.path.abspath(__file__))
        invoices_dir = os.path.join(base_dir, "invoices")
        os.makedirs(invoices_dir, exist_ok=True)

        invoice_no = datetime.now().strftime("%Y%m%d%H%M%S")
        file_path  = os.path.join(invoices_dir, f"invoice_{invoice_no}.pdf")

        # ── 80 mm thermal paper dimensions ───────────────────────────────
        # 80 mm wide  = 226.77 pt  →  we use 227 pt
        # Printable area with 4 mm margins each side = 204 pt usable width
        # Height is calculated dynamically so the receipt isn't padded with
        # blank space — thermal printers cut at the real content boundary.
        MM       = 2.834645669   # 1 mm in points
        W        = 80  * MM      # 226.77 pt  — full page width
        MARGIN   = 4   * MM      # 11.34 pt   — left & right margin
        USABLE   = W - 2 * MARGIN

        # Estimate total height — header grows if address/phone are set
        _extra_header = (
            (10 if self.db.get_setting("app_address") else 0) +
            (10 if self.db.get_setting("app_phone")   else 0)
        )
        HEADER_H   = 90 + _extra_header   # logo + optional lines + date + divider
        COL_HDR_H  = 28                   # column header row
        ROW_H      = 18                   # height per item row
        FOOTER_H   = 55                   # divider + total + thank-you
        n_items    = len(self._cart)
        PAGE_H     = HEADER_H + COL_HDR_H + (n_items * ROW_H) + FOOTER_H + 20

        c = canvas.Canvas(file_path, pagesize=(W, PAGE_H))

        # ReportLab origin is bottom-left; we draw top-down so start at top
        y = PAGE_H - 10

        # ── Header: pharmacy name (dynamic from settings) ────────────────
        pharmacy_name = self.get_app_name()
        pharmacy_sub  = self.db.get_setting("app_subtitle", "Pharmacie — Algeria")
        pharmacy_addr = self.db.get_setting("app_address",  "")
        pharmacy_tel  = self.db.get_setting("app_phone",    "")

        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(W / 2, y, pharmacy_name.upper())
        y -= 14

        c.setFont("Helvetica", 7)
        c.drawCentredString(W / 2, y, pharmacy_sub)
        y -= 10

        if pharmacy_addr:
            c.drawCentredString(W / 2, y, pharmacy_addr)
            y -= 10
        if pharmacy_tel:
            c.drawCentredString(W / 2, y, f"Tél: {pharmacy_tel}")
            y -= 10

        # Thin divider
        c.setLineWidth(0.5)
        c.line(MARGIN, y, W - MARGIN, y)
        y -= 10

        # Date & invoice number
        c.setFont("Helvetica", 7)
        c.drawString(MARGIN, y, f"Date:    {datetime.now().strftime('%d/%m/%Y  %H:%M')}")
        y -= 10
        c.drawString(MARGIN, y, f"Ticket:  #{invoice_no[-6:]}")   # last 6 digits — fits nicely
        y -= 10

        # Bold divider
        c.setLineWidth(1)
        c.line(MARGIN, y, W - MARGIN, y)
        y -= 14

        # ── Column headers ────────────────────────────────────────────────
        # Layout (points from left margin):
        #   Item name  — left-aligned,  0 .. 110 pt
        #   Qty        — right-aligned, at 130 pt
        #   Unit price — right-aligned, at 160 pt
        #   Subtotal   — right-aligned, at USABLE
        X_NAME  = MARGIN
        X_QTY   = MARGIN + 112
        X_PRICE = MARGIN + 145
        X_SUB   = MARGIN + USABLE

        c.setFont("Helvetica-Bold", 7)
        c.drawString      (X_NAME,  y, "Item")
        c.drawRightString (X_QTY,   y, "Qty")
        c.drawRightString (X_PRICE, y, "Price")
        c.drawRightString (X_SUB,   y, "Total")
        y -= 4

        c.setLineWidth(0.5)
        c.line(MARGIN, y, W - MARGIN, y)
        y -= 12

        # ── Item rows ─────────────────────────────────────────────────────
        grand_total = 0
        c.setFont("Helvetica", 7)

        for bc, item in self._cart.items():
            subtotal     = item['price'] * item['qty']
            grand_total += subtotal

            # Truncate long names so they don't overflow the 80 mm width
            name = str(item['name'])
            if len(name) > 18:
                name = name[:17] + "…"

            c.drawString      (X_NAME,  y, name)
            c.drawRightString (X_QTY,   y, str(item['qty']))
            c.drawRightString (X_PRICE, y, f"{item['price']:.2f}")
            c.drawRightString (X_SUB,   y, f"{subtotal:.2f}")
            y -= ROW_H

        # ── Footer: total + thank-you ─────────────────────────────────────
        c.setLineWidth(1)
        c.line(MARGIN, y, W - MARGIN, y)
        y -= 14

        c.setFont("Helvetica-Bold", 9)
        c.drawString      (MARGIN, y, "TOTAL")
        c.drawRightString (X_SUB,  y, f"{grand_total:.2f} DA")
        y -= 18

        c.setLineWidth(0.5)
        c.line(MARGIN, y, W - MARGIN, y)
        y -= 12

        c.setFont("Helvetica", 7)
        c.drawCentredString(W / 2, y, "Thank you for your visit!")

        c.save()
        os.startfile(file_path)

    # ────────────────────────── منطق الإدارة ──────────────────────────

    def on_login(self):
        u, p = self.current_view.get_credentials()
        result = self.user_model.authenticate(u, p)
        if not result:
            self.current_view.show_error(t("msg_invalid_login", self.current_lang))
            return

        user_id, username, role = result
        self.current_user = {"user_id": user_id, "username": username, "role": role}

        # ── Record check-in (non-blocking; errors are logged, never crash) ──
        try:
            self.attendance_model.check_in(user_id)
            logging.info(f"Check-in recorded for user_id={user_id} ({username})")
        except Exception as e:
            logging.warning(f"Attendance check-in failed for {username}: {e}")

        # Route to the correct landing page based on role
        if self._is_admin():
            self.show_dashboard()
        else:
            self.show_sales_page()

    def _do_logout(self):
        """Record check-out then navigate to the login screen."""
        uid = self.current_user.get("user_id")
        if uid:
            try:
                self.attendance_model.check_out(uid)
                logging.info(f"Check-out recorded for user_id={uid}")
            except Exception as e:
                logging.warning(f"Attendance check-out failed for user_id={uid}: {e}")
        self.show_login_page()

    def _is_admin(self) -> bool:
        """Return True if the currently logged-in user has the admin role."""
        return self.current_user.get("role") == "admin"

    def get_monthly_sales_data(self) -> dict:
        """
        Query the sales table for every day in the current month.

        Returns
        -------
        dict  {day_of_month (int): total_revenue (float)}
              e.g. {1: 4500.0, 3: 12300.5, ...}
              Days with no sales are absent (the chart treats them as 0).
        """
        from datetime import date
        today = date.today()
        # First and last day of current month as ISO strings
        first = f"{today.year}-{today.month:02d}-01"
        # last day: use next month's first day minus 1 day
        import calendar
        last_day = calendar.monthrange(today.year, today.month)[1]
        last  = f"{today.year}-{today.month:02d}-{last_day:02d}"

        try:
            rows = self.db.fetch_all(
                """
                SELECT
                    CAST(strftime('%d', sale_date) AS INTEGER) AS day,
                    SUM(total_amount)                          AS total
                FROM   sales
                WHERE  date(sale_date) BETWEEN ? AND ?
                GROUP  BY day
                ORDER  BY day
                """,
                (first, last)
            )
            return {int(row[0]): float(row[1]) for row in rows if row[1]}
        except Exception:
            return {}   # sales table absent or empty — chart shows flat line

    def refresh_dashboard_data(self):
        all_meds  = self.med_model.get_all_medicines()
        total     = len(all_meds)
        low_stock = sum(1 for m in all_meds if 0 < int(m.get('quantity', 0)) < 10)
        out_stock = sum(1 for m in all_meds if int(m.get('quantity', 0)) == 0)

        # Expiring within 30 days
        from datetime import date, timedelta
        soon = date.today() + timedelta(days=30)
        expiring = 0
        for m in all_meds:
            try:
                exp = m.get('expiry_date', '')
                if '-' in str(exp):
                    d = date.fromisoformat(str(exp))
                else:
                    from datetime import datetime as _dt
                    d = _dt.strptime(str(exp), "%d/%m/%Y").date()
                if date.today() <= d <= soon:
                    expiring += 1
            except Exception:
                pass

        # Today's sales total
        try:
            today_sales = self.med_model.get_today_sales_total()
            sales_str = f"{today_sales:,.2f} DA"
        except Exception:
            sales_str = "0.00 DA"

        # Low stock label: show both low and out-of-stock
        low_display = str(low_stock)
        if out_stock:
            low_display = f"{low_stock}  (0: {out_stock})"

        self.current_view.update_stat_cards(
            total=str(total),
            low=low_display,
            expiring=str(expiring),
            sales=sales_str
        )

        # ── Redraw monthly sales chart (isolated — never blocks stat cards) ──
        if hasattr(self.current_view, "update_chart"):
            try:
                self.current_view.update_chart(self.get_monthly_sales_data())
            except Exception as e:
                print(f"[chart] update_chart error (non-fatal): {e}")

        # ── Rebuild alerts panel ──────────────────────────────────────────
        if hasattr(self.current_view, "update_alerts"):
            try:
                alerts = self.med_model.get_notifications(
                    expiry_warn_days=60, low_stock_threshold=5
                )
                self.current_view.update_alerts(alerts)
            except Exception as e:
                print(f"[alerts] update_alerts error (non-fatal): {e}")

    def on_browse_image(self):
        """Open a file dialog and show the chosen image in the view."""
        from tkinter import filedialog
        from PIL import Image
        path = filedialog.askopenfilename(
            title="Select Medicine Image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.webp *.bmp")]
        )
        if not path:
            return
        try:
            img = Image.open(path)
            self._selected_image_path = path
            self.current_view.set_image_preview(img, os.path.basename(path))
        except Exception as e:
            self.current_view.show_bar_message(f"Could not open image: {e}", success=False)

    def on_remove_image(self):
        """Clear the stored image path when the user removes the preview."""
        self._selected_image_path = None

    def on_save_medicine(self):
        data = self.current_view.get_form_data()
        # entry_barcode is disabled in edit mode — use the stored barcode
        barcode = self._editing_barcode if self._edit_mode else data.get("barcode", "").strip()

        if not barcode:
            self.current_view.show_bar_message(t("msg_barcode_req", self.current_lang), success=False)
            self.current_view.highlight_field_error("entry_barcode")
            return

        try:
            price    = float(data.get('selling_price') or data.get('price') or 0)
            quantity = int(data.get('quantity') or 0)
        except ValueError:
            self.current_view.show_bar_message(t("msg_invalid_pq", self.current_lang), success=False)
            return

        image_path = getattr(self, '_selected_image_path', None)

        if self._edit_mode:
            ok = self.med_model.update_medicine(
                barcode, data['name'], data['generic_name'],
                price, quantity, data['expiry_date'],
                source_img=image_path
            )
            if ok:
                self._selected_image_path = None
                self._edit_mode = False
                self.current_view.show_bar_message(t("msg_updated", self.current_lang), success=True)
                self.current_view.set_edit_mode(False)
            else:
                self.current_view.show_bar_message(t("msg_update_error", self.current_lang), success=False)
        else:
            if self.med_model.medicine_exists(barcode):
                self.current_view.show_bar_message(t("msg_duplicate", self.current_lang), success=False)
                self.current_view.highlight_field_error("entry_barcode")
                return
            if self.med_model.add_medicine(
                barcode, data['name'], data['generic_name'],
                price, quantity, data['expiry_date'],
                source_img=image_path
            ):
                self._selected_image_path = None
                self.current_view.show_bar_message(t("msg_saved", self.current_lang), success=True)
                self.current_view.clear_form()
            else:
                self.current_view.show_bar_message(t("msg_save_error", self.current_lang), success=False)

    def on_search(self, query):
        self.current_view.render_medicines(self.med_model.search_medicine(query))

    def on_print_barcode_label(self, barcode: str):
        """Generate a 40x25mm barcode label PDF and open it."""
        try:
            import os
            from reportlab.lib.pagesizes import mm
            from reportlab.pdfgen import canvas as _canvas
            results = self.med_model.search_medicine(barcode)
            if not results:
                messagebox.showerror("Not Found", f"Medicine '{barcode}' not found.")
                return
            med = results[0]
            name  = med.get("name", "—")
            price = med.get("price", "—")
            exp   = med.get("expiry_date", "—")
            labels_dir = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "barcode_labels")
            os.makedirs(labels_dir, exist_ok=True)
            fname = f"label_{barcode}.pdf"
            fpath = os.path.join(labels_dir, fname)
            # 40 mm × 25 mm label
            W, H = 40 * mm, 25 * mm
            c = _canvas.Canvas(fpath, pagesize=(W, H))
            # Pharmacy name top
            c.setFont("Helvetica-Bold", 5)
            app_name = self.get_app_name()
            c.drawCentredString(W / 2, H - 5, app_name[:30])
            # Medicine name
            c.setFont("Helvetica-Bold", 6)
            name_disp = name[:28]
            c.drawCentredString(W / 2, H - 12, name_disp)
            # Barcode as text (real barcode rendering requires python-barcode library)
            c.setFont("Helvetica", 5)
            c.drawCentredString(W / 2, H - 18, f"|||||||  {barcode}  |||||||")
            c.setFont("Courier-Bold", 5)
            c.drawCentredString(W / 2, H - 23, barcode)
            # Price and expiry bottom
            c.setFont("Helvetica", 4.5)
            c.drawString(2 * mm, 2, f"Price: {price} DA")
            c.drawRightString(W - 2 * mm, 2, f"Exp: {exp}")
            c.save()
            try:
                os.startfile(fpath)
            except Exception:
                messagebox.showinfo("Label Saved", f"Label saved to:\n{fpath}")
        except Exception as e:
            messagebox.showerror("Label Error", str(e))

    def on_delete_medicine(self, barcode):
        if self.med_model.delete_medicine(barcode):
            self.show_medicine_list()

    # ────────────────────────── Employee / User Management ──────────────────────────

    def on_create_employee(self, data: dict):
        """Validate form data and create a new employee account."""
        username         = data.get("username", "").strip()
        password         = data.get("password", "")
        confirm_password = data.get("confirm_password", "")
        full_name        = data.get("full_name", "").strip()
        phone            = data.get("phone", "").strip()
        role             = data.get("role", "employee")
        notes            = data.get("notes", "").strip()

        # ── Validation ───────────────────────────────────────────────
        if not username:
            self.current_view.show_form_message("Username is required.", success=False)
            return
        if len(username) < 3:
            self.current_view.show_form_message(
                "Username must be at least 3 characters.", success=False)
            return
        if not password:
            self.current_view.show_form_message("Password is required.", success=False)
            return
        if len(password) < 6:
            self.current_view.show_form_message(
                "Password must be at least 6 characters.", success=False)
            return
        if password != confirm_password:
            self.current_view.show_form_message(
                "Passwords do not match.", success=False)
            return
        if self.user_model.user_exists(username):
            self.current_view.show_form_message(
                f"Username '{username}' is already taken.", success=False)
            return

        # ── Create ───────────────────────────────────────────────────
        ok = self.user_model.add_user(
            username, password, role,
            full_name=full_name, phone=phone, notes=notes
        )
        if ok:
            self.current_view.show_form_message(
                f"Account @{username} created successfully!", success=True)
            self.current_view.clear_form()
            # Refresh the table to show the new employee immediately
            self.current_view.render(self.user_model.get_all_users())
        else:
            self.current_view.show_form_message(
                "Error: could not create account.", success=False)

    def on_delete_employee(self, user_id: int, username: str):
        ok = self.user_model.delete_user(user_id)
        if ok:
            self.current_view.render(self.user_model.get_all_users())
        else:
            messagebox.showerror(
                "Cannot Delete",
                f"Could not delete @{username}.\n"
                "You cannot remove the last admin account."
            )

    # ─────────────────────────── App Lifecycle ────────────────────────

    def _on_app_close(self):
        """
        Called when the user clicks the window ✕ button.
        Runs an automatic DB backup, then destroys the window.
        Backup failures are logged but never block shutdown.
        """
        logging.info("App closing — running auto-backup…")
        try:
            ok, msg = self.backup_mgr.auto_backup()
            if ok:
                logging.info(f"Auto-backup on exit: {msg}")
            else:
                logging.warning(f"Auto-backup failed on exit: {msg}")
        except Exception as e:
            logging.error(f"Unexpected backup error on exit: {e}")
        finally:
            self.destroy()

    # ─────────────────────────── Settings / Backup ────────────────────

    def show_settings(self):
        self.clear_screen()
        self.current_view = SettingsView(parent=self, controller=self)
        # Populate identity fields with current saved values
        if hasattr(self.current_view, "set_identity_fields"):
            self.current_view.set_identity_fields(self.get_all_identity_settings())
        # Populate theme selector with saved preference
        if hasattr(self.current_view, "set_theme_value"):
            self.current_view.set_theme_value(self.get_current_theme())
        # Populate language selector with saved preference
        if hasattr(self.current_view, "set_language_value"):
            self.current_view.set_language_value(self.current_lang)
        self._refresh_settings_view()

    def _refresh_settings_view(self):
        if hasattr(self.current_view, "refresh"):
            stats   = self.backup_mgr.get_backup_stats()
            backups = self.backup_mgr.get_backup_list()
            self.current_view.refresh(stats, backups)

    def get_backup_stats(self) -> dict:
        return self.backup_mgr.get_backup_stats()

    def get_backup_list(self) -> list:
        return self.backup_mgr.get_backup_list()

    def on_manual_backup_here(self):
        """Backup immediately to the default backups/ folder."""
        ok, msg = self.backup_mgr.auto_backup()
        if ok:
            # Extract just filename for a clean message
            fname = os.path.basename(msg)
            self.current_view.show_backup_message(
                f"Backup saved: {fname}", success=True)
        else:
            self.current_view.show_backup_message(
                f"Backup failed: {msg}", success=False)
        self._refresh_settings_view()

    def on_manual_backup_choose(self):
        """Let the admin pick a custom destination (USB, network, etc.)."""
        dest = filedialog.askdirectory(
            title="Choose backup destination folder",
            mustexist=True
        )
        if not dest:
            return   # user cancelled dialog

        ok, msg = self.backup_mgr.manual_backup(dest)
        if ok:
            fname = os.path.basename(msg)
            self.current_view.show_backup_message(
                f"Saved to: {fname}", success=True)
        else:
            self.current_view.show_backup_message(
                f"Failed: {msg}", success=False)

    def on_delete_old_backups(self):
        """Purge backups older than 30 days after admin confirmation."""
        confirm = messagebox.askyesno(
            "Delete Old Backups",
            "This will permanently delete all automatic backup files\n"
            "older than 30 days from the backup folder.\n\n"
            "Are you sure?",
            icon="warning"
        )
        if not confirm:
            return
        removed = self.backup_mgr.purge_old_backups()
        if removed:
            self.current_view.show_backup_message(
                f"Deleted {removed} old backup file(s).", success=True)
        else:
            self.current_view.show_backup_message(
                "No backups older than 30 days found.", success=True)
        self._refresh_settings_view()

if __name__ == "__main__":
    app = PharmacyApp()
    app.mainloop()