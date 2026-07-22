"""
views/admin/alert_list_view.py
-------------------------------
Reusable filtered medicine list — used for both:
  • Low Stock alerts   (mode="low_stock")
  • Expiring Soon alerts (mode="expiring")

MVC contract
------------
  Controller instantiates with mode= and calls view.render(medicines_list).
  View calls back: controller.navigate("dashboard")
                   controller.open_edit_medicine(med_data)
"""

import customtkinter as ctk

# ═══════════════════════════ COLOUR PALETTE ══════════════════════════════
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



# ── Mode configuration ────────────────────────────────────────────────────
MODE_CONFIG = {
    "low_stock": {
        "title":    "⚠️  Low Stock Medicines",
        "subtitle": "Items with quantity below the minimum threshold",
        "icon":     "⚠️",
        "color":    ACCENT_AMBER,
        "empty":    "✅  All medicines are well stocked!",
    },
    "expiring": {
        "title":    "📅  Expiring Soon",
        "subtitle": "Medicines expiring within the next 30 days",
        "icon":     "📅",
        "color":    ACCENT_RED,
        "empty":    "✅  No medicines expiring in the next 30 days!",
    },
}

# Column schema — (header, dict_key, min_width, anchor)
COLUMNS = [
    ("Barcode",      "barcode",      110, "w"),
    ("Product Name", "name",         180, "w"),
    ("Generic Name", "generic_name", 140, "w"),
    ("Price (DZD)",  "price",         90, "e"),
    ("Stock",        "quantity",      70, "center"),
    ("Expiry Date",  "expiry_date",  110, "center"),
    ("Action",       None,            80, "center"),
]


