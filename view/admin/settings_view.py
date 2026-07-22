"""
view/admin/settings_view.py
---------------------------
Admin Settings Page — Smart Pharmacy Management System.

Sections
--------
1. Backup Status card    — last backup time, total count, folder size
2. Auto-Backup log       — scrollable list of every backup file
3. Manual Backup card    — "Backup Now" + "Choose Location" buttons
4. Danger Zone           — delete all old backups button

Controller callbacks expected
-----------------------------
controller.navigate(key)
controller.on_manual_backup_here()        → backup to default folder now
controller.on_manual_backup_choose()      → open folder dialog, backup there
controller.on_delete_old_backups()        → purge backups > 30 days
controller.get_backup_stats() → dict      → {total_backups, total_size_kb,
                                             last_backup_str, backup_dir_str}
controller.get_backup_list()  → list[dict]
"""

import customtkinter as ctk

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



class SettingsView(ctk.CTkFrame):
    """Admin Settings Page — Backup Management."""

    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller

        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_body()

    # ══════════════════════════ HEADER ════════════════════════════════

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_SIDEBAR, height=64, corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)
        hdr.grid_propagate(False)

        ctk.CTkButton(
            hdr, text="←  Back", width=90, height=36, corner_radius=8,
            fg_color="transparent", hover_color=ACCENT_BLUE,
            text_color=TEXT_MUTED, font=ctk.CTkFont("Helvetica", 13),
            command=lambda: self.controller and self.controller.navigate("dashboard")
        ).grid(row=0, column=0, padx=(16, 0), pady=14)

        title_f = ctk.CTkFrame(hdr, fg_color="transparent")
        title_f.grid(row=0, column=1, padx=20, sticky="w")

        ctk.CTkLabel(title_f, text="⚙️  Settings  —  Backup & Maintenance",
                     font=ctk.CTkFont("Helvetica", 20, "bold"),
                     text_color=TEXT_LIGHT).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(title_f,
                     text="Automatic & manual database backup · Retention policy · Restore",
                     font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED
                     ).grid(row=1, column=0, sticky="w")

    # ══════════════════════════ BODY ══════════════════════════════════

    def _build_body(self):
        scroll = ctk.CTkScrollableFrame(
            self, fg_color=BG_DARK, corner_radius=0,
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        scroll.grid(row=1, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)
        scroll.grid_columnconfigure(1, weight=1)
        self._scroll = scroll

        self._build_appearance_card(scroll)      # row 0 — theme
        self._build_language_card(scroll)        # row 1 — language  ← NEW
        self._build_identity_card(scroll)        # row 2 — pharmacy name
        self._build_status_card(scroll)          # row 3 — backup status
        self._build_manual_backup_card(scroll)   # row 4 — manual backup
        self._build_backup_log(scroll)           # row 5 — history
        self._build_danger_zone(scroll)          # row 6 — purge

    # ── Appearance Card (row 0) ───────────────────────────────────────

    def _build_appearance_card(self, parent):
        """
        Theme / appearance switcher — the very first card in Settings.
        Gives the admin three choices: Dark · Light · System.
        Choice is applied immediately and persisted to the DB.
        """
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=2, border_color=ACCENT_BLUE)
        card.grid(row=0, column=0, columnspan=2,
                  padx=20, pady=(20, 10), sticky="ew")
        card.grid_columnconfigure(0, weight=1)

        # ── Title bar ──────────────────────────────────────────────
        tb = ctk.CTkFrame(card, fg_color="transparent")
        tb.grid(row=0, column=0, padx=20, pady=(16, 0), sticky="ew")
        tb.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(tb, text="🎨  Appearance",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color=ACCENT_BLUE
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(tb,
                     text="Choose between Dark, Light, or follow your system setting. "
                          "The preference is saved and restored on every login.",
                     font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED,
                     wraplength=740, justify="left"
                     ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkFrame(card, height=1, fg_color=BORDER_CLR).grid(
            row=1, column=0, sticky="ew", padx=16, pady=(10, 0))

        # ── Controls row ──────────────────────────────────────────
        ctrl = ctk.CTkFrame(card, fg_color="transparent")
        ctrl.grid(row=2, column=0, padx=20, pady=(14, 0), sticky="ew")
        ctrl.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(ctrl, text="Theme:",
                     font=ctk.CTkFont("Helvetica", 13, "bold"),
                     text_color=TEXT_LIGHT
                     ).grid(row=0, column=0, padx=(0, 16))

        self._theme_seg = ctk.CTkSegmentedButton(
            ctrl,
            values=["🌙  Dark", "☀  Light", "⚙  System"],
            command=self._on_theme_change,
            fg_color=BG_INPUT,
            selected_color=ACCENT_BLUE,
            selected_hover_color="#2563ab",
            unselected_color=BG_INPUT,
            unselected_hover_color=BORDER_CLR,
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            height=38,
            corner_radius=10,
        )
        self._theme_seg.grid(row=0, column=1, sticky="w")
        self._theme_seg.set("🌙  Dark")   # default; overridden by set_theme_value()

        # ── Live preview swatches ──────────────────────────────────
        preview = ctk.CTkFrame(card, fg_color="transparent")
        preview.grid(row=3, column=0, padx=20, pady=(16, 18), sticky="ew")

        swatch_defs = [
            ("🌙", "Dark",   "#242424", "#2d2d2d", "#e2e8f0"),
            ("☀",  "Light",  "#f0f0f0", "#ffffff", "#1a1a1a"),
            ("⚙",  "System", "#888888", "#aaaaaa", "#ffffff"),
        ]
        for col, (icon, label, bg1, bg2, txt) in enumerate(swatch_defs):
            sf = ctk.CTkFrame(preview, fg_color=bg1, corner_radius=10,
                              border_width=1, border_color=BORDER_CLR,
                              width=140, height=72)
            sf.grid(row=0, column=col, padx=(0, 12), sticky="w")
            sf.grid_propagate(False)

            ctk.CTkLabel(sf, text=f"{icon}  {label}",
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=txt, fg_color="transparent"
                         ).place(relx=0.5, rely=0.35, anchor="center")

            inner = ctk.CTkFrame(sf, fg_color=bg2, corner_radius=6,
                                 width=110, height=20)
            inner.place(relx=0.5, rely=0.72, anchor="center")
            inner.grid_propagate(False)

        # ── Feedback label ─────────────────────────────────────────
        self._theme_msg = ctk.CTkLabel(
            card, text="", height=28,
            font=ctk.CTkFont("Helvetica", 11),
            text_color=ACCENT_TEAL, fg_color="transparent")
        self._theme_msg.grid(row=4, column=0, padx=20, pady=(0, 14), sticky="w")

    def _on_theme_change(self, value: str):
        """Map segmented button label → mode string and call controller."""
        mapping = {"🌙  Dark": "dark", "☀  Light": "light", "⚙  System": "system"}
        mode = mapping.get(value, "dark")
        if self.controller and hasattr(self.controller, "set_theme"):
            self.controller.set_theme(mode)
        # Show inline feedback
        labels = {"dark": "🌙 Dark mode applied", "light": "☀ Light mode applied",
                  "system": "⚙ Following system setting"}
        self._theme_msg.configure(text=labels.get(mode, ""), text_color=ACCENT_TEAL)
        self.after(3000, lambda: self._theme_msg.configure(text="")
                   if self._theme_msg.winfo_exists() else None)

    # ── Language Card (row 1) ─────────────────────────────────────────

    def _build_language_card(self, parent):
        """
        Language selector card — lets the admin switch the UI language.
        Choice is saved to the database and restored on every login.
        Currently supports English and Français.
        """
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=2, border_color=ACCENT_TEAL)
        card.grid(row=1, column=0, columnspan=2,
                  padx=20, pady=(0, 10), sticky="ew")
        card.grid_columnconfigure(0, weight=1)

        # ── Title bar ──────────────────────────────────────────────
        tb = ctk.CTkFrame(card, fg_color="transparent")
        tb.grid(row=0, column=0, padx=20, pady=(16, 0), sticky="ew")
        tb.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(tb, text="🌐  Language  /  Langue",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color=ACCENT_TEAL
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(tb,
                     text="Choose the UI display language. "
                          "The choice is saved and restored automatically on next login.",
                     font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED,
                     wraplength=740, justify="left"
                     ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkFrame(card, height=1, fg_color=BORDER_CLR).grid(
            row=1, column=0, sticky="ew", padx=16, pady=(10, 0))

        # ── Selector row ───────────────────────────────────────────
        ctrl = ctk.CTkFrame(card, fg_color="transparent")
        ctrl.grid(row=2, column=0, padx=20, pady=(14, 0), sticky="ew")
        ctrl.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(ctrl, text="Language:",
                     font=ctk.CTkFont("Helvetica", 13, "bold"),
                     text_color=TEXT_LIGHT
                     ).grid(row=0, column=0, padx=(0, 16))

        self._lang_seg = ctk.CTkSegmentedButton(
            ctrl,
            values=["🇬🇧  English", "🇫🇷  Français"],
            command=self._on_lang_change,
            fg_color=BG_INPUT,
            selected_color=ACCENT_TEAL,
            selected_hover_color="#26a066",
            unselected_color=BG_INPUT,
            unselected_hover_color=BORDER_CLR,
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            height=38,
            corner_radius=10,
        )
        self._lang_seg.set("🇬🇧  English")   # overridden by set_language_value()
        self._lang_seg.grid(row=0, column=1, sticky="w")

        # ── Feedback label ─────────────────────────────────────────
        self._lang_msg = ctk.CTkLabel(
            card, text="", height=28,
            font=ctk.CTkFont("Helvetica", 11),
            text_color=ACCENT_TEAL, fg_color="transparent")
        self._lang_msg.grid(row=3, column=0, padx=20, pady=(8, 14), sticky="w")

    def _on_lang_change(self, value: str):
        """Map segmented button label → language code and call controller."""
        mapping = {"🇬🇧  English": "en", "🇫🇷  Français": "fr"}
        code = mapping.get(value, "en")
        if self.controller and hasattr(self.controller, "switch_language"):
            self.controller.switch_language(code)
        # Inline feedback
        labels = {"en": "🇬🇧  English selected", "fr": "🇫🇷  Français sélectionné"}
        self._lang_msg.configure(text=labels.get(code, ""), text_color=ACCENT_TEAL)
        self.after(3000, lambda: self._lang_msg.configure(text="")
                   if self._lang_msg.winfo_exists() else None)

    # ── Pharmacy Identity Card (row 2) ───────────────────────────────

    def _build_identity_card(self, parent):
        """
        Card that lets the admin rename the pharmacy app.
        Fields: App Name · Subtitle · Address · Phone
        """
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=2, border_color=ACCENT_PURPLE)
        card.grid(row=2, column=0, columnspan=2,
                  padx=20, pady=(10, 10), sticky="ew")
        card.grid_columnconfigure(0, weight=1)

        # ── Title bar ──────────────────────────────────────────────
        tb = ctk.CTkFrame(card, fg_color="transparent")
        tb.grid(row=0, column=0, padx=20, pady=(16, 0), sticky="ew")
        tb.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(tb, text="🏥  Pharmacy Identity",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color=ACCENT_PURPLE
                     ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            tb,
            text="Customize the pharmacy name shown in the app title, "
                 "dashboard header, and on every printed receipt.",
            font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED,
            wraplength=740, justify="left"
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkFrame(card, height=1, fg_color=BORDER_CLR).grid(
            row=1, column=0, sticky="ew", padx=16, pady=(10, 0))

        # ── Form fields ────────────────────────────────────────────
        form = ctk.CTkFrame(card, fg_color="transparent")
        form.grid(row=2, column=0, padx=20, pady=(14, 0), sticky="ew")
        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        def _field(label: str, row: int, col: int,
                   ph: str, attr: str, width: int = 1) -> ctk.CTkEntry:
            ctk.CTkLabel(form, text=label,
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=TEXT_MUTED, anchor="w"
                         ).grid(row=row * 2, column=col,
                                columnspan=width, padx=(0, 12),
                                pady=(0, 2), sticky="w")
            e = ctk.CTkEntry(
                form, placeholder_text=ph, height=40,
                fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
                corner_radius=10, text_color=TEXT_LIGHT,
                placeholder_text_color=TEXT_MUTED,
                font=ctk.CTkFont("Helvetica", 13))
            e.grid(row=row * 2 + 1, column=col,
                   columnspan=width, padx=(0, 12 if col == 0 else 0),
                   pady=(0, 12), sticky="ew")
            e.bind("<FocusIn>",  lambda ev, w=e: w.configure(border_color=BORDER_FOC))
            e.bind("<FocusOut>", lambda ev, w=e: w.configure(border_color=BORDER_CLR))
            setattr(self, attr, e)
            return e

        # Row 0: App Name (full width)
        ctk.CTkLabel(form, text="PHARMACY / APP NAME  ★",
                     font=ctk.CTkFont("Helvetica", 11, "bold"),
                     text_color=ACCENT_PURPLE, anchor="w"
                     ).grid(row=0, column=0, columnspan=2,
                            pady=(0, 2), sticky="w")
        self._entry_app_name = ctk.CTkEntry(
            form, placeholder_text="e.g.  PHARMACIE EL SHIFA",
            height=44, fg_color=BG_INPUT,
            border_color=ACCENT_PURPLE, border_width=2,
            corner_radius=10, text_color=TEXT_LIGHT,
            placeholder_text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica", 15, "bold"))
        self._entry_app_name.grid(row=1, column=0, columnspan=2,
                                  pady=(0, 14), sticky="ew")
        self._entry_app_name.bind(
            "<FocusIn>",  lambda e: self._entry_app_name.configure(border_color="#9333ea"))
        self._entry_app_name.bind(
            "<FocusOut>", lambda e: self._entry_app_name.configure(border_color=ACCENT_PURPLE))
        # Live preview: update window title as user types
        self._entry_app_name.bind("<KeyRelease>", self._on_name_keyrelease)

        # Row 1: Subtitle | Phone
        _field("SUBTITLE  (printed on receipt)",  1, 0,
               "e.g.  Pharmacie — Algeria", "_entry_subtitle")
        _field("PHONE  (printed on receipt)",     1, 1,
               "e.g.  023 xx xx xx",        "_entry_phone")

        # Row 2: Address (full width)
        _field("ADDRESS  (printed on receipt)",   2, 0,
               "Street address, City, Wilaya",   "_entry_address", width=2)

        # ── Live preview banner ────────────────────────────────────
        preview_outer = ctk.CTkFrame(card, fg_color=BG_INPUT, corner_radius=10)
        preview_outer.grid(row=3, column=0, padx=20, pady=(0, 14), sticky="ew")
        preview_outer.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(preview_outer,
                     text="RECEIPT PREVIEW",
                     font=ctk.CTkFont("Helvetica", 9, "bold"),
                     text_color=TEXT_MUTED
                     ).grid(row=0, column=0, pady=(10, 2))

        self._preview_name_lbl = ctk.CTkLabel(
            preview_outer, text="ZOUAOUI TECH PHARMA",
            font=ctk.CTkFont("Courier", 13, "bold"),
            text_color=TEXT_LIGHT)
        self._preview_name_lbl.grid(row=1, column=0, pady=2)

        self._preview_sub_lbl = ctk.CTkLabel(
            preview_outer, text="Pharmacie — Algeria",
            font=ctk.CTkFont("Courier", 10),
            text_color=TEXT_MUTED)
        self._preview_sub_lbl.grid(row=2, column=0, pady=(0, 2))

        self._preview_addr_lbl = ctk.CTkLabel(
            preview_outer, text="",
            font=ctk.CTkFont("Courier", 9),
            text_color=TEXT_MUTED)
        self._preview_addr_lbl.grid(row=3, column=0, pady=(0, 2))

        self._preview_phone_lbl = ctk.CTkLabel(
            preview_outer, text="",
            font=ctk.CTkFont("Courier", 9),
            text_color=TEXT_MUTED)
        self._preview_phone_lbl.grid(row=4, column=0, pady=(0, 10))

        # ── Action buttons + feedback ──────────────────────────────
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.grid(row=4, column=0, padx=20, pady=(0, 18), sticky="ew")
        btn_row.grid_columnconfigure(2, weight=1)

        ctk.CTkButton(
            btn_row, text="✔  Save Identity",
            height=44, width=180, corner_radius=12,
            fg_color=ACCENT_PURPLE, hover_color="#6d28d9",
            text_color="white",
            font=ctk.CTkFont("Helvetica", 14, "bold"),
            command=self._on_save_identity
        ).grid(row=0, column=0, padx=(0, 10))

        ctk.CTkButton(
            btn_row, text="↺  Reset",
            height=44, width=100, corner_radius=12,
            fg_color=BG_INPUT, hover_color=BORDER_CLR,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica", 13),
            command=self._on_reset_identity
        ).grid(row=0, column=1)

        self._identity_msg = ctk.CTkLabel(
            btn_row, text="", height=44,
            font=ctk.CTkFont("Helvetica", 12),
            text_color=ACCENT_TEAL, fg_color="transparent",
            corner_radius=8, anchor="w")
        self._identity_msg.grid(row=0, column=2, padx=(16, 0), sticky="ew")

    # ── Identity card internal callbacks ──────────────────────────────

    def _on_name_keyrelease(self, event=None):
        """Update the live receipt preview while the admin types."""
        name  = self._entry_app_name.get().strip() or "PHARMACY NAME"
        sub   = self._entry_subtitle.get().strip()  or "Pharmacie — Algeria"
        addr  = self._entry_address.get().strip()
        phone = self._entry_phone.get().strip()
        self._preview_name_lbl.configure(text=name.upper())
        self._preview_sub_lbl.configure(text=sub)
        self._preview_addr_lbl.configure(text=addr)
        self._preview_phone_lbl.configure(text=phone)

    def _on_save_identity(self):
        if self.controller:
            self.controller.on_save_app_identity({
                "app_name":     self._entry_app_name.get().strip(),
                "app_subtitle": self._entry_subtitle.get().strip(),
                "app_address":  self._entry_address.get().strip(),
                "app_phone":    self._entry_phone.get().strip(),
            })

    def _on_reset_identity(self):
        """Re-load the saved values from the controller."""
        if self.controller and hasattr(self.controller, "get_all_identity_settings"):
            vals = self.controller.get_all_identity_settings()
            self.set_identity_fields(vals)

    # ── Status Card (row 1) ────────────────────────────────────────────

    def _build_status_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=2, border_color=ACCENT_TEAL)
        card.grid(row=3, column=0, columnspan=2,
                  padx=20, pady=(10, 10), sticky="ew")
        card.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(card, text="🛡  Backup Status",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color=ACCENT_TEAL
                     ).grid(row=0, column=0, columnspan=4,
                            padx=20, pady=(16, 4), sticky="w")

        ctk.CTkFrame(card, height=1, fg_color=BORDER_CLR).grid(
            row=1, column=0, columnspan=4, sticky="ew", padx=16, pady=(0, 10))

        # 4 stat tiles
        tiles = [
            ("📦", "Total Backups",   "_stat_count",   ACCENT_BLUE),
            ("🕐", "Last Backup",     "_stat_last",    ACCENT_TEAL),
            ("💾", "Storage Used",    "_stat_size",    ACCENT_AMBER),
            ("📁", "Backup Folder",   "_stat_folder",  TEXT_MUTED),
        ]
        for col, (icon, label, attr, color) in enumerate(tiles):
            tile = ctk.CTkFrame(card, fg_color=BG_INPUT, corner_radius=12)
            tile.grid(row=2, column=col, padx=10, pady=(0, 16), sticky="ew", ipady=8)

            ctk.CTkLabel(tile, text=icon,
                         font=ctk.CTkFont("Helvetica", 22),
                         text_color=color).grid(row=0, column=0, padx=16, pady=(10, 0))

            val_lbl = ctk.CTkLabel(tile, text="—",
                                   font=ctk.CTkFont("Helvetica", 13, "bold"),
                                   text_color=color, wraplength=160, justify="center")
            val_lbl.grid(row=1, column=0, padx=10, pady=2)
            setattr(self, attr, val_lbl)

            ctk.CTkLabel(tile, text=label,
                         font=ctk.CTkFont("Helvetica", 10),
                         text_color=TEXT_MUTED).grid(row=2, column=0,
                                                     padx=10, pady=(0, 10))

    # ── Manual Backup Card ─────────────────────────────────────────

    def _build_manual_backup_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=1, border_color=BORDER_CLR)
        card.grid(row=4, column=0, columnspan=2,
                  padx=20, pady=(0, 10), sticky="ew")
        card.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkLabel(card, text="💾  Manual Backup",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color=TEXT_LIGHT
                     ).grid(row=0, column=0, columnspan=3,
                            padx=20, pady=(16, 4), sticky="w")

        ctk.CTkLabel(
            card,
            text="Trigger an immediate backup at any time. "
                 "Use 'Choose Location' to save to an external drive or USB stick.",
            font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED,
            wraplength=780, justify="left"
        ).grid(row=1, column=0, columnspan=3, padx=20, pady=(0, 10), sticky="w")

        ctk.CTkFrame(card, height=1, fg_color=BORDER_CLR).grid(
            row=2, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 14))

        # Backup-now button
        ctk.CTkButton(
            card,
            text="⚡  Backup Now",
            height=48, corner_radius=12,
            fg_color=ACCENT_TEAL, hover_color="#26a066",
            text_color="white",
            font=ctk.CTkFont("Helvetica", 14, "bold"),
            command=lambda: self.controller and
                            self.controller.on_manual_backup_here()
        ).grid(row=3, column=0, padx=(20, 6), pady=(0, 16), sticky="ew")

        # Choose location button
        ctk.CTkButton(
            card,
            text="📂  Choose Location…",
            height=48, corner_radius=12,
            fg_color=ACCENT_BLUE, hover_color="#2563ab",
            text_color="white",
            font=ctk.CTkFont("Helvetica", 14, "bold"),
            command=lambda: self.controller and
                            self.controller.on_manual_backup_choose()
        ).grid(row=3, column=1, padx=6, pady=(0, 16), sticky="ew")

        # Feedback label
        self._backup_msg = ctk.CTkLabel(
            card, text="", height=36,
            font=ctk.CTkFont("Helvetica", 12),
            text_color=ACCENT_TEAL, fg_color="transparent",
            corner_radius=8, wraplength=500)
        self._backup_msg.grid(row=3, column=2,
                              padx=(6, 20), pady=(0, 16), sticky="ew")

    # ── Backup Log ─────────────────────────────────────────────────

    def _build_backup_log(self, parent):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=1, border_color=BORDER_CLR)
        card.grid(row=5, column=0, columnspan=2,
                  padx=20, pady=(0, 10), sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(2, weight=1)

        # Title row
        tb = ctk.CTkFrame(card, fg_color="transparent")
        tb.grid(row=0, column=0, padx=16, pady=(14, 6), sticky="ew")
        tb.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(tb, text="📋  Backup History",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color=TEXT_LIGHT).grid(row=0, column=0, sticky="w")

        self._log_count_lbl = ctk.CTkLabel(
            tb, text="0 files",
            font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED)
        self._log_count_lbl.grid(row=0, column=1, sticky="e")

        ctk.CTkFrame(card, height=1, fg_color=BORDER_CLR).grid(
            row=1, column=0, sticky="ew", padx=16, pady=(0, 6))

        # Column headers
        hdr = ctk.CTkFrame(card, fg_color=BG_HEADER, corner_radius=8)
        hdr.grid(row=2, column=0, padx=10, pady=(0, 4), sticky="ew")
        for i, (lbl, w) in enumerate([
            ("#", 3), ("Filename", 40), ("Date & Time", 20),
            ("Size", 10), ("Age", 10), ("Status", 12)
        ]):
            hdr.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hdr, text=lbl,
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=TEXT_HEAD, anchor="w"
                         ).grid(row=0, column=i, padx=8, pady=8, sticky="w")

        self._log_rows = ctk.CTkScrollableFrame(
            card, fg_color="transparent", height=220,
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        self._log_rows.grid(row=3, column=0,
                            padx=10, pady=(0, 12), sticky="nsew")
        self._log_rows.grid_columnconfigure(0, weight=1)

    # ── Danger Zone ────────────────────────────────────────────────

    def _build_danger_zone(self, parent):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                            border_width=1, border_color=ACCENT_RED)
        card.grid(row=6, column=0, columnspan=2,
                  padx=20, pady=(0, 24), sticky="ew")
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text="⚠️  Danger Zone",
                     font=ctk.CTkFont("Helvetica", 14, "bold"),
                     text_color=ACCENT_RED
                     ).grid(row=0, column=0, columnspan=2,
                            padx=20, pady=(14, 4), sticky="w")
        ctk.CTkLabel(
            card,
            text="Delete all auto-backups older than 30 days from the backup folder. "
                 "This action cannot be undone.",
            font=ctk.CTkFont("Helvetica", 11), text_color=TEXT_MUTED,
            wraplength=700, justify="left"
        ).grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 12), sticky="w")

        ctk.CTkButton(
            card,
            text="🗑  Delete Old Backups  (>30 days)",
            height=42, corner_radius=10, width=300,
            fg_color=ERROR_BG, hover_color="#5a1a1a",
            border_width=1, border_color=ACCENT_RED,
            text_color=ACCENT_RED,
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=lambda: self.controller and
                            self.controller.on_delete_old_backups()
        ).grid(row=2, column=0, padx=20, pady=(0, 16), sticky="w")

    # ══════════════════════════ PUBLIC API ════════════════════════════

    def refresh(self, stats: dict, backups: list):
        """
        Populate the status tiles and the backup log table.

        Parameters
        ----------
        stats   : dict returned by BackupManager.get_backup_stats()
        backups : list returned by BackupManager.get_backup_list()
        """
        # Status tiles
        self._stat_count.configure(
            text=str(stats.get("total_backups", 0)))
        self._stat_last.configure(
            text=stats.get("last_backup_str", "—"))
        kb = stats.get("total_size_kb", 0)
        self._stat_size.configure(
            text=f"{kb:,.1f} KB" if kb < 1024
            else f"{kb/1024:,.2f} MB")
        folder = stats.get("backup_dir_str", "—")
        # Truncate long paths for display
        if len(folder) > 40:
            folder = "…" + folder[-38:]
        self._stat_folder.configure(text=folder)

        # Log table
        for w in self._log_rows.winfo_children():
            w.destroy()

        self._log_count_lbl.configure(
            text=f"{len(backups)} file{'s' if len(backups) != 1 else ''}")

        if not backups:
            ctk.CTkLabel(
                self._log_rows,
                text="No backup files found in the backup folder.",
                font=ctk.CTkFont("Helvetica", 12), text_color=TEXT_MUTED
            ).grid(row=0, column=0, pady=30)
            return

        for i, b in enumerate(backups):
            bg = BG_ODD if i % 2 == 0 else BG_EVEN
            row = ctk.CTkFrame(self._log_rows, fg_color=bg,
                               corner_radius=8, height=40)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew")
            row.grid_propagate(False)
            for j, w in enumerate([3, 40, 20, 10, 10, 12]):
                row.grid_columnconfigure(j, weight=w)

            def lbl(text, col, color=TEXT_LIGHT, bold=False):
                ctk.CTkLabel(row, text=text, anchor="w",
                             font=ctk.CTkFont("Helvetica", 11,
                                              "bold" if bold else "normal"),
                             text_color=color
                             ).grid(row=0, column=col, padx=8, sticky="w")

            age   = b.get("age_days", 0)
            color = ACCENT_RED if age >= 28 else \
                    ACCENT_AMBER if age >= 14 else ACCENT_TEAL

            lbl(str(i + 1),                                0, TEXT_MUTED)
            lbl(b["filename"],                             1, TEXT_LIGHT, bold=True)
            lbl(b["created_at"].strftime("%d/%m/%Y  %H:%M"), 2, TEXT_MUTED)
            lbl(f"{b['size_kb']:,.1f} KB",                 3, TEXT_MUTED)
            lbl(f"{age}d",                                 4, color)

            # Status badge
            if age >= 28:
                badge_txt, badge_bg = "Expiring soon", "#3a1a1a"
            elif age >= 14:
                badge_txt, badge_bg = "Aging",         "#3a2a00"
            else:
                badge_txt, badge_bg = "✔  Fresh",      "#1a3a2e"

            badge = ctk.CTkFrame(row, fg_color=badge_bg, corner_radius=6, height=26)
            badge.grid(row=0, column=5, padx=8, pady=7, sticky="w")
            ctk.CTkLabel(badge, text=f" {badge_txt} ",
                         font=ctk.CTkFont("Helvetica", 10, "bold"),
                         text_color=color).pack(padx=2)

    def show_backup_message(self, msg: str, success: bool = True):
        """Show feedback on the manual backup card."""
        color  = ACCENT_TEAL if success else ACCENT_RED
        bg     = SUCCESS_BG  if success else ERROR_BG
        icon   = "✔  "       if success else "✘  "
        self._backup_msg.configure(
            text=f"{icon}{msg}", text_color=color, fg_color=bg)
        self.after(6000, lambda: self._backup_msg.configure(
            text="", fg_color="transparent")
            if self._backup_msg.winfo_exists() else None)

    def set_identity_fields(self, vals: dict):
        """
        Populate the Pharmacy Identity form with saved values.
        Called by the controller when the settings page opens.

        vals keys: app_name, app_subtitle, app_address, app_phone
        """
        def _fill(entry: ctk.CTkEntry, value: str):
            entry.delete(0, "end")
            if value:
                entry.insert(0, value)

        _fill(self._entry_app_name,  vals.get("app_name", ""))
        _fill(self._entry_subtitle,  vals.get("app_subtitle", ""))
        _fill(self._entry_address,   vals.get("app_address", ""))
        _fill(self._entry_phone,     vals.get("app_phone", ""))

        # Sync live preview
        self._preview_name_lbl.configure(
            text=vals.get("app_name", "PHARMACY NAME").upper() or "PHARMACY NAME")
        self._preview_sub_lbl.configure(
            text=vals.get("app_subtitle", ""))
        self._preview_addr_lbl.configure(
            text=vals.get("app_address", ""))
        self._preview_phone_lbl.configure(
            text=vals.get("app_phone", ""))

    def show_identity_message(self, msg: str, success: bool = True):
        """Show inline feedback next to the Save Identity button."""
        color = ACCENT_TEAL if success else ACCENT_RED
        bg    = SUCCESS_BG  if success else ERROR_BG
        icon  = "✔  "       if success else "✘  "
        self._identity_msg.configure(
            text=f"{icon}{msg}", text_color=color, fg_color=bg,
            corner_radius=8)
        self.after(5000, lambda: self._identity_msg.configure(
            text="", fg_color="transparent")
            if self._identity_msg.winfo_exists() else None)

    def set_theme_value(self, mode: str):
        """
        Sync the segmented button to the currently saved theme.
        Called by the controller when the Settings page opens.
        mode: 'dark' | 'light' | 'system'
        """
        mapping = {"dark": "🌙  Dark", "light": "☀  Light", "system": "⚙  System"}
        label = mapping.get(mode, "🌙  Dark")
        if hasattr(self, "_theme_seg"):
            self._theme_seg.set(label)

    def set_language_value(self, code: str):
        """
        Sync the language segmented button to the currently saved language.
        Called by the controller when the Settings page opens.
        code: 'en' | 'fr'
        """
        mapping = {"en": "🇬🇧  English", "fr": "🇫🇷  Français"}
        label = mapping.get(code, "🇬🇧  English")
        if hasattr(self, "_lang_seg"):
            self._lang_seg.set(label)