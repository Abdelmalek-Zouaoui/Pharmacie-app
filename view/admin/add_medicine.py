"""
views/admin/add_medicine.py
---------------------------
Medicine Entry Form — Smart Pharmacy Management System.
Split-screen layout: left = input fields, right = image upload preview.
Pure UI layer — no logic, no SQL.
"""

import customtkinter as ctk
from PIL import Image, ImageTk
import os

# ─────────────────────────── Colour Tokens ────────────────────────────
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



class AddMedicineView(ctk.CTkFrame):
    """
    Split-screen medicine entry form.
      Left  : Barcode, Name, Generic Name, Category, Price, Quantity, Expiry Date
      Right : Image upload + preview panel
    """

    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller
        self._preview_image_ref = None   # keep PIL reference alive

        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_form_area()
        self._build_action_bar()

    # ══════════════════════════ HEADER ════════════════════════════════

    def _build_header(self):
        """Page title + breadcrumb."""
        header = ctk.CTkFrame(self, fg_color="transparent", height=72)
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(20, 0))
        header.grid_columnconfigure(1, weight=1)

        # Back button
        ctk.CTkButton(
            header, text="← Back",
            width=90, height=36, corner_radius=8,
            fg_color="transparent", border_width=1, border_color=BORDER_CLR,
            text_color=TEXT_MUTED, hover_color=BG_CARD,
            font=ctk.CTkFont("Helvetica", 12),
            command=self._on_back_click
        ).grid(row=0, column=0, rowspan=2, sticky="w")

        ctk.CTkLabel(header, text="← Back to Medicines",
                     font=ctk.CTkFont("Helvetica", 10),
                     text_color=TEXT_MUTED).grid(row=1, column=0, padx=(0,0), sticky="w")

        self._title_label = ctk.CTkLabel(header, text="Add New Medicine",
                     font=ctk.CTkFont("Helvetica", 22, "bold"),
                     text_color=TEXT_LIGHT)
        self._title_label.grid(row=0, column=1, padx=16, sticky="w")
        ctk.CTkLabel(header, text="Medicines  ›  New Entry",
                     font=ctk.CTkFont("Helvetica", 11),
                     text_color=TEXT_MUTED).grid(row=1, column=1,
                                                  padx=16, sticky="w")

    # ══════════════════════════ FORM AREA ═════════════════════════════

    def _build_form_area(self):
        """Two-column split: fields on left, image upload on right."""
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=28, pady=20)
        body.grid_columnconfigure(0, weight=3)   # left fields (wider)
        body.grid_columnconfigure(1, weight=2)   # right image
        body.grid_rowconfigure(0, weight=1)

        self._build_left_fields(body)
        self._build_right_image(body)

    # ── Left: Input Fields ───────────────────────────────────────────

    def _build_left_fields(self, parent):
        card = ctk.CTkScrollableFrame(
            parent, fg_color=BG_CARD, corner_radius=16,
            border_width=1, border_color=BORDER_CLR,
            scrollbar_button_color=BORDER_CLR
        )
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        card.grid_columnconfigure(0, weight=1)
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card, text="Medicine Details",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color=TEXT_LIGHT).grid(row=0, column=0, columnspan=2,
                                                  padx=20, pady=(18, 4), sticky="w")

        # Divider
        ctk.CTkFrame(card, height=1, fg_color=BORDER_CLR).grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 16))

        # Field definitions: (label, attr_name, placeholder, row, col, colspan, is_combo)
        fields = [
            ("Barcode / CIP",     "entry_barcode",      "Scan or type barcode…",       2, 0, 1, False),
            ("Medicine Name",     "entry_name",         "e.g. Paracetamol 500mg",      2, 1, 1, False),
            ("Generic Name (INN)","entry_generic",      "e.g. Paracétamol",            3, 0, 1, False),
            ("Manufacturer",      "entry_manufacturer", "e.g. SAIDAL, Pfizer…",        3, 1, 1, False),
            ("Category",          "combo_category",     None,                           4, 0, 1, True),
            ("Unit of Measure",   "combo_unit",         None,                           4, 1, 1, True),
            ("Purchase Price (DZD)", "entry_purchase",  "0.00",                        5, 0, 1, False),
            ("Selling Price (DZD)",  "entry_price",     "0.00",                        5, 1, 1, False),
            ("Stock Quantity",    "entry_qty",          "0",                           6, 0, 1, False),
            ("Minimum Stock",     "entry_min_qty",      "Min reorder level",           6, 1, 1, False),
            ("Expiry Date",       "entry_expiry",       "DD/MM/YYYY",                  7, 0, 1, False),
            ("Storage Location",  "entry_location",     "e.g. Shelf B3",               7, 1, 1, False),
            ("Notes / Posology",  "entry_notes",        "Additional notes…",           8, 0, 2, False),
        ]

        combo_options = {
            "combo_category": ["Analgesic", "Antibiotic", "Antidiabetic",
                                "Antihypertensive", "Antifungal", "Vitamin",
                                "Other"],
            "combo_unit":     ["Tablet", "Capsule", "Ampoule", "Syrup (ml)",
                                "Cream (g)", "Drops", "Inhaler"],
        }

        for label_text, attr, placeholder, row, col, colspan, is_combo in fields:
            # Label
            ctk.CTkLabel(card, text=label_text,
                         font=ctk.CTkFont("Helvetica", 11, "bold"),
                         text_color=TEXT_MUTED, anchor="w").grid(
                             row=row * 2 - 2, column=col, columnspan=colspan,
                             padx=(20 if col == 0 else 8, 20 if col + colspan > 1 else 8),
                             pady=(10, 2), sticky="w")

            if is_combo:
                widget = ctk.CTkComboBox(
                    card, values=combo_options[attr],
                    height=42, corner_radius=8,
                    fg_color=BG_INPUT, border_color=BORDER_CLR,
                    button_color=ACCENT_BLUE, button_hover_color="#2563ab",
                    dropdown_fg_color=BG_CARD, dropdown_hover_color=ACCENT_BLUE,
                    text_color=TEXT_LIGHT, dropdown_text_color=TEXT_LIGHT,
                    font=ctk.CTkFont("Helvetica", 12),
                    state="readonly"
                )
            elif attr == "entry_notes":
                widget = ctk.CTkTextbox(
                    card, height=80, corner_radius=8,
                    fg_color=BG_INPUT, border_color=BORDER_CLR,
                    text_color=TEXT_LIGHT,
                    font=ctk.CTkFont("Helvetica", 12)
                )
            else:
                widget = ctk.CTkEntry(
                    card, placeholder_text=placeholder,
                    height=42, corner_radius=8,
                    fg_color=BG_INPUT, border_color=BORDER_CLR,
                    text_color=TEXT_LIGHT, placeholder_text_color=TEXT_MUTED,
                    font=ctk.CTkFont("Helvetica", 12)
                )

            px_left  = 20 if col == 0 else 8
            px_right = 20 if (col + colspan) > 1 else 8
            widget.grid(row=row * 2 - 1, column=col, columnspan=colspan,
                        padx=(px_left, px_right), sticky="ew")
            setattr(self, attr, widget)

        # Requires prescription toggle
        ctk.CTkLabel(card, text="Requires Prescription",
                     font=ctk.CTkFont("Helvetica", 11, "bold"),
                     text_color=TEXT_MUTED, anchor="w").grid(
                         row=16, column=0, padx=20, pady=(10, 2), sticky="w")
        self.switch_prescription = ctk.CTkSwitch(
            card, text="Yes, this is a prescription-only medicine",
            font=ctk.CTkFont("Helvetica", 12),
            text_color=TEXT_LIGHT,
            button_color=ACCENT_TEAL, progress_color=ACCENT_TEAL
        )
        self.switch_prescription.grid(row=17, column=0, columnspan=2,
                                       padx=20, pady=(4, 20), sticky="w")

    # ── Right: Image Upload ──────────────────────────────────────────

    def _build_right_image(self, parent):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
                             border_width=1, border_color=BORDER_CLR)
        card.grid(row=0, column=1, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(card, text="Medicine Image",
                     font=ctk.CTkFont("Helvetica", 15, "bold"),
                     text_color=TEXT_LIGHT).grid(row=0, column=0,
                                                  padx=20, pady=(18, 4), sticky="w")
        ctk.CTkFrame(card, height=1, fg_color=BORDER_CLR).grid(
            row=1, column=0, sticky="ew", padx=20, pady=(0, 16))

        # ── Upload drop zone ──
        drop_zone = ctk.CTkFrame(card, fg_color=BG_UPLOAD,
                                  corner_radius=12, border_width=2,
                                  border_color=ACCENT_BLUE)
        drop_zone.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 12))
        drop_zone.grid_rowconfigure(0, weight=1)
        drop_zone.grid_columnconfigure(0, weight=1)

        # Preview label (shows image or placeholder text)
        self.image_preview = ctk.CTkLabel(
            drop_zone,
            text="📦\n\nDrop image here\nor click to browse\n\n(PNG, JPG — max 2 MB)",
            font=ctk.CTkFont("Helvetica", 12),
            text_color=TEXT_MUTED,
            justify="center"
        )
        self.image_preview.grid(row=0, column=0, sticky="nsew", padx=20, pady=40)

        # Make drop zone clickable
        drop_zone.bind("<Button-1>", lambda e: self._on_upload_click())
        self.image_preview.bind("<Button-1>", lambda e: self._on_upload_click())

        # Hover effect
        drop_zone.bind("<Enter>", lambda e: drop_zone.configure(
            border_color=ACCENT_TEAL))
        drop_zone.bind("<Leave>", lambda e: drop_zone.configure(
            border_color=ACCENT_BLUE))

        # ── Upload button ──
        self.upload_btn = ctk.CTkButton(
            card, text="📂  Browse Image",
            height=42, corner_radius=10,
            fg_color=ACCENT_BLUE, hover_color="#2563ab",
            text_color="white", font=ctk.CTkFont("Helvetica", 13),
            command=self._on_upload_click
        )
        self.upload_btn.grid(row=3, column=0, padx=20, pady=(0, 8), sticky="ew")

        # Remove image button
        self.remove_img_btn = ctk.CTkButton(
            card, text="✕  Remove Image",
            height=36, corner_radius=10,
            fg_color="transparent", border_width=1,
            border_color=ACCENT_RED,
            text_color=ACCENT_RED, hover_color=BG_CARD,
            font=ctk.CTkFont("Helvetica", 12),
            command=self._on_remove_image,
            state="disabled"
        )
        self.remove_img_btn.grid(row=4, column=0, padx=20, pady=(0, 12), sticky="ew")

        # File name display
        self.filename_label = ctk.CTkLabel(
            card, text="No file selected",
            font=ctk.CTkFont("Helvetica", 10),
            text_color=TEXT_MUTED
        )
        self.filename_label.grid(row=5, column=0, pady=(0, 18))

    # ══════════════════════ ACTION BAR ════════════════════════════════

    def _build_action_bar(self):
        """Sticky bottom bar with Save / Clear buttons."""
        bar = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=0,
                            border_width=1, border_color=BORDER_CLR, height=70)
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)

        btn_frame = ctk.CTkFrame(bar, fg_color="transparent")
        btn_frame.grid(row=0, column=0, padx=28, pady=12, sticky="e")

        # Clear / Reset button
        ctk.CTkButton(
            btn_frame, text="↺  Clear Form",
            width=140, height=44, corner_radius=10,
            fg_color="transparent", border_width=1, border_color=BORDER_CLR,
            text_color=TEXT_MUTED, hover_color=BG_DARK,
            font=ctk.CTkFont("Helvetica", 13),
            command=self._on_clear_click
        ).grid(row=0, column=0, padx=(0, 10))

        # Save button
        self.save_btn = ctk.CTkButton(
            btn_frame, text="💾  Save Medicine",
            width=160, height=44, corner_radius=10,
            fg_color=ACCENT_TEAL, hover_color="#27916a",
            text_color="white", font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=self._on_save_click
        )
        self.save_btn.grid(row=0, column=1)

        # Feedback label in bar
        self.bar_feedback = ctk.CTkLabel(
            bar, text="",
            font=ctk.CTkFont("Helvetica", 12), text_color=ACCENT_TEAL
        )
        self.bar_feedback.grid(row=0, column=0, padx=28, sticky="w")

    # ═══════════════════ CALLBACK STUBS ═══════════════════════════════

    def _on_upload_click(self):
        """Delegate image file dialog to controller."""
        if self.controller and hasattr(self.controller, "on_browse_image"):
            self.controller.on_browse_image()

    def _on_remove_image(self):
        """Clear the image preview — reset to placeholder."""
        self.image_preview.configure(
            image=None,
            text="📦\n\nDrop image here\nor click to browse\n\n(PNG, JPG — max 2 MB)"
        )
        self.filename_label.configure(text="No file selected")
        self.remove_img_btn.configure(state="disabled")
        self._preview_image_ref = None
        if self.controller and hasattr(self.controller, "on_remove_image"):
            self.controller.on_remove_image()

    def _on_save_click(self):
        if self.controller and hasattr(self.controller, "on_save_medicine"):
            self.controller.on_save_medicine()

    def _on_clear_click(self):
        if self.controller and hasattr(self.controller, "on_clear_form"):
            self.controller.on_clear_form()
        else:
            self.clear_form()  # fallback: clear locally

    def _on_back_click(self):
        if self.controller and hasattr(self.controller, "navigate"):
            self.controller.navigate("medicines")

    # ═══════════════════ PUBLIC API (for Controller) ══════════════════

    def get_form_data(self) -> dict:
        """
        Return all field values as a dict.
        Controller validates and passes to Model.
        """
        def _get(widget):
            if isinstance(widget, ctk.CTkEntry):
                return widget.get()
            if isinstance(widget, ctk.CTkComboBox):
                return widget.get()
            if isinstance(widget, ctk.CTkTextbox):
                return widget.get("1.0", "end").strip()
            if isinstance(widget, ctk.CTkSwitch):
                return widget.get()
            return ""

        return {
            "barcode":       _get(self.entry_barcode),
            "name":          _get(self.entry_name),
            "generic_name":  _get(self.entry_generic),
            "manufacturer":  _get(self.entry_manufacturer),
            "category":      _get(self.combo_category),
            "unit":          _get(self.combo_unit),
            "purchase_price":_get(self.entry_purchase),
            "selling_price": _get(self.entry_price),
            "quantity":      _get(self.entry_qty),
            "min_quantity":  _get(self.entry_min_qty),
            "expiry_date":   _get(self.entry_expiry),
            "location":      _get(self.entry_location),
            "notes":         _get(self.entry_notes),
            "prescription":  bool(self.switch_prescription.get()),
        }

    def set_image_preview(self, pil_image: Image.Image, filename: str):
        """
        Controller calls this after the user selects a file.
        Displays a thumbnail in the drop zone.
        """
        # Resize while preserving aspect ratio
        pil_image.thumbnail((260, 260))
        ctk_img = ctk.CTkImage(pil_image, size=pil_image.size)
        self._preview_image_ref = ctk_img   # prevent GC
        self.image_preview.configure(image=ctk_img, text="")
        self.filename_label.configure(text=f"📄  {filename}")
        self.remove_img_btn.configure(state="normal")

    def clear_form(self):
        """Reset all fields to empty / default."""
        for attr in ("entry_barcode", "entry_name", "entry_generic",
                     "entry_manufacturer", "entry_purchase", "entry_price",
                     "entry_qty", "entry_min_qty", "entry_expiry",
                     "entry_location"):
            w = getattr(self, attr)
            w.configure(state="normal")   # re-enable in case it was locked
            w.delete(0, "end")

        self.entry_notes.delete("1.0", "end")
        self.combo_category.set(self.combo_category.cget("values")[0])
        self.combo_unit.set(self.combo_unit.cget("values")[0])
        self.switch_prescription.deselect()
        self._on_remove_image()
        self.bar_feedback.configure(text="")

    def show_bar_message(self, text: str, success: bool = True):
        """Show inline feedback in the action bar."""
        color = ACCENT_TEAL if success else ACCENT_RED
        icon  = "✓" if success else "⚠"
        self.bar_feedback.configure(text=f"{icon}  {text}", text_color=color)

    def set_loading(self, loading: bool):
        """Disable save button while saving."""
        state = "disabled" if loading else "normal"
        text  = "Saving…" if loading else "💾  Save Medicine"
        self.save_btn.configure(state=state, text=text)

    def set_edit_mode(self, editing: bool = True):
        """
        Switch the form header and save button between Add and Edit modes.
        Call before populate_form() when opening an existing record.
        """
        if editing:
            self._title_label.configure(text="Edit Medicine")
            self.save_btn.configure(text="💾  Update Medicine")
        else:
            self._title_label.configure(text="Add New Medicine")
            self.save_btn.configure(text="💾  Save Medicine")

    def populate_form(self, data: dict):
        """
        Pre-fill all form fields with values from an existing medicine record.
        Called by the controller when opening the Edit flow.

        Expected keys (all optional with safe fallbacks):
            barcode, name, generic_name, manufacturer, category, unit,
            purchase_price, selling_price, price, quantity, min_quantity,
            expiry_date, location, notes, prescription
        """
        self.clear_form()   # start clean to avoid stale state

        def _set(attr, value):
            widget = getattr(self, attr, None)
            if widget is None or value is None:
                return
            if isinstance(widget, ctk.CTkEntry):
                widget.delete(0, "end")
                widget.insert(0, str(value))
            elif isinstance(widget, ctk.CTkComboBox):
                try:
                    widget.set(str(value))
                except Exception:
                    pass
            elif isinstance(widget, ctk.CTkTextbox):
                widget.delete("1.0", "end")
                widget.insert("1.0", str(value))

        _set("entry_barcode",      data.get("barcode", ""))
        _set("entry_name",         data.get("name", ""))
        _set("entry_generic",      data.get("generic_name", ""))
        _set("entry_manufacturer", data.get("manufacturer", ""))
        _set("combo_category",     data.get("category", ""))
        _set("combo_unit",         data.get("unit", ""))
        _set("entry_purchase",     data.get("purchase_price", ""))
        # selling_price may be stored as 'price' in the DB dict
        _set("entry_price",        data.get("selling_price") or data.get("price", ""))
        _set("entry_qty",          data.get("quantity", ""))
        _set("entry_min_qty",      data.get("min_quantity", ""))
        _set("entry_expiry",       data.get("expiry_date", ""))
        _set("entry_location",     data.get("location", ""))
        _set("entry_notes",        data.get("notes", ""))

        if data.get("prescription"):
            self.switch_prescription.select()
        else:
            self.switch_prescription.deselect()

        # Lock barcode field — cannot change the primary key while editing
        self.entry_barcode.configure(state="disabled")

    def highlight_field_error(self, field_attr: str):
        """Paint a field border red to show validation error."""
        widget = getattr(self, field_attr, None)
        if widget and hasattr(widget, "configure"):
            widget.configure(border_color=ACCENT_RED)

    def reset_field_borders(self):
        """Restore all field borders to default."""
        for attr in ("entry_barcode", "entry_name", "entry_generic",
                     "entry_manufacturer", "entry_purchase", "entry_price",
                     "entry_qty", "entry_min_qty", "entry_expiry",
                     "entry_location", "combo_category", "combo_unit"):
            widget = getattr(self, attr, None)
            if widget and hasattr(widget, "configure"):
                widget.configure(border_color=BORDER_CLR)