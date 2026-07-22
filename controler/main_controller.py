from model.user_model import UserModel
from model.medicine_model import MedicineModel
from view.auth_view import LoginView
from view.admin.dashboard import DashboardView
from view.admin.add_medicine import AddMedicineView

class AppController:
    def __init__(self, root, db_manager):
        self.root = root
        self.db = db_manager
        
        # تهيئة الموديلات (النماذج)
        self.user_model = UserModel(self.db)
        self.med_model = MedicineModel(self.db)
        
        # بدء البرنامج بصفحة تسجيل الدخول
        self.show_login()

    def show_login(self):
        self.clear_root()
        self.current_view = LoginView(parent=self.root, controller=self)

    def show_dashboard(self):
        self.clear_root()
        self.current_view = DashboardView(parent=self.root, controller=self)
        # تحديث بيانات الإحصائيات فور فتح اللوحة
        self.refresh_dashboard_stats()

    def show_add_medicine(self):
        self.clear_root()
        self.current_view = AddMedicineView(parent=self.root, controller=self)

    def clear_root(self):
        """تفريغ النافذة من أي واجهة سابقة"""
        for widget in self.root.winfo_children():
            widget.destroy()

    # ────────────────────────── منطق الأزرار ──────────────────────────

    def on_login(self):
        username, password = self.current_view.get_credentials()
        user = self.user_model.authenticate(username, password)
        
        if user:
            self.show_dashboard()
        else:
            self.current_view.show_error("بيانات الدخول خاطئة!")

    def navigate(self, page_key):
        """التنقل من القائمة الجانبية"""
        if page_key == "medicines":
            self.show_add_medicine()
        elif page_key == "dashboard":
            self.show_dashboard()
        elif page_key == "logout":
            self.show_login()

    def refresh_dashboard_stats(self):
        """جلب بيانات حقيقية من قاعدة البيانات للوحة التحكم"""
        # مثال:
        # total = len(self.med_model.get_all_medicines())
        # self.current_view.update_stat_cards(total=str(total), ...)
        pass