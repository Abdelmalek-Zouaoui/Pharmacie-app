"""
view/admin/attendance_view.py
-----------------------------
Employee Attendance Management Page.
Smart Pharmacy Management System — Algeria.

Layout
------
Header bar  ← Back · Title · month/year selector · Refresh
Tab bar     [ Today's Attendance ]  [ Monthly Summary ]  [ Employee History ]

Today tab   — per-employee status table with inline mark-absent buttons
              + Edit Record dialog (triggered per row)
Monthly tab — summary cards (present/late/absent days, total hours per person)
History tab — pick an employee, see last 30 days

Controller callbacks expected
-----------------------------
controller.navigate(key)
controller.get_today_attendance()          → list[dict]
controller.get_monthly_attendance(y, m)    → list[dict]
controller.get_employee_history(user_id)   → list[dict]
controller.on_mark_absent_today(user_id)
controller.on_update_attendance(att_id, data: dict)
controller.get_all_users_for_filter()      → list[dict]  [{user_id, display}]
"""

import customtkinter as ctk
from tkinter import messagebox
from datetime import date

# ─────────────────────────── Colour tokens ────────────────────────────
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


STATUS_COLORS = {
    "Present": ACCENT_TEAL,
    "Late":    ACCENT_AMBER,
    "Absent":  ACCENT_RED,
}
STATUS_BG = {
    "Present": ("#d1fae5", "#1a3a2e"),
    "Late":    ("#fef9c3", "#3a2a00"),
    "Absent":  ("#fee2e2", "#3a1a1a"),
}


