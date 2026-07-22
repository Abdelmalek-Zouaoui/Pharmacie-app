"""
views/admin/dashboard.py
------------------------
Admin Dashboard View — Smart Pharmacy Management System.
Pure UI layer: sidebar navigation + stat cards + activity table + AI insight card.
"""

import customtkinter as ctk
import tkinter as tk
from PIL import Image
from localization import t, LANGUAGES, LANG_CODES
import matplotlib
matplotlib.use("Agg")                          # non-interactive backend — safe inside Tkinter
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import calendar
from datetime import date

# ─────────────────────────── Colour Tokens ────────────────────────────
# Every token is a (light, dark) tuple.
# CTk resolves automatically based on the current appearance mode —
# just pass the variable directly to fg_color / text_color / border_color.
BG_DARK      = ("#F0F2F5", "#242424")   # main window / scrollable frame bg
BG_SIDEBAR   = ("#E2E8F0", "#1a1a2e")   # sidebar panel
BG_CARD      = ("#FFFFFF", "#2d2d2d")   # stat / content cards
BG_TABLE_ROW = ("#F8FAFC", "#333333")   # alternating table row
BG_INPUT     = ("#F1F5F9", "#1e1e2e")   # input fields / inner panels
ACCENT_BLUE  = "#1f538d"                # primary accent (mode-independent)
ACCENT_TEAL  = "#2fa572"                # success / secondary
ACCENT_AMBER = "#f59e0b"                # warning
ACCENT_RED   = "#ef4444"                # danger
TEXT_LIGHT   = ("#1a1a1a", "#e2e8f0")   # primary body text
TEXT_MUTED   = ("#64748b", "#94a3b8")   # secondary / placeholder text
TEXT_HEAD    = ("#1d4ed8", "#7dd3fc")   # column header labels
BORDER_CLR   = ("#D1D5DB", "#374151")   # subtle borders
SUCCESS_BG   = ("#d1fae5", "#1a3a2e")   # success message background
ERROR_BG     = ("#fee2e2", "#3a1a1a")   # error message background

def _chart_palette() -> dict:
    """
    Return matplotlib colour strings that match the current CTk appearance mode.
    Called at chart-build time and on every update_chart() call so the axes
    repaint correctly after a theme switch.
    """
    is_light = ctk.get_appearance_mode().lower() == "light"
    return {
        "bg":    "#FFFFFF" if is_light else "#2d2d2d",   # card background
        "axes":  "#F1F5F9" if is_light else "#1e1e2e",   # plot area
        "line":  "#2fa572",                               # teal — same both modes
        "fill":  "#d1fae5" if is_light else "#1a3a2e",   # fill under line
        "grid":  "#D1D5DB" if is_light else "#374151",   # gridlines
        "text":  "#64748b" if is_light else "#94a3b8",   # axis labels
        "peak":  "#f59e0b",                               # amber peak marker
        "today": "#ef4444",                               # red today line
    }


NAV_ITEMS = [
    ("Dashboard",   "🏠", "dashboard"),
    ("Medicines",   "💊", "medicines"),
    ("Sales",       "🛒", "sales"),
    ("Users",       "👥", "users"),
    ("Suppliers",   "🏭", "suppliers"),
    ("Settings",    "⚙️", "settings"),
]


