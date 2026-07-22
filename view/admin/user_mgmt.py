"""
view/admin/user_mgmt.py
-----------------------
Employee Account Management — full-page table + modal add form.
"""
import customtkinter as ctk
from tkinter import messagebox

# ─────────────────────────── Colour tokens (light, dark) ──────────────
# Pass any token directly to fg_color / text_color — CTk resolves
# to index [0] in light mode and [1] in dark mode automatically.
BG_DARK     = ("#F0F2F5", "#242424")
BG_SIDEBAR  = ("#E2E8F0", "#1a1a2e")
BG_CARD     = ("#FFFFFF", "#2d2d2d")
BG_INPUT    = ("#F1F5F9", "#1e1e2e")
BG_HEADER   = ("#E8EEFA", "#1a1a2e")
BG_ODD      = ("#F8FAFC", "#2a2a2a")
BG_EVEN     = ("#F1F5F9", "#323232")
BG_HOVER    = ("#E2E8F0", "#3a3a3a")
ACCENT_BLUE  = "#1f538d"
ACCENT_TEAL  = "#2fa572"
ACCENT_AMBER = "#f59e0b"
ACCENT_RED   = "#ef4444"
ACCENT_PURPLE= "#7c3aed"
ACCENT_GREEN = "#16a34a"
TEXT_LIGHT  = ("#1a1a1a", "#e2e8f0")
TEXT_MUTED  = ("#64748b", "#94a3b8")
TEXT_HEAD   = ("#1d4ed8", "#7dd3fc")
BORDER_CLR  = ("#D1D5DB", "#374151")
BORDER_FOC  = "#1f538d"
SUCCESS_BG  = ("#d1fae5", "#1a3a2e")
ERROR_BG    = ("#fee2e2", "#3a1a1a")

# ── Aliases — legacy names used in widget code map to canonical tuples ──
BG_ROW_ODD   = BG_ODD       # medicine_list, alert_list, user_mgmt
BG_ROW_EVEN  = BG_EVEN
BG_ROW_HOVER = BG_HOVER
BG_HEADER_ROW = BG_HEADER   # medicine_list, alert_list
BG_MAIN      = BG_DARK      # alert_list, medicine_list, add_medicine
BG_TOPBAR    = BG_SIDEBAR   # medicine_list, alert_list, add_medicine
BG_UPLOAD    = BG_INPUT     # add_medicine
TEXT_HEADER  = TEXT_HEAD   # alias: original name used in widget code
BORDER_FOCUS = BORDER_FOC  # alias: original name used in widget code



ROLE_COLORS = {"admin": ACCENT_PURPLE, "pharmacist": ACCENT_BLUE,
               "cashier": ACCENT_TEAL, "employee": ACCENT_AMBER}
ROLE_ICONS  = {"admin": "👑", "pharmacist": "💊", "cashier": "🧾", "employee": "👤"}
ROLE_BG     = {"admin": "#2a1a4a", "pharmacist": "#1a2a4a",
               "cashier": "#1a3a2e", "employee": "#3a2e1a"}