class AttendanceView(ctk.CTkFrame):
    """Admin Attendance & Work-Hours Management Page."""

    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller
        self._active_tab = "today"
        self._selected_user_id: int | None = None

        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_tab_bar()
        self._build_tab_content()

    # ══════════════════════════ HEADER ════════════════════════════════

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_SIDEBAR, height=64, corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(2, weight=1)
        hdr.grid_propagate(False)

        ctk.CTkButton(
            hdr, text="←  Back", width=90, height=36, corner_radius=8,
            fg_color="transparent", hover_color=ACCENT_BLUE,
            text_color=TEXT_MUTED, font=ctk.CTkFont("Helvetica", 13),
            command=lambda: self.controller and self.controller.navigate("dashboard")
        ).grid(row=0, column=0, padx=(16, 0), pady=14)

        tf = ctk.CTkFrame(hdr, fg_color="transparent")
        tf.grid(row=0, column=1, padx=20, sticky="w")
        ctk.CTkLabel(tf, text="🕐  Attendance & Work Hours",
                     font=ctk.CTkFont("Helvetica", 20, "bold"),
                     text_color=TEXT_LIGHT).grid(row=0, column=0, sticky="w")
        self._hdr_date = ctk.CTkLabel(
            tf, text=f"Today: {date.today().strftime('%A, %d %B %Y')}",
            font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED)
        self._hdr_date.grid(row=1, column=0, sticky="w")

        # Month selector (for monthly tab)
        ctrl = ctk.CTkFrame(hdr, fg_color="transparent")
        ctrl.grid(row=0, column=2, padx=20, sticky="e")

        months = ["January","February","March","April","May","June",
                  "July","August","September","October","November","December"]
        today = date.today()
        self._month_var = ctk.StringVar(value=months[today.month - 1])
        self._year_var  = ctk.StringVar(value=str(today.year))

        ctk.CTkOptionMenu(
            ctrl, values=months, variable=self._month_var,
            width=130, height=32, corner_radius=8,
            fg_color=BG_INPUT, button_color=ACCENT_BLUE,
            button_hover_color="#2563ab", dropdown_fg_color=BG_CARD,
            dropdown_hover_color=ACCENT_BLUE,
            text_color=TEXT_LIGHT, dropdown_text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 12),
            command=lambda _: self._on_month_change()
        ).grid(row=0, column=0, padx=(0, 6))

        years = [str(y) for y in range(today.year - 3, today.year + 2)]
        ctk.CTkOptionMenu(
            ctrl, values=years, variable=self._year_var,
            width=80, height=32, corner_radius=8,
            fg_color=BG_INPUT, button_color=ACCENT_BLUE,
            button_hover_color="#2563ab", dropdown_fg_color=BG_CARD,
            dropdown_hover_color=ACCENT_BLUE,
            text_color=TEXT_LIGHT, dropdown_text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 12),
            command=lambda _: self._on_month_change()
        ).grid(row=0, column=1, padx=(0, 10))

        ctk.CTkButton(
            ctrl, text="⟳  Refresh", width=100, height=32, corner_radius=8,
            fg_color=ACCENT_BLUE, hover_color="#2563ab",
            text_color="white", font=ctk.CTkFont("Helvetica", 12),
            command=self._on_refresh
        ).grid(row=0, column=2)

    # ══════════════════════════ TAB BAR ═══════════════════════════════

    def _build_tab_bar(self):
        bar = ctk.CTkFrame(self, fg_color=BG_CARD, height=46, corner_radius=0)
        bar.grid(row=1, column=0, sticky="ew")
        bar.grid_propagate(False)

        tabs = [
            ("today",   "📋  Today"),
            ("monthly", "📅  Monthly Summary"),
            ("history", "🔍  Employee History"),
        ]
        self._tab_btns: dict[str, ctk.CTkButton] = {}
        for i, (key, label) in enumerate(tabs):
            btn = ctk.CTkButton(
                bar, text=label, width=200, height=38, corner_radius=0,
                fg_color=ACCENT_BLUE if key == self._active_tab else "transparent",
                hover_color=ACCENT_BLUE,
                text_color=TEXT_LIGHT,
                font=ctk.CTkFont("Helvetica", 13, "bold" if key == self._active_tab else "normal"),
                command=lambda k=key: self._switch_tab(k)
            )
            btn.grid(row=0, column=i, padx=(16 if i == 0 else 2, 0), pady=4)
            self._tab_btns[key] = btn

    def _switch_tab(self, key: str):
        self._active_tab = key
        for k, btn in self._tab_btns.items():
            btn.configure(
                fg_color=ACCENT_BLUE if k == key else "transparent",
                font=ctk.CTkFont("Helvetica", 13, "bold" if k == key else "normal")
            )
        # Show the right panel
        for k, frame in self._tab_frames.items():
            if k == key:
                frame.grid()
            else:
                frame.grid_remove()
        self._on_refresh()

    # ══════════════════════ TAB CONTENT FRAMES ═══════════════════════

    def _build_tab_content(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.grid(row=2, column=0, sticky="nsew")
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self._tab_frames: dict[str, ctk.CTkFrame] = {}

        # ── Today ──
        tf = ctk.CTkFrame(container, fg_color="transparent")
        tf.grid(row=0, column=0, sticky="nsew")
        tf.grid_rowconfigure(1, weight=1)
        tf.grid_columnconfigure(0, weight=1)
        self._build_today_tab(tf)
        self._tab_frames["today"] = tf

        # ── Monthly ──
        mf = ctk.CTkFrame(container, fg_color="transparent")
        mf.grid(row=0, column=0, sticky="nsew")
        mf.grid_rowconfigure(1, weight=1)
        mf.grid_columnconfigure(0, weight=1)
        self._build_monthly_tab(mf)
        self._tab_frames["monthly"] = mf
        mf.grid_remove()

        # ── History ──
        hf = ctk.CTkFrame(container, fg_color="transparent")
        hf.grid(row=0, column=0, sticky="nsew")
        hf.grid_rowconfigure(1, weight=1)
        hf.grid_columnconfigure(0, weight=1)
        self._build_history_tab(hf)
        self._tab_frames["history"] = hf
        hf.grid_remove()

    # ─────────────────────── TODAY TAB ────────────────────────────────

    def _build_today_tab(self, parent):
        # Summary stat strip
        stats = ctk.CTkFrame(parent, fg_color="transparent")
        stats.grid(row=0, column=0, padx=16, pady=(12, 6), sticky="ew")
        for i in range(4):
            stats.grid_columnconfigure(i, weight=1)

        tiles = [
            ("👥", "Total Staff",   "_s_total",   ACCENT_BLUE),
            ("✅", "Present Today", "_s_present", ACCENT_TEAL),
            ("⏰", "Late Today",    "_s_late",    ACCENT_AMBER),
            ("❌", "Absent Today",  "_s_absent",  ACCENT_RED),
        ]
        for col, (icon, label, attr, color) in enumerate(tiles):
            tile = ctk.CTkFrame(stats, fg_color=BG_CARD, corner_radius=12,
                                border_width=1, border_color=color)
            tile.grid(row=0, column=col, padx=6, sticky="ew", ipady=6)
            ctk.CTkLabel(tile, text=icon,
                         font=ctk.CTkFont("Helvetica", 20), text_color=color
                         ).grid(row=0, column=0, padx=14, pady=(10, 0))
            v = ctk.CTkLabel(tile, text="0",
                             font=ctk.CTkFont("Helvetica", 28, "bold"),
                             text_color=color)
            v.grid(row=1, column=0, padx=14)
            setattr(self, attr, v)
            ctk.CTkLabel(tile, text=label,
                         font=ctk.CTkFont("Helvetica", 10), text_color=TEXT_MUTED
                         ).grid(row=2, column=0, padx=14, pady=(0, 10))

        # Table
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=1, border_color=BORDER_CLR)
        card.grid(row=1, column=0, padx=16, pady=(0, 16), sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        # Column headers
        cols = [
            ("#", 2), ("Employee", 20), ("Role", 10),
            ("Check-In", 12), ("Check-Out", 12),
            ("Hours", 8), ("Status", 10), ("Actions", 12),
        ]
        hdr = ctk.CTkFrame(card, fg_color=BG_HEADER, corner_radius=8)
        hdr.grid(row=0, column=0, padx=10, pady=(10, 4), sticky="ew")
        for i, (lbl, w) in enumerate(cols):
            hdr.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hdr, text=lbl, anchor="w",
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=TEXT_HEAD
                         ).grid(row=0, column=i, padx=8, pady=8, sticky="w")

        self._today_rows = ctk.CTkScrollableFrame(
            card, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        self._today_rows.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self._today_rows.grid_columnconfigure(0, weight=1)

    def _populate_today(self, records: list):
        for w in self._today_rows.winfo_children():
            w.destroy()

        present = sum(1 for r in records if r.get("status") == "Present")
        late    = sum(1 for r in records if r.get("status") == "Late")
        absent  = sum(1 for r in records if r.get("status") == "Absent")
        self._s_total.configure(text=str(len(records)))
        self._s_present.configure(text=str(present))
        self._s_late.configure(text=str(late))
        self._s_absent.configure(text=str(absent))

        if not records:
            ctk.CTkLabel(self._today_rows,
                         text="No employees found.",
                         font=ctk.CTkFont("Helvetica", 12),
                         text_color=TEXT_MUTED
                         ).grid(row=0, column=0, pady=40)
            return

        col_weights = [2, 20, 10, 12, 12, 8, 10, 12]
        for i, rec in enumerate(records):
            bg  = BG_ODD if i % 2 == 0 else BG_EVEN
            row = ctk.CTkFrame(self._today_rows, fg_color=bg,
                               corner_radius=8, height=48)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew")
            row.grid_propagate(False)
            for j, w in enumerate(col_weights):
                row.grid_columnconfigure(j, weight=w)

            def lbl(text, col, color=TEXT_LIGHT, bold=False):
                ctk.CTkLabel(row, text=text, anchor="w",
                             font=ctk.CTkFont("Helvetica", 12,
                                              "bold" if bold else "normal"),
                             text_color=color
                             ).grid(row=0, column=col, padx=8, sticky="w")

            name_display = rec["full_name"] or rec["username"]
            status       = rec.get("status", "Absent")
            sc           = STATUS_COLORS.get(status, TEXT_MUTED)
            sb           = STATUS_BG.get(status, BG_INPUT)

            lbl(str(i + 1),                     0, TEXT_MUTED)
            lbl(name_display,                   1, TEXT_LIGHT, bold=True)
            lbl(rec.get("role", "").capitalize(), 2, TEXT_MUTED)
            lbl(rec.get("check_in_time",  "—") or "—", 3, TEXT_MUTED)
            lbl(rec.get("check_out_time", "—") or "—", 4, TEXT_MUTED)
            lbl(rec.get("hours_worked",   "—") or "—", 5, ACCENT_TEAL)

            # Status badge
            badge_f = ctk.CTkFrame(row, fg_color=sb, corner_radius=6, height=28)
            badge_f.grid(row=0, column=6, padx=8, pady=10, sticky="w")
            ctk.CTkLabel(badge_f, text=f"  {status}  ",
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=sc).pack(padx=2)

            # Action buttons
            action_f = ctk.CTkFrame(row, fg_color="transparent")
            action_f.grid(row=0, column=7, padx=4, pady=8)

            ctk.CTkButton(
                action_f, text="✏", width=30, height=28, corner_radius=6,
                fg_color=BG_INPUT, hover_color=ACCENT_BLUE,
                text_color=TEXT_LIGHT, font=ctk.CTkFont("Helvetica", 14),
                command=lambda r=rec: self._open_edit_dialog(r)
            ).grid(row=0, column=0, padx=2)

            if status != "Absent":
                ctk.CTkButton(
                    action_f, text="✗", width=30, height=28, corner_radius=6,
                    fg_color=BG_INPUT, hover_color="#3a1a1a",
                    text_color=ACCENT_RED, font=ctk.CTkFont("Helvetica", 14),
                    command=lambda uid=rec["user_id"], n=name_display:
                        self._confirm_mark_absent(uid, n)
                ).grid(row=0, column=1, padx=2)

    def _confirm_mark_absent(self, user_id, name):
        ok = messagebox.askyesno(
            "Mark Absent",
            f"Mark  {name}  as Absent for today?\n\n"
            "This will clear their check-in/out times."
        )
        if ok and self.controller:
            self.controller.on_mark_absent_today(user_id)

    # ─────────────────────── MONTHLY TAB ──────────────────────────────

    def _build_monthly_tab(self, parent):
        cols = [
            ("#", 2), ("Employee", 20), ("Role", 10),
            ("Present", 8), ("Late", 8), ("Absent", 8),
            ("Total Hours", 12),
        ]
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=1, border_color=BORDER_CLR)
        card.grid(row=1, column=0, padx=16, pady=(12, 16), sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(card, fg_color=BG_HEADER, corner_radius=8)
        hdr.grid(row=0, column=0, padx=10, pady=(10, 4), sticky="ew")
        for i, (lbl, w) in enumerate(cols):
            hdr.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hdr, text=lbl, anchor="w",
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=TEXT_HEAD
                         ).grid(row=0, column=i, padx=8, pady=8, sticky="w")

        self._monthly_rows = ctk.CTkScrollableFrame(
            card, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        self._monthly_rows.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self._monthly_rows.grid_columnconfigure(0, weight=1)

    def _populate_monthly(self, records: list):
        for w in self._monthly_rows.winfo_children():
            w.destroy()
        if not records:
            ctk.CTkLabel(self._monthly_rows,
                         text="No attendance data for this period.",
                         font=ctk.CTkFont("Helvetica", 12),
                         text_color=TEXT_MUTED
                         ).grid(row=0, column=0, pady=40)
            return

        col_weights = [2, 20, 10, 8, 8, 8, 12]
        for i, rec in enumerate(records):
            bg  = BG_ODD if i % 2 == 0 else BG_EVEN
            row = ctk.CTkFrame(self._monthly_rows, fg_color=bg,
                               corner_radius=8, height=44)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew")
            row.grid_propagate(False)
            for j, w in enumerate(col_weights):
                row.grid_columnconfigure(j, weight=w)

            def lbl(text, col, color=TEXT_LIGHT, bold=False):
                ctk.CTkLabel(row, text=text, anchor="w",
                             font=ctk.CTkFont("Helvetica", 12,
                                              "bold" if bold else "normal"),
                             text_color=color
                             ).grid(row=0, column=col, padx=8, sticky="w")

            name = rec["full_name"] or rec["username"]
            lbl(str(i + 1),                          0, TEXT_MUTED)
            lbl(name,                                1, TEXT_LIGHT, bold=True)
            lbl(rec["role"].capitalize(),            2, TEXT_MUTED)
            lbl(str(rec["present_days"]),            3, ACCENT_TEAL)
            lbl(str(rec["late_days"]),               4, ACCENT_AMBER)
            absent_color = ACCENT_RED if rec["absent_days"] > 0 else TEXT_MUTED
            lbl(str(rec["absent_days"]),             5, absent_color)
            lbl(rec["total_hours"],                  6, ACCENT_BLUE)

    # ─────────────────────── HISTORY TAB ──────────────────────────────

    def _build_history_tab(self, parent):
        # Employee selector bar
        sel = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=12,
                           border_width=1, border_color=BORDER_CLR)
        sel.grid(row=0, column=0, padx=16, pady=(12, 6), sticky="ew")
        sel.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(sel, text="Select Employee:",
                     font=ctk.CTkFont("Helvetica", 13), text_color=TEXT_MUTED
                     ).grid(row=0, column=0, padx=16, pady=12)

        self._hist_emp_menu = ctk.CTkOptionMenu(
            sel, values=["— Select —"],
            width=260, height=36, corner_radius=8,
            fg_color=BG_INPUT, button_color=ACCENT_BLUE,
            button_hover_color="#2563ab", dropdown_fg_color=BG_CARD,
            dropdown_hover_color=ACCENT_BLUE,
            text_color=TEXT_LIGHT, dropdown_text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 13),
            command=self._on_history_emp_select
        )
        self._hist_emp_menu.grid(row=0, column=1, padx=8, pady=12, sticky="w")
        self._hist_user_map: dict[str, int] = {}   # display name → user_id

        cols = [
            ("#", 2), ("Date", 14), ("Check-In", 12),
            ("Check-Out", 12), ("Hours Worked", 12),
            ("Status", 10), ("Notes", 20),
        ]
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=1, border_color=BORDER_CLR)
        card.grid(row=1, column=0, padx=16, pady=(0, 16), sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(card, fg_color=BG_HEADER, corner_radius=8)
        hdr.grid(row=0, column=0, padx=10, pady=(10, 4), sticky="ew")
        for i, (lbl, w) in enumerate(cols):
            hdr.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hdr, text=lbl, anchor="w",
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=TEXT_HEAD
                         ).grid(row=0, column=i, padx=8, pady=8, sticky="w")

        self._history_rows = ctk.CTkScrollableFrame(
            card, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        self._history_rows.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self._history_rows.grid_columnconfigure(0, weight=1)

    def _populate_history(self, records: list):
        for w in self._history_rows.winfo_children():
            w.destroy()
        if not records:
            ctk.CTkLabel(self._history_rows,
                         text="No history records found.",
                         font=ctk.CTkFont("Helvetica", 12),
                         text_color=TEXT_MUTED
                         ).grid(row=0, column=0, pady=40)
            return

        col_weights = [2, 14, 12, 12, 12, 10, 20]
        for i, rec in enumerate(records):
            bg  = BG_ODD if i % 2 == 0 else BG_EVEN
            row = ctk.CTkFrame(self._history_rows, fg_color=bg,
                               corner_radius=8, height=44)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew")
            row.grid_propagate(False)
            for j, w in enumerate(col_weights):
                row.grid_columnconfigure(j, weight=w)

            def lbl(text, col, color=TEXT_LIGHT, bold=False):
                ctk.CTkLabel(row, text=text, anchor="w",
                             font=ctk.CTkFont("Helvetica", 12,
                                              "bold" if bold else "normal"),
                             text_color=color
                             ).grid(row=0, column=col, padx=8, sticky="w")

            status = rec.get("status", "Present")
            sc     = STATUS_COLORS.get(status, TEXT_MUTED)

            # Format date nicely
            d_str = rec.get("date", "")
            try:
                from datetime import datetime as _dt
                d_str = _dt.strptime(d_str, "%Y-%m-%d").strftime("%d/%m/%Y")
            except Exception:
                pass

            lbl(str(i + 1),                               0, TEXT_MUTED)
            lbl(d_str,                                    1, TEXT_LIGHT, bold=True)
            lbl(rec.get("check_in_time",  "—") or "—",   2, TEXT_MUTED)
            lbl(rec.get("check_out_time", "—") or "—",   3, TEXT_MUTED)
            lbl(rec.get("hours_worked",   "—") or "—",   4, ACCENT_TEAL)
            lbl(status,                                   5, sc)
            lbl(rec.get("notes", "") or "",               6, TEXT_MUTED)

    # ─────────────────── EDIT DIALOG (modal-style) ─────────────────────

    def _open_edit_dialog(self, rec: dict):
        """
        Overlay dialog to manually edit a single attendance record.
        Uses a CTkToplevel so it's independent of the main scroll frame.
        """
        dlg = ctk.CTkToplevel(self)
        dlg.title("Edit Attendance Record")
        dlg.geometry("480x420")
        dlg.resizable(False, False)
        dlg.grab_set()   # modal
        dlg.configure(fg_color=BG_DARK)

        name = rec.get("full_name") or rec.get("username", "Unknown")
        ctk.CTkLabel(dlg, text=f"✏  Edit Record — {name}",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color=TEXT_LIGHT
                     ).pack(padx=20, pady=(18, 4), anchor="w")
        ctk.CTkLabel(dlg, text=f"Date: {rec.get('date', '')}",
                     font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED
                     ).pack(padx=20, pady=(0, 12), anchor="w")

        ctk.CTkFrame(dlg, height=1, fg_color=BORDER_CLR).pack(
            fill="x", padx=16, pady=(0, 14))

        def field(parent, label, initial=""):
            ctk.CTkLabel(parent, text=label,
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=TEXT_MUTED, anchor="w"
                         ).pack(padx=20, pady=(0, 2), anchor="w")
            e = ctk.CTkEntry(parent, height=36,
                             fg_color=BG_INPUT, border_color=BORDER_CLR,
                             border_width=1, corner_radius=8,
                             text_color=TEXT_LIGHT,
                             font=ctk.CTkFont("Helvetica", 13))
            e.pack(padx=20, pady=(0, 10), fill="x")
            if initial:
                e.insert(0, initial)
            e.bind("<FocusIn>",  lambda ev: e.configure(border_color=BORDER_FOC))
            e.bind("<FocusOut>", lambda ev: e.configure(border_color=BORDER_CLR))
            return e

        e_in    = field(dlg, "CHECK-IN  (HH:MM:SS)",  rec.get("check_in_time",  ""))
        e_out   = field(dlg, "CHECK-OUT (HH:MM:SS)",  rec.get("check_out_time", ""))

        ctk.CTkLabel(dlg, text="STATUS",
                     font=ctk.CTkFont("Helvetica", 11, "bold"),
                     text_color=TEXT_MUTED, anchor="w"
                     ).pack(padx=20, pady=(0, 2), anchor="w")
        status_menu = ctk.CTkOptionMenu(
            dlg, values=["Present", "Late", "Absent"],
            height=36, corner_radius=8,
            fg_color=BG_INPUT, button_color=ACCENT_BLUE,
            button_hover_color="#2563ab", dropdown_fg_color=BG_CARD,
            dropdown_hover_color=ACCENT_BLUE,
            text_color=TEXT_LIGHT, dropdown_text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 13))
        status_menu.set(rec.get("status", "Present"))
        status_menu.pack(padx=20, pady=(0, 10), fill="x")

        e_notes = field(dlg, "NOTES  (optional)", rec.get("notes", ""))

        msg_lbl = ctk.CTkLabel(dlg, text="",
                               font=ctk.CTkFont("Helvetica", 11),
                               text_color=ACCENT_TEAL)
        msg_lbl.pack(padx=20, pady=(0, 4))

        def _save():
            att_id = rec.get("att_id") or rec.get("id")
            if not att_id:
                msg_lbl.configure(
                    text="✘  No attendance ID — create a record first.",
                    text_color=ACCENT_RED)
                return
            if self.controller:
                self.controller.on_update_attendance(att_id, {
                    "check_in":  e_in.get().strip(),
                    "check_out": e_out.get().strip(),
                    "status":    status_menu.get(),
                    "notes":     e_notes.get().strip(),
                })
            dlg.destroy()

        btns = ctk.CTkFrame(dlg, fg_color="transparent")
        btns.pack(padx=20, pady=(0, 16), fill="x")
        ctk.CTkButton(
            btns, text="Cancel", height=38, corner_radius=10,
            fg_color=BG_INPUT, hover_color=BORDER_CLR, text_color=TEXT_MUTED,
            command=dlg.destroy
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(
            btns, text="✔  Save Changes", height=38, corner_radius=10,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=_save
        ).pack(side="left", expand=True, fill="x")

    # ══════════════════════════ PUBLIC API ════════════════════════════

    def render_today(self, records: list):
        self._populate_today(records)

    def render_monthly(self, records: list):
        self._populate_monthly(records)

    def render_history(self, records: list):
        self._populate_history(records)

    def set_employee_filter(self, users: list):
        """
        Populate the history tab employee dropdown.
        users: list of dicts with keys user_id, full_name, username
        """
        self._hist_user_map = {}
        names = []
        for u in users:
            display = u.get("full_name") or u.get("username", "")
            display = f"{display}  ({u.get('role','')})"
            self._hist_user_map[display] = u["user_id"]
            names.append(display)
        if names:
            self._hist_emp_menu.configure(values=names)
            self._hist_emp_menu.set(names[0])
            self._selected_user_id = list(self._hist_user_map.values())[0]
        else:
            self._hist_emp_menu.configure(values=["— No employees —"])

    # ══════════════════════ INTERNAL CALLBACKS ════════════════════════

    def _on_refresh(self):
        if not self.controller:
            return
        if self._active_tab == "today":
            data = self.controller.get_today_attendance()
            self.render_today(data)
        elif self._active_tab == "monthly":
            months = ["January","February","March","April","May","June",
                      "July","August","September","October","November","December"]
            month_name = self._month_var.get()
            month_num  = months.index(month_name) + 1
            year_num   = int(self._year_var.get())
            data = self.controller.get_monthly_attendance(year_num, month_num)
            self.render_monthly(data)
        elif self._active_tab == "history":
            if self._selected_user_id:
                data = self.controller.get_employee_history(self._selected_user_id)
                self.render_history(data)

    def _on_month_change(self):
        if self._active_tab in ("monthly",):
            self._on_refresh()

    def _on_history_emp_select(self, display_name: str):
        uid = self._hist_user_map.get(display_name)
        if uid:
            self._selected_user_id = uid
            if self.controller:
                data = self.controller.get_employee_history(uid)
                self.render_history(data)