class DashboardView(ctk.CTkFrame):
    """
    Full-screen admin dashboard with:
      • Collapsible sidebar (nav buttons)
      • Top stat cards
      • Recent-activity scrollable table
      • AI insight card
    """

    def __init__(self, parent, controller=None, lang: str = "en",
                 role: str = "admin", username: str = "Admin"):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller   = controller
        self._active_nav  = "dashboard"
        self._lang        = lang
        self._role        = role          # "admin" | "pharmacist" | "cashier" | "employee"
        self._username    = username

        # Pages the current user may NOT access (non-admins only)
        self._locked_pages = set() if role == "admin" else {
            "dashboard", "medicines", "add_medicine",
            "low_stock", "expiring", "users", "suppliers",
            "attendance", "customers", "reports", "disposal", "settings"
        }

        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)   # main content expands

        self._build_sidebar()
        self._build_main_content()

    # ═══════════════════════ SIDEBAR ══════════════════════════════════

    def _build_sidebar(self):
        """Left navigation sidebar with logo, nav items, language selector, and logout."""
        sidebar = ctk.CTkFrame(self, width=220, fg_color=BG_SIDEBAR, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        # Spacer row sits AFTER all possible nav buttons (max 10 = rows 2-11)
        # then divider(12), theme(13), user(14)
        sidebar.grid_rowconfigure(12, weight=1)

        # ── Logo ──
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent", height=80)
        logo_frame.grid(row=0, column=0, sticky="ew", pady=(20, 10))
        logo_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(logo_frame, text="⚕  PharmaSys",
                     font=ctk.CTkFont("Helvetica", 18, "bold"),
                     text_color=ACCENT_TEAL).grid(row=0, column=0)
        ctk.CTkLabel(logo_frame, text="Algeria  ·  Admin Portal",
                     font=ctk.CTkFont("Helvetica", 10),
                     text_color=TEXT_MUTED).grid(row=1, column=0)

        # ── Divider ──
        ctk.CTkFrame(sidebar, height=1, fg_color=BORDER_CLR).grid(
            row=1, column=0, sticky="ew", padx=16, pady=8)

        # ── Navigation buttons ──
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        nav_defs = [
            ("nav_dashboard",  "🏠", "dashboard"),
            ("nav_medicines",  "💊", "medicines"),
            ("nav_sales",      "🛒", "sales"),
            ("nav_users",      "👥", "users"),
            ("nav_attendance", "🕐", "attendance"),
            ("nav_suppliers",  "🏭", "suppliers"),
            ("nav_customers",  "👤", "customers"),
            ("nav_reports",    "📈", "reports"),
            ("nav_disposal",   "🗑", "disposal"),
            ("nav_settings",   "⚙️", "settings"),
        ]
        visible_row = 2
        for (tk_key, icon, key) in nav_defs:
            # Hide buttons the current role cannot access
            if key in self._locked_pages:
                continue

            is_active = (key == self._active_nav)
            btn = ctk.CTkButton(
                sidebar,
                text=f"  {icon}   {t(tk_key, self._lang)}",
                anchor="w", height=44, corner_radius=10,
                fg_color=ACCENT_BLUE if is_active else "transparent",
                hover_color=ACCENT_BLUE,
                text_color=TEXT_LIGHT,
                font=ctk.CTkFont("Helvetica", 13),
                command=lambda k=key: self._on_nav_click(k)
            )
            btn.grid(row=visible_row, column=0, padx=12, pady=3, sticky="ew")
            self._nav_buttons[key] = btn
            visible_row += 1

        # ── Theme toggle (Dark / Light) ──────────────────────────────
        ctk.CTkFrame(sidebar, height=1, fg_color=BORDER_CLR).grid(
            row=12, column=0, sticky="ew", padx=16, pady=(8, 4))

        theme_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        theme_frame.grid(row=13, column=0, padx=12, pady=(0, 4), sticky="ew")
        theme_frame.grid_columnconfigure(1, weight=1)

        # Moon icon label
        self._theme_icon_lbl = ctk.CTkLabel(
            theme_frame, text="🌙",
            font=ctk.CTkFont("Helvetica", 14),
            text_color=TEXT_MUTED)
        self._theme_icon_lbl.grid(row=0, column=0, padx=(4, 6))

        # Mode label that changes text
        self._theme_mode_lbl = ctk.CTkLabel(
            theme_frame, text="Dark",
            font=ctk.CTkFont("Helvetica", 11),
            text_color=TEXT_MUTED, anchor="w")
        self._theme_mode_lbl.grid(row=0, column=1, sticky="w")

        # The actual toggle switch
        self._theme_switch = ctk.CTkSwitch(
            theme_frame,
            text="",
            width=44, height=22,
            switch_width=44, switch_height=22,
            button_color=ACCENT_BLUE,
            button_hover_color="#2563ab",
            progress_color=ACCENT_BLUE,
            fg_color=BORDER_CLR,
            command=self._on_theme_toggle,
        )
        self._theme_switch.grid(row=0, column=2, padx=(0, 4))

        # Read the current saved mode to set initial switch state
        try:
            saved = self.controller.get_current_theme() if self.controller else "dark"
        except Exception:
            saved = "dark"
        self._apply_theme_switch_state(saved)

        # ── User info + Logout ──
        user_frame = ctk.CTkFrame(sidebar, fg_color=BG_CARD, corner_radius=12)
        user_frame.grid(row=14, column=0, padx=12, pady=(4, 16), sticky="ew")
        user_frame.grid_columnconfigure(0, weight=1)

        # Role badge colours
        role_colors = {
            "admin":      "#7c3aed",
            "pharmacist": ACCENT_BLUE,
            "cashier":    ACCENT_TEAL,
            "employee":   ACCENT_AMBER,
        }
        role_color = role_colors.get(self._role, ACCENT_AMBER)

        ctk.CTkLabel(user_frame,
                     text=f"👤  {self._username}",
                     font=ctk.CTkFont("Helvetica", 12, "bold"),
                     text_color=TEXT_LIGHT
                     ).grid(row=0, column=0, padx=12, pady=(10, 2), sticky="w")

        ctk.CTkLabel(user_frame,
                     text=f"  {self._role.capitalize()}",
                     font=ctk.CTkFont("Helvetica", 10),
                     text_color=role_color
                     ).grid(row=1, column=0, padx=12, pady=(0, 4), sticky="w")

        ctk.CTkButton(
            user_frame, text="🔑  Change Password",
            height=30, corner_radius=8,
            fg_color="transparent", hover_color=BG_INPUT,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica", 11),
            command=lambda: self.controller and self.controller.navigate("change_password")
        ).grid(row=2, column=0, padx=12, pady=(0, 2), sticky="ew")

        ctk.CTkButton(
            user_frame, text=f"🚪  {t('nav_logout', self._lang)}",
            height=36, corner_radius=8,
            fg_color=BG_CARD, hover_color=ACCENT_RED,
            text_color=ACCENT_RED,
            font=ctk.CTkFont("Helvetica", 12),
            command=self._on_logout_click
        ).grid(row=3, column=0, padx=12, pady=(0, 10), sticky="ew")

    def _on_theme_toggle(self):
        """
        Called when the sidebar toggle switch is clicked.

        IMPORTANT: do NOT call _apply_theme_switch_state() here.
        toggle_appearance_mode() → set_theme() → show_dashboard() rebuilds
        the entire sidebar, destroying this widget mid-callback.  Touching
        self._theme_switch after that raises TclError on the dead widget.
        The new dashboard instance sets the switch state correctly from the
        saved DB value inside _build_sidebar().
        """
        if self.controller and hasattr(self.controller, "toggle_appearance_mode"):
            self.controller.toggle_appearance_mode()
        # Do NOT update self._theme_switch here — it no longer exists.

    def _apply_theme_switch_state(self, mode: str):
        """
        Sync icon, label and switch position to the given mode string.
        Guards against TclError when called on a widget that has already
        been destroyed (e.g. during a page rebuild triggered by the toggle).
        """
        is_light = (mode == "light")
        try:
            # CTkSwitch.select() / deselect() execute Tcl commands internally.
            # If the widget's Tcl path is gone, this raises TclError — catch it.
            if is_light:
                self._theme_switch.select()
            else:
                self._theme_switch.deselect()
        except Exception:
            return   # widget is dead — nothing to update, safe to ignore

        # Labels are plain CTkLabel — safe to update if the switch survived
        try:
            self._theme_icon_lbl.configure(text="☀" if is_light else "🌙")
            self._theme_mode_lbl.configure(text="Light" if is_light else "Dark")
        except Exception:
            pass

    def set_theme_switch(self, mode: str):
        """Public method — lets the controller update the switch after a rebuild."""
        if hasattr(self, "_theme_switch"):
            self._apply_theme_switch_state(mode)

    # ═══════════════════════ MAIN CONTENT ═════════════════════════════

    def _build_main_content(self):
        self.main_frame = ctk.CTkScrollableFrame(
            self, fg_color=BG_DARK, corner_radius=0,
            scrollbar_button_color=BORDER_CLR
        )
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(2, weight=1)   # chart row stretches

        self._build_topbar()
        self._build_stat_cards()
        self._build_sales_chart()          # row 2 — monthly chart

        lower = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        lower.grid(row=3, column=0, padx=24, pady=(0, 24), sticky="nsew")
        lower.grid_columnconfigure(0, weight=3)
        lower.grid_columnconfigure(1, weight=1)

        self._build_activity_table(lower)
        self._build_ai_insight(lower)

    def _build_topbar(self):
        bar = ctk.CTkFrame(self.main_frame, fg_color="transparent", height=64)
        bar.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 8))
        bar.grid_columnconfigure(1, weight=1)

        self._title_lbl = ctk.CTkLabel(bar, text=t("dashboard_title", self._lang),
                     font=ctk.CTkFont("Helvetica", 22, "bold"),
                     text_color=TEXT_LIGHT)
        self._title_lbl.grid(row=0, column=0, sticky="w")

        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.grid(row=0, column=2, sticky="e")

        self.date_label = ctk.CTkLabel(
            right, text=t("today", self._lang),
            font=ctk.CTkFont("Helvetica", 12), text_color=TEXT_MUTED
        )
        self.date_label.grid(row=0, column=0, padx=(0, 12))

        self._refresh_btn = ctk.CTkButton(
            right, text=t("btn_refresh", self._lang),
            width=100, height=36, corner_radius=8,
            fg_color=ACCENT_BLUE, text_color="white",
            command=self._on_refresh_click
        )
        self._refresh_btn.grid(row=0, column=1, padx=(0, 8))

        # ── Bell notification button ─────────────────────────────────
        # Outer frame used to overlay the count badge on top of the button
        bell_wrap = ctk.CTkFrame(right, fg_color="transparent", width=46, height=36)
        bell_wrap.grid(row=0, column=2)
        bell_wrap.grid_propagate(False)

        self._bell_btn = ctk.CTkButton(
            bell_wrap, text="🔔", width=42, height=36, corner_radius=8,
            fg_color=BG_CARD, hover_color=ACCENT_BLUE,
            text_color=TEXT_LIGHT, font=ctk.CTkFont("Helvetica", 18),
            command=self._open_notification_popup
        )
        self._bell_btn.place(x=0, y=0)

        # Count badge — always white text on coloured circle, readable both modes
        self._notif_badge = ctk.CTkLabel(
            bell_wrap, text="",
            width=18, height=18,
            corner_radius=9,
            fg_color=ACCENT_RED,
            text_color="white",
            font=ctk.CTkFont("Helvetica", 9, "bold"),
        )
        self._notif_badge.place(x=26, y=-2)
        self._notif_badge.place_forget()

        # Internal storage — filled by update_alerts()
        self._alerts_data: list = []
        self._notif_popup = None           # track open popup

    def _build_stat_cards(self):
        cards_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        cards_frame.grid(row=1, column=0, padx=24, pady=(0, 16), sticky="ew")
        for i in range(4): cards_frame.grid_columnconfigure(i, weight=1)

        # (title_key, subtitle_key, value_attr, icon, color, nav_key)
        card_defs = [
            ("card_total",    "card_total_sub",    "lbl_total",    "💊", ACCENT_BLUE,  None),
            ("card_low",      "card_low_sub",      "lbl_low",      "⚠️",  ACCENT_AMBER, "low_stock"),
            ("card_expiring", "card_expiring_sub", "lbl_expiring", "📅",  ACCENT_RED,   "expiring"),
            ("card_sales",    "card_sales_sub",    "lbl_sales",    "💰",  ACCENT_TEAL,  None),
        ]

        # Store label refs so apply_lang() can update them without rebuilding
        self._card_title_lbls:    list = []
        self._card_subtitle_lbls: list = []
        self._card_title_keys:    list = []
        self._card_subtitle_keys: list = []

        for col, (tk_key, sub_key, attr, icon, color, nav_key) in enumerate(card_defs):
            card = ctk.CTkFrame(cards_frame, fg_color=BG_CARD, corner_radius=16,
                                border_width=1, border_color=color)
            card.grid(row=0, column=col, padx=6, sticky="nsew", ipady=10)

            if nav_key:
                card.configure(cursor="hand2")
                card.bind("<Button-1>", lambda e, k=nav_key: self._on_card_click(k))
                card.bind("<Enter>", lambda e, f=card, c=color: f.configure(border_width=2))
                card.bind("<Leave>", lambda e, f=card:          f.configure(border_width=1))

            badge = ctk.CTkFrame(card, width=44, height=44, fg_color=BG_INPUT, corner_radius=12)
            badge.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="w")
            ctk.CTkLabel(badge, text=icon, font=ctk.CTkFont("Helvetica", 20),
                         text_color=color).place(relx=0.5, rely=0.5, anchor="center")

            value_lbl = ctk.CTkLabel(card, text="0",
                                     font=ctk.CTkFont("Helvetica", 32, "bold"),
                                     text_color=color)
            value_lbl.grid(row=1, column=0, padx=16, sticky="w")
            setattr(self, attr, value_lbl)

            title_lbl = ctk.CTkLabel(card, text=t(tk_key, self._lang),
                                     font=ctk.CTkFont("Helvetica", 13, "bold"),
                                     text_color=TEXT_LIGHT)
            title_lbl.grid(row=2, column=0, padx=16, sticky="w")

            sub_lbl = ctk.CTkLabel(card, text=t(sub_key, self._lang),
                                   font=ctk.CTkFont("Helvetica", 10),
                                   text_color=TEXT_MUTED)
            sub_lbl.grid(row=3, column=0, padx=16, pady=(0, 14), sticky="w")

            if nav_key:
                for child in (value_lbl, title_lbl, sub_lbl, badge):
                    child.configure(cursor="hand2")
                    child.bind("<Button-1>", lambda e, k=nav_key: self._on_card_click(k))

            self._card_title_lbls.append(title_lbl)
            self._card_subtitle_lbls.append(sub_lbl)
            self._card_title_keys.append(tk_key)
            self._card_subtitle_keys.append(sub_key)

    def _build_sales_chart(self):
        """
        Monthly sales / gains line chart embedded in the dashboard.
        Called once during construction; redrawn via update_chart().
        """
        today      = date.today()
        month_name = today.strftime("%B %Y")
        days_in_month = calendar.monthrange(today.year, today.month)[1]

        # ── Card container ──────────────────────────────────────────────
        card = ctk.CTkFrame(
            self.main_frame, fg_color=BG_CARD,
            corner_radius=16, border_width=1, border_color=BORDER_CLR
        )
        card.grid(row=2, column=0, padx=24, pady=(0, 16), sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        # ── Chart title bar ─────────────────────────────────────────────
        title_bar = ctk.CTkFrame(card, fg_color="transparent")
        title_bar.grid(row=0, column=0, padx=16, pady=(14, 0), sticky="ew")
        title_bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            title_bar,
            text=f"📈  Monthly Sales — {month_name}",
            font=ctk.CTkFont("Helvetica", 15, "bold"),
            text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")

        self._chart_subtitle = ctk.CTkLabel(
            title_bar,
            text="Total revenue per day  (DZD)",
            font=ctk.CTkFont("Helvetica", 10),
            text_color=TEXT_MUTED
        )
        self._chart_subtitle.grid(row=0, column=2, sticky="e")

        # ── Matplotlib figure — colours from _chart_palette() ──────────
        pal = _chart_palette()
        C_BG    = pal["bg"]
        C_AXES  = pal["axes"]
        C_LINE  = pal["line"]
        C_FILL  = pal["fill"]
        C_GRID  = pal["grid"]
        C_TEXT  = pal["text"]
        C_PEAK  = pal["peak"]
        C_TODAY = pal["today"]

        self._fig = Figure(figsize=(10, 2.8), dpi=96, facecolor=C_BG)
        self._ax  = self._fig.add_subplot(111)
        self._fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.16)

        # Style the axes
        self._ax.set_facecolor(C_AXES)
        for spine in self._ax.spines.values():
            spine.set_color(C_GRID)

        self._ax.tick_params(colors=C_TEXT, labelsize=8)
        self._ax.xaxis.label.set_color(C_TEXT)
        self._ax.yaxis.label.set_color(C_TEXT)
        self._ax.grid(True, color=C_GRID, linewidth=0.5, linestyle="--", alpha=0.6)
        self._ax.set_axisbelow(True)

        # X axis: days 1 … days_in_month
        self._ax.set_xlim(0.5, days_in_month + 0.5)
        self._ax.set_xticks(range(1, days_in_month + 1))
        self._ax.set_xlabel("Day of month", color=C_TEXT, fontsize=8)
        self._ax.set_ylabel("Revenue (DA)", color=C_TEXT, fontsize=8)

        # Draw an empty placeholder chart (zeros) — filled by update_chart()
        days   = list(range(1, days_in_month + 1))
        values = [0.0] * days_in_month

        self._line, = self._ax.plot(
            days, values,
            color=C_LINE, linewidth=2, marker="o",
            markersize=3, markerfacecolor=C_LINE, markeredgewidth=0,
            zorder=3
        )
        self._fill = self._ax.fill_between(days, values, color=C_FILL, alpha=0.45, zorder=2)

        # Store full palette so update_chart() can repaint on theme change
        self._chart_colors = pal
        self._days_in_month = days_in_month

        # ── Embed in Tkinter ────────────────────────────────────────────
        # Use a plain tk.Frame — NOT ctk.CTkFrame — so matplotlib's canvas
        # is completely isolated from CTk's internal drawing loop.
        # CTkFrame calls winfo_exists() and other Tk methods on its children,
        # and FigureCanvasTkAgg does not support those CTk-specific calls.
        canvas_frame = tk.Frame(card, bg=C_BG)
        canvas_frame.grid(row=1, column=0, padx=12, pady=(6, 12), sticky="nsew")
        canvas_frame.grid_columnconfigure(0, weight=1)
        canvas_frame.grid_rowconfigure(0, weight=1)

        self._canvas = FigureCanvasTkAgg(self._fig, master=canvas_frame)
        self._canvas.draw()
        tk_widget = self._canvas.get_tk_widget()
        tk_widget.grid(row=0, column=0, sticky="nsew")

        # Bind cleanup to the raw Tkinter widget only — never to the
        # FigureCanvasTkAgg object itself which has no Tk widget methods.
        tk_widget.bind("<Destroy>", self._on_chart_destroy, add="+")
        self._chart_tk_widget = tk_widget

    def _on_chart_destroy(self, event=None):
        """
        Release matplotlib figure memory when the chart widget is torn down.
        Guards against being called twice or after the figure is already closed
        (e.g. when main.py's clear_screen() closes the figure first).
        """
        # Only act when the event originates from our own canvas widget
        if event is not None:
            src = getattr(event, "widget", None)
            expected = getattr(self, "_chart_tk_widget", None)
            if src is not None and expected is not None and src is not expected:
                return
        fig = getattr(self, "_fig", None)
        if fig is None:
            return
        try:
            plt.close(fig)
        except Exception:
            pass
        finally:
            self._fig = None   # prevent double-close

    def _open_notification_popup(self):
        """
        Open a compact notification list popup anchored near the bell button.
        If already open, bring it to focus.
        """
        if self._notif_popup and self._notif_popup.winfo_exists():
            self._notif_popup.focus()
            return

        ALERT_ICONS = {
            "expired":      "💀",
            "expiring":     "📅",
            "out_of_stock": "📦",
            "low_stock":    "⚠️",
        }
        ALERT_LABELS = {
            "expired":      "EXPIRED",
            "expiring":     "EXPIRING SOON",
            "out_of_stock": "OUT OF STOCK",
            "low_stock":    "LOW STOCK",
        }

        alerts = self._alerts_data
        total  = len(alerts)
        n_crit = sum(1 for a in alerts if a.get("level") == "critical")
        n_warn = total - n_crit

        popup = ctk.CTkToplevel(self)
        popup.title("Notifications")
        popup.geometry("420x520")
        popup.resizable(False, False)
        popup.configure(fg_color=BG_CARD)
        popup.attributes("-topmost", True)
        self._notif_popup = popup

        # ── Header ────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(popup, fg_color=BG_SIDEBAR, corner_radius=0, height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        hdr.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(hdr, text="🔔  Notifications",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color=TEXT_LIGHT
                     ).pack(side="left", padx=16, pady=12)

        # Summary chips
        chip_f = ctk.CTkFrame(hdr, fg_color="transparent")
        chip_f.pack(side="right", padx=12, pady=10)
        if n_crit:
            chip = ctk.CTkFrame(chip_f,
                                fg_color=("#fde8e8", "#3a1a1a"), corner_radius=8)
            chip.pack(side="left", padx=3)
            ctk.CTkLabel(chip, text=f"  🔴 {n_crit} critical  ",
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color=ACCENT_RED).pack(padx=2, pady=3)
        if n_warn:
            chip = ctk.CTkFrame(chip_f,
                                fg_color=("#fef3c7", "#3a2800"), corner_radius=8)
            chip.pack(side="left", padx=3)
            ctk.CTkLabel(chip, text=f"  🟡 {n_warn} warning  ",
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color=ACCENT_AMBER).pack(padx=2, pady=3)
        if total == 0:
            chip = ctk.CTkFrame(chip_f,
                                fg_color=("#d1fae5", "#1a3a2e"), corner_radius=8)
            chip.pack(side="left", padx=3)
            ctk.CTkLabel(chip, text="  ✅ All clear  ",
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color=ACCENT_TEAL).pack(padx=2, pady=3)

        # ── Divider ────────────────────────────────────────────────────
        ctk.CTkFrame(popup, height=1, fg_color=BORDER_CLR).pack(fill="x")

        # ── Scrollable alert list ──────────────────────────────────────
        scroll = ctk.CTkScrollableFrame(
            popup, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        scroll.pack(fill="both", expand=True, padx=0, pady=0)
        scroll.grid_columnconfigure(0, weight=1)

        if not alerts:
            ctk.CTkLabel(
                scroll,
                text="✅  All medicines are in good standing.\nNo alerts at this time.",
                font=ctk.CTkFont("Helvetica", 12),
                text_color=ACCENT_TEAL, justify="center"
            ).grid(row=0, column=0, pady=60)
        else:
            for i, alert in enumerate(alerts):
                is_crit = alert.get("level") == "critical"
                clr     = ACCENT_RED if is_crit else ACCENT_AMBER

                # Row background — light pastel / dark tint per severity
                if is_crit:
                    row_bg    = ("#fff0f0", "#2a1a1a")
                    stripe_bg = ("#ffe4e4", "#2f1e1e")
                    badge_bg  = ("#fde8e8", "#3a1a1a")
                else:
                    row_bg    = ("#fffbeb", "#2a1f00")
                    stripe_bg = ("#fef3c7", "#2e2200")
                    badge_bg  = ("#fef3c7", "#3a2800")

                bg = row_bg if i % 2 == 0 else stripe_bg

                icon  = ALERT_ICONS.get(alert.get("type", ""),  "⚠️")
                badge = ALERT_LABELS.get(alert.get("type", ""), "ALERT")

                row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=10,
                                   border_width=1, border_color=clr)
                row.grid(row=i, column=0, padx=10, pady=4, sticky="ew")
                row.grid_columnconfigure(1, weight=1)

                # Icon
                ctk.CTkLabel(row, text=icon,
                             font=ctk.CTkFont("Helvetica", 20),
                             text_color=clr
                             ).grid(row=0, column=0, rowspan=2,
                                    padx=(12, 8), pady=10, sticky="w")

                # Medicine name
                ctk.CTkLabel(row, text=alert.get("name", ""),
                             font=ctk.CTkFont("Helvetica", 12, "bold"),
                             text_color=TEXT_LIGHT, anchor="w"
                             ).grid(row=0, column=1, padx=(0, 8),
                                    pady=(8, 1), sticky="ew")

                # Detail line
                ctk.CTkLabel(row, text=alert.get("detail", ""),
                             font=ctk.CTkFont("Helvetica", 10),
                             text_color=TEXT_MUTED, anchor="w"
                             ).grid(row=1, column=1, padx=(0, 8),
                                    pady=(0, 8), sticky="ew")

                # Badge chip — right column
                bf = ctk.CTkFrame(row, fg_color=badge_bg,
                                  corner_radius=6, height=22)
                bf.grid(row=0, column=2, rowspan=2,
                        padx=(0, 10), pady=10, sticky="e")
                ctk.CTkLabel(bf, text=f"  {badge}  ",
                             font=ctk.CTkFont("Helvetica", 8, "bold"),
                             text_color=clr).pack(padx=2, pady=2)

        # ── Footer: Close button ───────────────────────────────────────
        ctk.CTkFrame(popup, height=1, fg_color=BORDER_CLR).pack(fill="x")
        ctk.CTkButton(
            popup, text="✕  Close", height=36, corner_radius=0,
            fg_color=BG_SIDEBAR, hover_color=ACCENT_BLUE,
            text_color=TEXT_MUTED, font=ctk.CTkFont("Helvetica", 12),
            command=popup.destroy
        ).pack(fill="x")

    def _build_activity_table(self, parent):
        container = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16, border_width=1, border_color=BORDER_CLR)
        container.grid(row=0, column=0, padx=(0, 12), sticky="nsew")
        container.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(container, text="🗒  Recent Transactions", font=ctk.CTkFont("Helvetica", 15, "bold"), text_color=TEXT_LIGHT).grid(row=0, column=0, padx=16, pady=(14, 8), sticky="w")

        self.table_frame = ctk.CTkScrollableFrame(container, fg_color="transparent", height=200)
        self.table_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 14))
        self.table_frame.grid_columnconfigure(0, weight=1)

    def _build_ai_insight(self, parent):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16, border_width=2, border_color=ACCENT_TEAL)
        card.grid(row=0, column=1, sticky="nsew")
        
        ctk.CTkLabel(card, text="✨  AI Insights", font=ctk.CTkFont("Helvetica", 13, "bold"), text_color=ACCENT_TEAL).grid(row=0, column=0, padx=14, pady=12, sticky="w")
        
        self.ai_insight_label = ctk.CTkLabel(card, text="💡 AI Suggestion:\n\nWinter is coming. Check Paracetamol stock levels.", 
                                             font=ctk.CTkFont("Helvetica", 12), text_color=TEXT_LIGHT, justify="left", wraplength=180)
        self.ai_insight_label.grid(row=1, column=0, padx=14, pady=12, sticky="nw")

    # ═══════════════════════ CALLBACKS ═══════════════════════════════

    def _on_nav_click(self, key: str):
        self._active_nav = key
        for k, btn in self._nav_buttons.items():
            btn.configure(fg_color=ACCENT_BLUE if k == key else "transparent")
        if self.controller:
            self.controller.navigate(key)

    def _on_card_click(self, key: str):
        if self.controller:
            self.controller.navigate(key)

    def _on_logout_click(self):
        if self.controller: self.controller.navigate("logout")

    def _on_refresh_click(self):
        if self.controller and hasattr(self.controller, "refresh_dashboard_data"):
            self.controller.refresh_dashboard_data()

    # ═══════════════════════ PUBLIC API ═══════════════════════════════

    def update_stat_cards(self, total: str, low: str, expiring: str, sales: str):
        self.lbl_total.configure(text=total)
        self.lbl_low.configure(text=low)
        self.lbl_expiring.configure(text=expiring)
        self.lbl_sales.configure(text=sales)

    def update_alerts(self, alerts: list):
        """
        Store alerts and update the bell badge count.
        The full list is shown only when the user clicks the bell.
        """
        self._alerts_data = alerts
        total  = len(alerts)
        n_crit = sum(1 for a in alerts if a.get("level") == "critical")

        if total == 0:
            # Hide the badge entirely when there is nothing to show
            self._notif_badge.place_forget()
            self._bell_btn.configure(fg_color=BG_CARD)
        else:
            # Show the badge with the count (cap display at 99+)
            display = str(total) if total <= 99 else "99+"
            self._notif_badge.configure(
                text=display,
                fg_color=ACCENT_RED if n_crit else ACCENT_AMBER,
            )
            self._notif_badge.place(x=26, y=-2)
            # Tint the bell button — mode-aware so it looks right in light too
            is_light = ctk.get_appearance_mode().lower() == "light"
            if n_crit:
                tint = ("#fde8e8", "#3a1a1a")   # soft red light / deep red dark
            else:
                tint = ("#fef3c7", "#3a2800")   # soft amber light / deep amber dark
            self._bell_btn.configure(fg_color=tint)

        # If the popup is already open, refresh it immediately
        if self._notif_popup and self._notif_popup.winfo_exists():
            self._notif_popup.destroy()
            self._open_notification_popup()

    def update_chart(self, daily_data: dict):
        """
        Redraw the monthly sales chart with fresh data.
        Refreshes the matplotlib colour palette on every call so the chart
        background updates correctly after a light/dark theme switch.
        """
        # Re-read palette from current appearance mode
        pal = _chart_palette()
        self._chart_colors = pal          # keep stored palette in sync
        clr = pal

        # Repaint figure and axes backgrounds to match the new theme
        self._fig.set_facecolor(clr["bg"])
        self._ax.set_facecolor(clr["axes"])
        for spine in self._ax.spines.values():
            spine.set_color(clr["grid"])
        self._ax.tick_params(colors=clr["text"])
        self._ax.xaxis.label.set_color(clr["text"])
        self._ax.yaxis.label.set_color(clr["text"])
        self._ax.grid(True, color=clr["grid"], linewidth=0.5,
                      linestyle="--", alpha=0.6)

        n         = self._days_in_month
        today_day = date.today().day

        days   = list(range(1, n + 1))
        values = [float(daily_data.get(d, 0.0)) for d in days]

        # ── Rebuild line + fill ─────────────────────────────────────────
        self._line.set_ydata(values)
        self._line.set_color(clr["line"])

        self._fill.remove()
        self._fill = self._ax.fill_between(
            days, values, color=clr["fill"], alpha=0.45, zorder=2
        )

        # Remove previous annotation artists
        for attr in ("_peak_dot", "_today_line", "_peak_ann", "_today_ann"):
            artist = getattr(self, attr, None)
            if artist:
                try:
                    artist.remove()
                except Exception:
                    pass
            setattr(self, attr, None)

        # ── Y-axis auto-scale ───────────────────────────────────────────
        max_val = max(values) if any(v > 0 for v in values) else 1000
        self._ax.set_ylim(0, max_val * 1.25)
        self._ax.yaxis.set_major_formatter(
            mticker.FuncFormatter(lambda x, _: f"{x:,.0f}")
        )

        # ── Peak day marker ─────────────────────────────────────────────
        if max_val > 0:
            peak_day = days[values.index(max(values))]
            peak_val = max(values)
            self._peak_dot, = self._ax.plot(
                peak_day, peak_val,
                "o", color=clr["peak"], markersize=7, zorder=5
            )
            self._peak_ann = self._ax.annotate(
                f"  Peak\n  {peak_val:,.0f} DA",
                xy=(peak_day, peak_val),
                color=clr["peak"], fontsize=7,
                xytext=(6, 4), textcoords="offset points"
            )

        # ── Today vertical line ─────────────────────────────────────────
        if 1 <= today_day <= n:
            self._today_line = self._ax.axvline(
                today_day, color=clr["today"],
                linewidth=1.2, linestyle=":", alpha=0.8, zorder=4
            )
            self._today_ann = self._ax.annotate(
                "Today",
                xy=(today_day, self._ax.get_ylim()[1] * 0.92),
                color=clr["today"], fontsize=7,
                ha="center"
            )

        self._canvas.draw_idle()

    def apply_lang(self, lang: str):
        """
        Update every translatable label on the dashboard without rebuilding.
        Called by the controller after a language switch.
        """
        self._lang = lang
        # Topbar
        self._title_lbl.configure(text=t("dashboard_title", lang))
        self.date_label.configure(text=t("today", lang))
        self._refresh_btn.configure(text=t("btn_refresh", lang))
        # Stat card titles and subtitles
        for lbl, key in zip(self._card_title_lbls, self._card_title_keys):
            lbl.configure(text=t(key, lang))
        for lbl, key in zip(self._card_subtitle_lbls, self._card_subtitle_keys):
            lbl.configure(text=t(key, lang))
        # Nav buttons
        nav_defs = [
            ("nav_dashboard",  "🏠", "dashboard"),
            ("nav_medicines",  "💊", "medicines"),
            ("nav_sales",      "🛒", "sales"),
            ("nav_users",      "👥", "users"),
            ("nav_attendance", "🕐", "attendance"),
            ("nav_suppliers",  "🏭", "suppliers"),
            ("nav_customers",  "👤", "customers"),
            ("nav_reports",    "📈", "reports"),
            ("nav_disposal",   "🗑", "disposal"),
            ("nav_settings",   "⚙️", "settings"),
        ]
        for tk_key, icon, key in nav_defs:
            btn = self._nav_buttons.get(key)
            if btn:
                btn.configure(text=f"  {icon}   {t(tk_key, lang)}")