class UserMgmtView(ctk.CTkFrame):
    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller
        self._dialog = None
        self._fields = {}

        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_table()

    # ── Header ────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_SIDEBAR, height=64, corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)
        hdr.grid_propagate(False)

        ctk.CTkButton(hdr, text="←  Back", width=90, height=36, corner_radius=8,
            fg_color="transparent", hover_color=ACCENT_BLUE, text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica", 13),
            command=lambda: self.controller and self.controller.navigate("dashboard")
        ).grid(row=0, column=0, padx=(16, 0), pady=14)

        tf = ctk.CTkFrame(hdr, fg_color="transparent")
        tf.grid(row=0, column=1, padx=20, pady=8, sticky="w")
        ctk.CTkLabel(tf, text="👥  Employee Accounts",
            font=ctk.CTkFont("Helvetica", 20, "bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(tf, text="Manage staff logins · Create · Delete",
            font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED
        ).grid(row=1, column=0, sticky="w")

        ctk.CTkButton(hdr, text="➕  Add Employee",
            width=160, height=38, corner_radius=10,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=self._open_add_dialog
        ).grid(row=0, column=2, padx=(0, 20), pady=13)

    # ── Full-width table ──────────────────────────────────────────────
    def _build_table(self):
        panel = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=16,
                             border_width=1, border_color=BORDER_CLR)
        panel.grid(row=1, column=0, sticky="nsew", padx=20, pady=16)
        panel.grid_rowconfigure(2, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        tb = ctk.CTkFrame(panel, fg_color="transparent")
        tb.grid(row=0, column=0, padx=16, pady=(14, 6), sticky="ew")
        tb.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(tb, text="🧑‍💼  Staff Roster",
            font=ctk.CTkFont("Helvetica", 15, "bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")
        self._count_badge = ctk.CTkLabel(tb, text="0 employees",
            font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED)
        self._count_badge.grid(row=0, column=2, sticky="e")

        cols = [("#",4,TEXT_MUTED),("Username",18,TEXT_HEADER),("Full Name",22,TEXT_HEADER),
                ("Role",12,TEXT_HEADER),("Phone",14,TEXT_MUTED),("Notes",20,TEXT_MUTED),("Actions",8,TEXT_MUTED)]
        hrow = ctk.CTkFrame(panel, fg_color=BG_HEADER, corner_radius=8)
        hrow.grid(row=1, column=0, padx=10, pady=(0,4), sticky="ew")
        for i,(lbl,w,clr) in enumerate(cols):
            hrow.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hrow, text=lbl, anchor="w",
                font=ctk.CTkFont("Helvetica", 11, "bold"), text_color=clr
            ).grid(row=0, column=i, padx=8, pady=8, sticky="w")

        self._rows_frame = ctk.CTkScrollableFrame(panel, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        self._rows_frame.grid(row=2, column=0, padx=10, pady=(0,12), sticky="nsew")
        self._rows_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self._rows_frame,
            text="👤  No employee accounts yet.\nClick  ➕ Add Employee  to create one.",
            font=ctk.CTkFont("Helvetica", 13), text_color=TEXT_MUTED, justify="center"
        ).grid(row=0, column=0, pady=80)

    def _add_table_row(self, idx, user):
        bg  = BG_ROW_ODD if idx % 2 == 0 else BG_ROW_EVEN
        row = ctk.CTkFrame(self._rows_frame, fg_color=bg, corner_radius=8, height=46)
        row.grid(row=idx, column=0, padx=2, pady=2, sticky="ew")
        row.grid_propagate(False)
        for i, w in enumerate([4,18,22,12,14,20,8]):
            row.grid_columnconfigure(i, weight=w)
        row.bind("<Enter>", lambda e, r=row: r.configure(fg_color=BG_ROW_HOVER))
        row.bind("<Leave>", lambda e, r=row, b=bg: r.configure(fg_color=b))

        uid       = user.get("user_id","")
        username  = user.get("username","")
        full_name = user.get("full_name") or "—"
        role      = user.get("role","employee").lower()
        phone     = user.get("phone") or "—"
        notes     = user.get("notes") or ""
        if len(notes) > 45: notes = notes[:43]+"…"

        def lbl(text, col, color=TEXT_LIGHT, bold=False):
            ctk.CTkLabel(row, text=text, anchor="w",
                font=ctk.CTkFont("Helvetica",12,"bold" if bold else "normal"),
                text_color=color).grid(row=0, column=col, padx=8, sticky="w")

        lbl(str(idx+1), 0, TEXT_MUTED)
        lbl(f"🔑 {username}", 1, TEXT_LIGHT, bold=True)
        lbl(full_name, 2, TEXT_MUTED)

        bf = ctk.CTkFrame(row, fg_color=ROLE_BG.get(role,"#2a2a2a"), corner_radius=6, height=26)
        bf.grid(row=0, column=3, padx=8, pady=10, sticky="w")
        ctk.CTkLabel(bf, text=f" {ROLE_ICONS.get(role,'👤')} {role.capitalize()} ",
            font=ctk.CTkFont("Helvetica",11,"bold"),
            text_color=ROLE_COLORS.get(role, ACCENT_AMBER)).pack(padx=2)

        lbl(phone, 4, TEXT_MUTED)
        lbl(notes, 5, TEXT_MUTED)

        if role != "admin":
            ctk.CTkButton(row, text="🗑", width=34, height=30, corner_radius=6,
                fg_color="transparent", hover_color="#3a1a1a",
                text_color=ACCENT_RED, font=ctk.CTkFont("Helvetica",14),
                command=lambda u=uid, n=username: self._on_delete(u, n)
            ).grid(row=0, column=6, padx=8, pady=8)

    def _on_delete(self, uid, username):
        ok = messagebox.askyesno("Confirm Delete",
            f"Permanently delete employee account:\n\n  @{username}\n\nThis cannot be undone.",
            icon="warning")
        if ok and self.controller:
            self.controller.on_delete_employee(uid, username)

    # ── Add Employee Modal ─────────────────────────────────────────────
    def _open_add_dialog(self):
        if self._dialog and self._dialog.winfo_exists():
            self._dialog.focus(); return

        dlg = ctk.CTkToplevel(self)
        dlg.title("Add Employee Account")
        dlg.geometry("480x640")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.configure(fg_color=BG_DARK)
        self._dialog = dlg
        self._fields = {}

        hdr = ctk.CTkFrame(dlg, fg_color=BG_SIDEBAR, height=56, corner_radius=0)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="➕  Create Employee Account",
            font=ctk.CTkFont("Helvetica",15,"bold"), text_color=TEXT_LIGHT
        ).pack(side="left", padx=20, pady=14)

        sf = ctk.CTkScrollableFrame(dlg, fg_color=BG_DARK,
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        sf.pack(fill="both", expand=True)
        sf.grid_columnconfigure(0, weight=1)

        self._form_msg = ctk.CTkLabel(sf, text="", height=32, corner_radius=8,
            font=ctk.CTkFont("Helvetica",11), text_color=ACCENT_TEAL,
            fg_color="transparent")
        self._form_msg.grid(row=0, column=0, padx=16, pady=(10,4), sticky="ew")

        r = 1
        def section(txt, row):
            ctk.CTkLabel(sf, text=txt, font=ctk.CTkFont("Helvetica",10,"bold"),
                text_color=TEXT_MUTED).grid(row=row, column=0, padx=20,
                pady=(12,2), sticky="w")

        def field(key, ph, row, show=""):
            e = ctk.CTkEntry(sf, placeholder_text=ph, height=38,
                fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
                corner_radius=8, text_color=TEXT_LIGHT,
                placeholder_text_color=TEXT_MUTED, show=show)
            e.grid(row=row, column=0, padx=16, pady=(0,4), sticky="ew")
            e.bind("<FocusIn>",  lambda ev, w=e: w.configure(border_color=BORDER_FOCUS))
            e.bind("<FocusOut>", lambda ev, w=e: w.configure(border_color=BORDER_CLR))
            self._fields[key] = e
            return e

        section("ACCOUNT CREDENTIALS", r);                         r+=1
        field("username",         "Username  (e.g. john_doe)",     r); r+=1
        field("password",         "Password  (min. 6 chars)",      r, show="•"); r+=1
        field("confirm_password", "Confirm password",               r, show="•"); r+=1

        section("PERSONAL INFORMATION", r);                        r+=1
        field("full_name", "Full name  (e.g. Ahmed Bouzid)",       r); r+=1
        field("phone",     "Phone  (optional)",                     r); r+=1

        section("ROLE", r);                                        r+=1
        role_menu = ctk.CTkOptionMenu(sf, values=["pharmacist","cashier","employee"],
            fg_color=BG_INPUT, button_color=ACCENT_BLUE,
            button_hover_color="#2563ab", dropdown_fg_color=BG_CARD,
            dropdown_hover_color=ACCENT_BLUE, text_color=TEXT_LIGHT,
            dropdown_text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica",12), height=38)
        role_menu.set("pharmacist")
        role_menu.grid(row=r, column=0, padx=16, pady=(0,4), sticky="ew"); r+=1
        self._fields["role"] = role_menu

        self._role_hint = ctk.CTkLabel(sf, text=self._role_hint_text("pharmacist"),
            font=ctk.CTkFont("Helvetica",10), text_color=TEXT_MUTED,
            wraplength=400, justify="left")
        self._role_hint.grid(row=r, column=0, padx=20, pady=(0,8), sticky="w"); r+=1
        role_menu.configure(command=self._on_role_change)

        section("NOTES  (optional)", r);                           r+=1
        notes_box = ctk.CTkTextbox(sf, height=70, fg_color=BG_INPUT,
            border_color=BORDER_CLR, border_width=1, corner_radius=8,
            text_color=TEXT_LIGHT, font=ctk.CTkFont("Helvetica",12))
        notes_box.grid(row=r, column=0, padx=16, pady=(0,8), sticky="ew"); r+=1
        notes_box.bind("<FocusIn>",  lambda e: notes_box.configure(border_color=BORDER_FOCUS))
        notes_box.bind("<FocusOut>", lambda e: notes_box.configure(border_color=BORDER_CLR))
        self._notes_box = notes_box

        ctk.CTkFrame(sf, height=1, fg_color=BORDER_CLR).grid(
            row=r, column=0, sticky="ew", padx=16, pady=(4,12)); r+=1

        btn_f = ctk.CTkFrame(sf, fg_color="transparent")
        btn_f.grid(row=r, column=0, padx=16, pady=(0,24), sticky="ew")
        btn_f.grid_columnconfigure(0, weight=1)
        btn_f.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(btn_f, text="✕  Cancel", height=44, corner_radius=10,
            fg_color=BG_INPUT, hover_color=BORDER_CLR, text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica",13),
            command=dlg.destroy
        ).grid(row=0, column=0, padx=(0,6), sticky="ew")

        ctk.CTkButton(btn_f, text="✔  Create Account", height=44, corner_radius=10,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            font=ctk.CTkFont("Helvetica",13,"bold"),
            command=self._on_create_click
        ).grid(row=0, column=1, padx=(6,0), sticky="ew")

    def _role_hint_text(self, role):
        return {"pharmacist":"💊 Full access to medicines and dispensing.",
                "cashier":   "🧾 Sales and checkout only.",
                "employee":  "👤 Basic access — view only."}.get(role,"")

    def _on_role_change(self, value):
        if hasattr(self,"_role_hint"): self._role_hint.configure(text=self._role_hint_text(value))

    def _on_create_click(self):
        if self.controller: self.controller.on_create_employee(self.get_form_data())

    # ── Public API ─────────────────────────────────────────────────────
    def render(self, users):
        for w in self._rows_frame.winfo_children(): w.destroy()
        visible = [u for u in users if u.get("role","").lower() != "admin"]
        self._count_badge.configure(text=f"{len(visible)} employee{'s' if len(visible)!=1 else ''}")
        if not visible:
            ctk.CTkLabel(self._rows_frame,
                text="👤  No employee accounts yet.\nClick  ➕ Add Employee  to create one.",
                font=ctk.CTkFont("Helvetica",13), text_color=TEXT_MUTED, justify="center"
            ).grid(row=0, column=0, pady=80)
            return
        for idx, user in enumerate(visible):
            self._add_table_row(idx, user)

    def show_form_message(self, msg, success=True):
        if not hasattr(self,"_form_msg") or not self._form_msg.winfo_exists(): return
        color = ACCENT_TEAL if success else ACCENT_RED
        bg    = "#1a3a2e"   if success else "#3a1a1a"
        icon  = "✔  "       if success else "✘  "
        self._form_msg.configure(text=f"{icon}{msg}", text_color=color, fg_color=bg)
        self._form_msg.after(4000, lambda: self._form_msg.configure(text="", fg_color="transparent")
                             if self._form_msg.winfo_exists() else None)
        if success and self._dialog and self._dialog.winfo_exists():
            self._dialog.after(1200, self._dialog.destroy)

    def clear_form(self):
        for w in self._fields.values():
            if isinstance(w, ctk.CTkEntry): w.delete(0,"end")
            elif isinstance(w, ctk.CTkOptionMenu): w.set("pharmacist")
        if hasattr(self,"_role_hint"): self._role_hint.configure(text=self._role_hint_text("pharmacist"))
        if hasattr(self,"_notes_box"): self._notes_box.delete("1.0","end")
        if hasattr(self,"_form_msg"):  self._form_msg.configure(text="", fg_color="transparent")

    def get_form_data(self):
        f = self._fields
        return {
            "username":         f["username"].get().strip()         if "username"         in f else "",
            "password":         f["password"].get()                 if "password"         in f else "",
            "confirm_password": f["confirm_password"].get()         if "confirm_password" in f else "",
            "full_name":        f["full_name"].get().strip()        if "full_name"        in f else "",
            "phone":            f["phone"].get().strip()            if "phone"            in f else "",
            "role":             f["role"].get()                     if "role"             in f else "employee",
            "notes":            self._notes_box.get("1.0","end").strip() if hasattr(self,"_notes_box") else "",
        }