class AlertListView(ctk.CTkFrame):
    """Filtered medicine table for a single alert category."""

    def __init__(self, parent, controller=None, mode: str = "low_stock"):
        super().__init__(parent, fg_color=BG_MAIN, corner_radius=0)
        self.controller = controller
        self.mode       = mode
        self._cfg       = MODE_CONFIG.get(mode, MODE_CONFIG["low_stock"])

        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_topbar()
        self._build_column_headers()
        self._build_table()
        self._build_statusbar()

    # ═══════════════════════ BUILDERS ════════════════════════════════════

    def _build_topbar(self):
        cfg   = self._cfg
        color = cfg["color"]

        bar = ctk.CTkFrame(self, fg_color=BG_TOPBAR, corner_radius=0, height=76)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(1, weight=1)

        # Back button
        ctk.CTkButton(
            bar, text="⬅",
            width=40, height=40, corner_radius=20,
            fg_color="transparent", hover_color="#3a3a3a",
            text_color=TEXT_LIGHT, font=ctk.CTkFont("Helvetica", 16),
            command=self._on_back,
        ).grid(row=0, column=0, padx=(16, 8), pady=18)

        # Title block
        title_block = ctk.CTkFrame(bar, fg_color="transparent")
        title_block.grid(row=0, column=1, pady=14, sticky="w")

        ctk.CTkLabel(
            title_block, text=cfg["title"],
            font=ctk.CTkFont("Helvetica", 20, "bold"),
            text_color=color,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_block, text=cfg["subtitle"],
            font=ctk.CTkFont("Helvetica", 10),
            text_color=TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w")

        # Refresh button
        ctk.CTkButton(
            bar, text="⟳  Refresh",
            width=110, height=40, corner_radius=12,
            fg_color=ACCENT_BLUE, hover_color="#2563ab",
            text_color=TEXT_LIGHT, font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=self._on_refresh,
        ).grid(row=0, column=2, padx=(0, 20), pady=18)

    def _build_column_headers(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_HEADER_ROW, corner_radius=0, height=36)
        hdr.grid(row=1, column=0, sticky="ew", padx=16, pady=(10, 0))
        hdr.grid_propagate(False)
        for i, (label, _, min_w, anchor) in enumerate(COLUMNS):
            hdr.grid_columnconfigure(i, minsize=min_w)
        hdr.grid_columnconfigure(1, weight=1)

        for i, (label, _, min_w, anchor) in enumerate(COLUMNS):
            ctk.CTkLabel(
                hdr, text=label,
                font=ctk.CTkFont("Helvetica", 11, "bold"),
                text_color=TEXT_HEADER, anchor=anchor, width=min_w,
            ).grid(row=0, column=i, padx=(10, 4), pady=8, sticky="ew")

    def _build_table(self):
        card = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=12,
                             border_width=1, border_color=BORDER_CLR)
        card.grid(row=2, column=0, sticky="nsew", padx=16, pady=(4, 8))
        card.grid_rowconfigure(0, weight=1)
        card.grid_columnconfigure(0, weight=1)

        self.table_frame = ctk.CTkScrollableFrame(
            card, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE,
        )
        self.table_frame.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        self.table_frame.grid_columnconfigure(0, weight=1)

        self._empty_label = ctk.CTkLabel(
            self.table_frame,
            text=self._cfg["empty"],
            font=ctk.CTkFont("Helvetica", 14),
            text_color=ACCENT_TEAL, justify="center",
        )

    def _build_statusbar(self):
        bar = ctk.CTkFrame(self, fg_color=BG_TOPBAR, corner_radius=0, height=28)
        bar.grid(row=3, column=0, sticky="ew")
        bar.grid_propagate(False)
        self.count_label = ctk.CTkLabel(
            bar, text="",
            font=ctk.CTkFont("Helvetica", 10),
            text_color=TEXT_MUTED, anchor="w",
        )
        self.count_label.grid(row=0, column=0, padx=20, sticky="w")

    # ═══════════════════════ ROW BUILDER ═════════════════════════════════

    def _add_row(self, med: dict, idx: int):
        base_color = BG_ROW_ODD if idx % 2 == 0 else BG_ROW_EVEN
        color      = self._cfg["color"]

        row = ctk.CTkFrame(self.table_frame, fg_color=base_color, corner_radius=8)
        row.grid(row=idx, column=0, sticky="ew", padx=4, pady=2, ipady=2)
        for i, (_, __, min_w, ___) in enumerate(COLUMNS):
            row.grid_columnconfigure(i, minsize=min_w)
        row.grid_columnconfigure(1, weight=1)

        def _enter(e, f=row): f.configure(fg_color=BG_ROW_HOVER)
        def _leave(e, f=row, c=base_color): f.configure(fg_color=c)
        row.bind("<Enter>", _enter)
        row.bind("<Leave>", _leave)

        def _cell(text, col, anchor="w", tc=TEXT_LIGHT, bold=False):
            lbl = ctk.CTkLabel(
                row, text=str(text),
                font=ctk.CTkFont("Helvetica", 12, "bold" if bold else "normal"),
                text_color=tc, anchor=anchor, width=COLUMNS[col][2],
            )
            lbl.grid(row=0, column=col, padx=(10, 4), pady=6, sticky="ew")
            lbl.bind("<Enter>", _enter)
            lbl.bind("<Leave>", _leave)

        _cell(med.get("barcode",      "—"), 0, tc=TEXT_MUTED)
        _cell(med.get("name",         "—"), 1, bold=True)
        _cell(med.get("generic_name", "—"), 2, tc=TEXT_MUTED)
        _cell(f"{med.get('price', 0)} DZD", 3, anchor="e", tc=ACCENT_TEAL)

        # Stock column — always highlight in alert colour
        _cell(str(med.get("quantity", 0)), 4, anchor="center", tc=color, bold=True)

        # Expiry column — highlight in alert colour for expiring mode
        exp_color = color if self.mode == "expiring" else TEXT_LIGHT
        _cell(med.get("expiry_date", "—"), 5, anchor="center", tc=exp_color)

        # Edit button
        edit_btn = ctk.CTkButton(
            row, text="✏  Edit",
            width=70, height=28, corner_radius=8,
            fg_color=ACCENT_BLUE, hover_color="#2563ab",
            text_color=TEXT_LIGHT, font=ctk.CTkFont("Helvetica", 11, "bold"),
            command=lambda m=med: self._on_edit(m),
        )
        edit_btn.grid(row=0, column=6, padx=8, pady=5)
        edit_btn.bind("<Enter>", _enter)
        edit_btn.bind("<Leave>", _leave)

    # ═══════════════════════ CALLBACKS ═══════════════════════════════════

    def _on_back(self):
        if self.controller:
            self.controller.navigate("dashboard")

    def _on_refresh(self):
        if self.controller:
            if self.mode == "low_stock":
                self.controller.show_low_stock()
            else:
                self.controller.show_expiring()

    def _on_edit(self, med_data: dict):
        if self.controller and hasattr(self.controller, "open_edit_medicine"):
            self.controller.open_edit_medicine(med_data)

    # ═══════════════════════ PUBLIC API ══════════════════════════════════

    def render(self, medicines: list):
        """Populate the table. Called by the controller after filtering."""
        for w in self.table_frame.winfo_children():
            w.destroy()

        if not medicines:
            self._empty_label = ctk.CTkLabel(
                self.table_frame, text=self._cfg["empty"],
                font=ctk.CTkFont("Helvetica", 14),
                text_color=ACCENT_TEAL, justify="center",
            )
            self._empty_label.grid(row=0, column=0, pady=60)
            self.count_label.configure(text="No items to show")
            return

        for idx, med in enumerate(medicines):
            self._add_row(med, idx)

        n = len(medicines)
        self.count_label.configure(
            text=f"{n} medicine{'s' if n != 1 else ''}  ·  {self._cfg['icon']} alert active"
        )