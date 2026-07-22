"""
views/admin/sales_view.py
--------------------------
Sales / Point-of-Sale View — Smart Pharmacy Management System (Algeria).
Pure UI layer: barcode scanner input → live cart table → checkout panel.

MVC contract
------------
  Controller sets:  self.controller = <ControllerInstance>
  Controller calls: view.add_cart_row(item_dict)
                    view.remove_cart_row(barcode)
                    view.update_cart_row(barcode, item_dict)
                    view.set_total(amount_str)
                    view.clear_cart()
                    view.show_loading(bool)
                    view.show_feedback(message, success)
  View calls back:  controller.on_add_to_cart(barcode)
                    controller.on_remove_from_cart(barcode)
                    controller.on_qty_change(barcode, new_qty)
                    controller.on_checkout()

item_dict keys: barcode (str), name (str), price (float|str),
                qty (int), subtotal (float|str)
"""

import customtkinter as ctk

# ═══════════════════════════ COLOUR PALETTE ══════════════════════════════
# Every token is a (light, dark) tuple — CTk resolves automatically.

BG_MAIN        = ("#F0F2F5", "#242424")   # outer background
BG_TOPBAR      = ("#E2E8F0", "#1e1e1e")   # top scanner bar
BG_CARD        = ("#FFFFFF", "#2d2d2d")   # card surfaces
BG_ROW_ODD     = ("#F8FAFC", "#2a2a2a")   # odd cart rows
BG_ROW_EVEN    = ("#F1F5F9", "#323232")   # even cart rows
BG_ROW_HOVER   = ("#E2E8F0", "#3a3a3a")   # row hover highlight
BG_HEADER_ROW  = ("#E8EEFA", "#1a1a2e")   # column-header row
BG_INPUT       = ("#F1F5F9", "#1e1e2e")   # entry field backgrounds
BG_CHECKOUT    = ("#F0FDF4", "#1a2e1a")   # checkout panel — green tint
BG_TOTAL_PILL  = ("#F1F5F9", "#1e1e2e")   # total amount pill background

ACCENT_BLUE    = "#1f538d"                # primary (mode-independent)
ACCENT_TEAL    = "#2fa572"                # success / checkout button
ACCENT_AMBER   = "#f59e0b"                # qty badge warning
ACCENT_RED     = "#ef4444"                # remove row button
ACCENT_GREEN   = "#22c55e"                # checkout highlight border

TEXT_LIGHT     = ("#1a1a1a", "#e2e8f0")   # primary text
TEXT_MUTED     = ("#64748b", "#94a3b8")   # secondary / placeholder
TEXT_HEADER    = ("#1d4ed8", "#7dd3fc")   # column header labels
TEXT_TOTAL     = ("#16a34a", "#4ade80")   # total price amount
TEXT_SUCCESS   = ("#15803d", "#86efac")   # feedback success
TEXT_ERROR     = ("#dc2626", "#fca5a5")   # feedback error

BORDER_CLR     = ("#D1D5DB", "#374151")   # default card border
BORDER_FOCUS   = "#1f538d"                # entry focus border
BORDER_SCAN    = "#2fa572"                # barcode entry active border

# ═══════════════════════════ CART COLUMN SCHEMA ═══════════════════════════
# (header_label, dict_key, min_width, anchor)
CART_COLUMNS = [
    ("#",          "row_num",   36,  "center"),
    ("Barcode",    "barcode",  110,  "w"),
    ("Name",       "name",     180,  "w"),
    ("Unit Price", "price",     90,  "e"),
    ("Qty",        "qty",       64,  "center"),
    ("Subtotal",   "subtotal", 100,  "e"),
    ("Remove",     None,        60,  "center"),
]


# ═══════════════════════════ MAIN VIEW CLASS ══════════════════════════════

class SalesView(ctk.CTkFrame):
    """
    Point-of-Sale screen with three vertical sections:
      1. Top    — Barcode scanner entry + Add to Cart button
      2. Middle — Scrollable live cart table (grows to fill space)
      3. Bottom — Order summary panel: item count, total, Checkout button
    """

    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_MAIN, corner_radius=0)
        self.controller = controller

        # Internal cart state — mirrors what the controller pushes
        self._cart_rows: dict[str, ctk.CTkFrame] = {}   # barcode → row frame
        self._row_base_colors: dict[str, str] = {}       # barcode → base bg
        self._row_count = 0                               # running index for stripe

        # Fill the parent
        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)   # cart table expands
        self.grid_columnconfigure(0, weight=1)

        self._setup_scanner_bar()
        self._setup_cart_section()
        self._setup_checkout_panel()

        # Auto-focus the barcode entry as soon as the page is rendered.
        # Guard with winfo_exists() — if the page is navigated away from
        # within 100 ms the widget will be gone and focus() would TclError.
        self.after(100, self._safe_focus_entry)

    # ═══════════════════════ SECTION 1 — SCANNER BAR ═════════════════════

    def _setup_scanner_bar(self):
        """
        Top strip: back button, page title, barcode entry, action buttons.
        Sits at row=0 (fixed height=80).

        Everything is in a single grid row inside `bar`.
        col 0 — Back button
        col 1 — Page title block
        col 2 — Barcode entry  (weight=1, stretches)
        col 3 — Add to Cart button
        col 4 — Clear button
        col 5 — Feedback label
        """
        bar = ctk.CTkFrame(self, fg_color=BG_TOPBAR, corner_radius=0, height=80)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(2, weight=1)

        # ── col 0: Back button ───────────────────────────────────────────
        ctk.CTkButton(
            bar,
            text="⬅",
            width=40, height=40,
            corner_radius=20,
            fg_color="transparent",
            hover_color="#3a3a3a",
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 16),
            command=self._on_back_click,
        ).grid(row=0, column=0, padx=(16, 8))

        # ── col 1: Page title ────────────────────────────────────────────
        title_block = ctk.CTkFrame(bar, fg_color="transparent")
        title_block.grid(row=0, column=1, padx=(0, 16), sticky="w")

        ctk.CTkLabel(
            title_block,
            text="🛒  New Sale",
            font=ctk.CTkFont("Helvetica", 18, "bold"),
            text_color=TEXT_LIGHT,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_block,
            text="Scan or type a barcode to add items",
            font=ctk.CTkFont("Helvetica", 10),
            text_color=TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w")

        # ── col 2: Barcode entry (flat, no sub-frame) ────────────────────
        self.barcode_entry = ctk.CTkEntry(
            bar,
            placeholder_text="📷  Scan barcode or type manually…",
            height=42,
            corner_radius=12,
            fg_color=BG_INPUT,
            border_color=BORDER_CLR,
            text_color=TEXT_LIGHT,
            placeholder_text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica", 13),
        )
        self.barcode_entry.grid(row=0, column=2, padx=16, sticky="ew")

        self.barcode_entry.bind("<FocusIn>",
            lambda e: self.barcode_entry.configure(border_color=BORDER_SCAN))
        self.barcode_entry.bind("<FocusOut>",
            lambda e: self.barcode_entry.configure(border_color=BORDER_CLR))
        self.barcode_entry.bind("<Return>", lambda e: self._on_add_click())

        # ── col 3: Add to Cart ───────────────────────────────────────────
        self.add_btn = ctk.CTkButton(
            bar,
            text="＋  Add",
            width=110, height=42,
            corner_radius=12,
            fg_color=ACCENT_BLUE,
            hover_color="#2563ab",
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=self._on_add_click,
        )
        self.add_btn.grid(row=0, column=3, padx=(0, 8))

        # ── col 4: Clear cart ────────────────────────────────────────────
        self.clear_btn = ctk.CTkButton(
            bar,
            text="🗑  Clear",
            width=90, height=42,
            corner_radius=12,
            fg_color=BG_CARD,
            hover_color=ACCENT_RED,
            border_width=1,
            border_color=ACCENT_RED,
            text_color=ACCENT_RED,
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            command=self._on_clear_cart_click,
        )
        self.clear_btn.grid(row=0, column=4, padx=(0, 12))

        # ── col 5: Inline feedback label ─────────────────────────────────
        self.feedback_label = ctk.CTkLabel(
            bar,
            text="",
            font=ctk.CTkFont("Helvetica", 11),
            text_color=TEXT_SUCCESS,
            anchor="w",
        )
        self.feedback_label.grid(row=0, column=5, padx=(0, 16), sticky="w")

    # ═══════════════════════ SECTION 2 — CART TABLE ═══════════════════════

    def _setup_cart_section(self):
        """
        Middle section: fixed column-header row + scrollable cart body.
        row=1 has weight=1 so this fills all available vertical space.
        """
        # ── Cart wrapper (with outer padding) ────────────────────────────
        cart_wrapper = ctk.CTkFrame(self, fg_color="transparent")
        cart_wrapper.grid(row=1, column=0, sticky="nsew", padx=16, pady=(10, 4))
        cart_wrapper.grid_rowconfigure(1, weight=1)
        cart_wrapper.grid_columnconfigure(0, weight=1)

        # ── Column headers (fixed, non-scrolling) ────────────────────────
        header_bg = ctk.CTkFrame(
            cart_wrapper,
            fg_color=BG_HEADER_ROW,
            corner_radius=0,
            height=36,
        )
        header_bg.grid(row=0, column=0, sticky="ew")
        header_bg.grid_propagate(False)
        for col_idx, (label, _, min_w, anchor) in enumerate(CART_COLUMNS):
            header_bg.grid_columnconfigure(col_idx, minsize=min_w)
        header_bg.grid_columnconfigure(2, weight=1)   # Name column stretches

        for col_idx, (label, _, min_w, anchor) in enumerate(CART_COLUMNS):
            ctk.CTkLabel(
                header_bg,
                text=label,
                font=ctk.CTkFont("Helvetica", 11, "bold"),
                text_color=TEXT_HEADER,
                anchor=anchor,
                width=min_w,
            ).grid(row=0, column=col_idx, padx=(8, 4), pady=7, sticky="ew")

        # ── Scrollable cart body ──────────────────────────────────────────
        self.cart_card = ctk.CTkFrame(
            cart_wrapper,
            fg_color=BG_CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_CLR,
        )
        self.cart_card.grid(row=1, column=0, sticky="nsew")
        self.cart_card.grid_rowconfigure(0, weight=1)
        self.cart_card.grid_columnconfigure(0, weight=1)

        self.cart_frame = ctk.CTkScrollableFrame(
            self.cart_card,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE,
        )
        self.cart_frame.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        # Single column — row_frames fill full width. Column layout is INSIDE row_frame.
        self.cart_frame.grid_columnconfigure(0, weight=1)

        # Empty-state label — shown when no items in cart
        self._empty_label = ctk.CTkLabel(
            self.cart_frame,
            text="🛒  Your cart is empty.\nScan a barcode above to add medicines.",
            font=ctk.CTkFont("Helvetica", 13),
            text_color=TEXT_MUTED,
            justify="center",
        )
        self._empty_label.grid(row=0, column=0, columnspan=1, pady=50)

    # ═══════════════════════ SECTION 3 — CHECKOUT PANEL ══════════════════

    def _setup_checkout_panel(self):
        """
        Bottom panel: item count summary, total pill, Checkout button.
        Fixed height — always visible regardless of cart scroll position.
        """
        panel = ctk.CTkFrame(
            self,
            fg_color=BG_CHECKOUT,
            corner_radius=12,
            border_width=1,
            border_color=ACCENT_GREEN,
            height=88,
        )
        panel.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 12))
        panel.grid_propagate(False)
        panel.grid_columnconfigure(1, weight=1)

        # ── Left: item count badge ────────────────────────────────────────
        count_block = ctk.CTkFrame(panel, fg_color="transparent")
        count_block.grid(row=0, column=0, padx=(20, 0), pady=16, sticky="w")

        ctk.CTkLabel(
            count_block,
            text="ITEMS IN CART",
            font=ctk.CTkFont("Helvetica", 9, "bold"),
            text_color=TEXT_MUTED,
        ).grid(row=0, column=0, sticky="w")

        self.item_count_label = ctk.CTkLabel(
            count_block,
            text="0",
            font=ctk.CTkFont("Helvetica", 26, "bold"),
            text_color=TEXT_LIGHT,
        )
        self.item_count_label.grid(row=1, column=0, sticky="w")

        # ── Centre: total price pill ──────────────────────────────────────
        total_pill = ctk.CTkFrame(
            panel,
            fg_color=BG_TOTAL_PILL,
            corner_radius=12,
            border_width=1,
            border_color=ACCENT_GREEN,
        )
        total_pill.grid(row=0, column=1, padx=24, pady=16, sticky="ns")
        total_pill.grid_columnconfigure(0, weight=1)
        total_pill.grid_rowconfigure(0, weight=1)
        total_pill.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            total_pill,
            text="TOTAL",
            font=ctk.CTkFont("Helvetica", 9, "bold"),
            text_color=TEXT_MUTED,
        ).grid(row=0, column=0, padx=24, pady=(10, 0))

        self.total_label = ctk.CTkLabel(
            total_pill,
            text="0.00  DZD",
            font=ctk.CTkFont("Helvetica", 28, "bold"),
            text_color=TEXT_TOTAL,
        )
        self.total_label.grid(row=1, column=0, padx=28, pady=(0, 10))

        # ── Right: Checkout button ────────────────────────────────────────
        checkout_block = ctk.CTkFrame(panel, fg_color="transparent")
        checkout_block.grid(row=0, column=2, padx=(0, 20), pady=16, sticky="e")

        # Progress bar — shown during checkout processing
        self.checkout_progress = ctk.CTkProgressBar(
            checkout_block,
            orientation="horizontal",
            mode="indeterminate",
            fg_color=BG_CARD,
            progress_color=ACCENT_TEAL,
            height=4,
            corner_radius=2,
            width=180,
        )
        # Not gridded until show_loading(True)

        self.checkout_btn = ctk.CTkButton(
            checkout_block,
            text="🖨  Checkout & Print",
            width=190, height=52,
            corner_radius=12,
            fg_color=ACCENT_TEAL,
            hover_color="#27916a",
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 14, "bold"),
            command=self._on_checkout_click,
        )
        self.checkout_btn.grid(row=1, column=0)

    # ═══════════════════════ ROW BUILDER ═════════════════════════════════

    def _add_row(self, item: dict) -> ctk.CTkFrame:
        """
        Build and grid one cart row. Returns the row frame.
        Uses `self._row_count` for alternating stripe colour.

        item keys: barcode, name, price, qty, subtotal
        """
        # Hide empty-state label once we have data
        self._empty_label.grid_remove()

        row_idx   = self._row_count
        base_color = BG_ROW_ODD if row_idx % 2 == 0 else BG_ROW_EVEN
        barcode   = str(item.get("barcode", ""))

        row_frame = ctk.CTkFrame(
            self.cart_frame,
            fg_color=base_color,
            corner_radius=8,
        )
        row_frame.grid(row=row_idx, column=0, sticky="ew", padx=4, pady=2, ipady=2)
        for col_idx, (_, __, min_w, ___) in enumerate(CART_COLUMNS):
            row_frame.grid_columnconfigure(col_idx, minsize=min_w)
        row_frame.grid_columnconfigure(2, weight=1)

        # ── Hover bindings ────────────────────────────────────────────────
        def _on_enter(e, f=row_frame):
            f.configure(fg_color=BG_ROW_HOVER)

        def _on_leave(e, f=row_frame, c=base_color):
            f.configure(fg_color=c)

        row_frame.bind("<Enter>", _on_enter)
        row_frame.bind("<Leave>", _on_leave)

        # ── Cell helper ───────────────────────────────────────────────────
        def _cell(text, col, anchor="w", color=TEXT_LIGHT, bold=False):
            lbl = ctk.CTkLabel(
                row_frame,
                text=str(text),
                font=ctk.CTkFont("Helvetica", 12, "bold" if bold else "normal"),
                text_color=color,
                anchor=anchor,
                width=CART_COLUMNS[col][2],
            )
            lbl.grid(row=0, column=col, padx=(8, 4), pady=7, sticky="ew")
            lbl.bind("<Enter>", _on_enter)
            lbl.bind("<Leave>", _on_leave)
            return lbl

        # col 0 — Row number
        _cell(f"{row_idx + 1}", 0, anchor="center", color=TEXT_MUTED)

        # col 1 — Barcode (monospace-style)
        _cell(barcode, 1, color=TEXT_MUTED)

        # col 2 — Product name (bold)
        _cell(item.get("name", "—"), 2, bold=True)

        # col 3 — Unit price (right-aligned, teal)
        _cell(f"{item.get('price', '0')} DZD", 3,
              anchor="e", color=ACCENT_TEAL)

        # col 4 — Quantity with inline spinbox (−  n  +)
        self._add_qty_spinbox(row_frame, item, col=4,
                               hover_enter=_on_enter, hover_leave=_on_leave)

        # col 5 — Subtotal (bold, bright)
        subtotal_lbl = ctk.CTkLabel(
            row_frame,
            text=f"{item.get('subtotal', '0')} DZD",
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            text_color=TEXT_LIGHT,
            anchor="e",
            width=CART_COLUMNS[5][2],
        )
        subtotal_lbl.grid(row=0, column=5, padx=(8, 4), pady=7, sticky="ew")
        subtotal_lbl.bind("<Enter>", _on_enter)
        subtotal_lbl.bind("<Leave>", _on_leave)

        # col 6 — Remove button
        self._add_remove_button(row_frame, barcode, col=6,
                                 hover_enter=_on_enter, hover_leave=_on_leave)

        # Store row references for later updates / removal
        self._cart_rows[barcode] = row_frame
        self._row_base_colors[barcode] = base_color
        self._row_count += 1

        return row_frame

    def _add_qty_spinbox(self, parent: ctk.CTkFrame, item: dict,
                          col: int, hover_enter, hover_leave):
        """Compact −  [qty]  + inline spinbox for quantity adjustment."""
        barcode = str(item.get("barcode", ""))
        qty     = int(item.get("qty", 1))

        spin_frame = ctk.CTkFrame(parent, fg_color="transparent")
        spin_frame.grid(row=0, column=col, padx=4, pady=6)
        spin_frame.bind("<Enter>", hover_enter)
        spin_frame.bind("<Leave>", hover_leave)

        # Decrement button
        dec_btn = ctk.CTkButton(
            spin_frame,
            text="−",
            width=26, height=26,
            corner_radius=6,
            fg_color=BG_CARD,
            hover_color=ACCENT_AMBER,
            border_width=1,
            border_color=BORDER_CLR,
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=lambda b=barcode: self._on_qty_decrement(b),
        )
        dec_btn.grid(row=0, column=0)
        dec_btn.bind("<Enter>", hover_enter)
        dec_btn.bind("<Leave>", hover_leave)

        # Quantity display label
        qty_lbl = ctk.CTkLabel(
            spin_frame,
            text=str(qty),
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            text_color=ACCENT_AMBER if qty <= 1 else TEXT_LIGHT,
            width=28,
            anchor="center",
        )
        qty_lbl.grid(row=0, column=1, padx=3)
        qty_lbl.bind("<Enter>", hover_enter)
        qty_lbl.bind("<Leave>", hover_leave)

        # Increment button
        inc_btn = ctk.CTkButton(
            spin_frame,
            text="＋",
            width=26, height=26,
            corner_radius=6,
            fg_color=BG_CARD,
            hover_color=ACCENT_TEAL,
            border_width=1,
            border_color=BORDER_CLR,
            text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica", 12, "bold"),
            command=lambda b=barcode: self._on_qty_increment(b),
        )
        inc_btn.grid(row=0, column=2)
        inc_btn.bind("<Enter>", hover_enter)
        inc_btn.bind("<Leave>", hover_leave)

    def _add_remove_button(self, parent: ctk.CTkFrame, barcode: str,
                            col: int, hover_enter, hover_leave):
        """Red ✕ button to remove the entire line from the cart."""
        rm_btn = ctk.CTkButton(
            parent,
            text="✕",
            width=34, height=30,
            corner_radius=8,
            fg_color=BG_CARD,
            hover_color=ACCENT_RED,
            border_width=1,
            border_color=ACCENT_RED,
            text_color=ACCENT_RED,
            font=ctk.CTkFont("Helvetica", 13, "bold"),
            command=lambda b=barcode: self._on_remove_click(b),
        )
        rm_btn.grid(row=0, column=col, padx=8, pady=6)
        rm_btn.bind("<Enter>", hover_enter)
        rm_btn.bind("<Leave>", hover_leave)

    # ═══════════════════════ CALLBACK STUBS ══════════════════════════════

    def _on_back_click(self):
        """Navigate back to the Dashboard via the controller."""
        if self.controller and hasattr(self.controller, "navigate"):
            self.controller.navigate("dashboard")

    def _on_add_click(self):
        """Read barcode entry, relay to controller, then instantly re-ready for next scan."""
        try:
            barcode = self.barcode_entry.get().strip()
        except Exception:
            return
        if not barcode:
            self._safe_focus_entry()
            return

        # Clear immediately so the field looks ready for the next scan
        try:
            self.barcode_entry.delete(0, "end")
        except Exception:
            pass

        if self.controller and hasattr(self.controller, "on_add_to_cart"):
            self.controller.on_add_to_cart(barcode)

        # Re-focus after the controller has finished updating the UI
        self.after(50, self._safe_focus_entry)

    def _on_remove_click(self, barcode: str):
        if self.controller and hasattr(self.controller, "on_remove_from_cart"):
            self.controller.on_remove_from_cart(barcode)

    def _on_qty_increment(self, barcode: str):
        if self.controller and hasattr(self.controller, "on_qty_change"):
            self.controller.on_qty_change(barcode, delta=+1)

    def _on_qty_decrement(self, barcode: str):
        if self.controller and hasattr(self.controller, "on_qty_change"):
            self.controller.on_qty_change(barcode, delta=-1)

    def _on_checkout_click(self):
        if self.controller and hasattr(self.controller, "on_checkout"):
            self.controller.on_checkout()

    def _on_clear_cart_click(self):
        if self.controller and hasattr(self.controller, "on_clear_cart"):
            self.controller.on_clear_cart()
        else:
            self.clear_cart()   # fallback: clear locally

    # ═══════════════════════ PUBLIC API (Controller) ═════════════════════

    def add_cart_row(self, item: dict):
        """
        Append one item to the cart table.
        If the barcode already exists, calls update_cart_row() instead.

        item keys: barcode (str), name (str), price (str|float),
                   qty (int), subtotal (str|float)
        """
        barcode = str(item.get("barcode", ""))
        if barcode in self._cart_rows:
            self.update_cart_row(barcode, item)
            return
        self._add_row(item)
        self._refresh_count()

    def remove_cart_row(self, barcode: str):
        """
        Remove the row matching `barcode` and re-stripe the remaining rows.
        """
        barcode = str(barcode)
        frame = self._cart_rows.pop(barcode, None)
        if frame:
            frame.destroy()
            del self._row_base_colors[barcode]
        self._restripe()
        self._refresh_count()

        # Show empty-state label if cart is now empty
        if not self._cart_rows:
            self._empty_label.grid(row=0, column=0, columnspan=1, pady=50)

    def update_cart_row(self, barcode: str, item: dict):
        """
        Destroy and rebuild the row for `barcode` with fresh data.
        Preserves visual position.
        """
        frame = self._cart_rows.get(str(barcode))
        if not frame:
            self.add_cart_row(item)
            return
        # Record position, destroy, re-add
        frame.destroy()
        del self._cart_rows[str(barcode)]
        del self._row_base_colors[str(barcode)]
        self._row_count -= 1
        self._add_row(item)

    def clear_cart(self):
        """Wipe the entire cart table and reset all state."""
        for widget in self.cart_frame.winfo_children():
            widget.destroy()
        self._cart_rows.clear()
        self._row_base_colors.clear()
        self._row_count = 0

        # Recreate empty-state label (was destroyed with children)
        self._empty_label = ctk.CTkLabel(
            self.cart_frame,
            text="🛒  Your cart is empty.\nScan a barcode above to add medicines.",
            font=ctk.CTkFont("Helvetica", 13),
            text_color=TEXT_MUTED,
            justify="center",
        )
        self._empty_label.grid(row=0, column=0, columnspan=1, pady=50)
        self.set_total("0.00")
        self.item_count_label.configure(text="0")
        self.feedback_label.configure(text="")

    def set_total(self, amount_str: str):
        """
        Update the large total label in the checkout panel.

        Parameters
        ----------
        amount_str : str
            Pre-formatted total, e.g. "1 240.00"
        """
        self.total_label.configure(text=f"{amount_str}  DZD")

    def show_loading(self, loading: bool):
        """Show / hide the checkout progress bar and lock controls."""
        if loading:
            self.checkout_progress.grid(row=0, column=0, sticky="ew",
                                         pady=(0, 4))
            self.checkout_progress.start()
            self.checkout_btn.configure(state="disabled",
                                         text="Processing…")
            self.add_btn.configure(state="disabled")
            self.barcode_entry.configure(state="disabled")
            self.configure(cursor="watch")
        else:
            self.checkout_progress.stop()
            self.checkout_progress.grid_forget()
            self.checkout_btn.configure(state="normal",
                                         text="🖨  Checkout & Print")
            self.add_btn.configure(state="normal")
            self.barcode_entry.configure(state="normal")
            self.configure(cursor="")
            self._safe_focus_entry()

    def show_feedback(self, message: str, success: bool = True):
        """Display an inline status message next to the scanner controls."""
        color = TEXT_SUCCESS if success else TEXT_ERROR
        self.feedback_label.configure(text=message, text_color=color)
        # Auto-clear after 3 s — guard so navigation away doesn't TclError
        self.after(3000, self._safe_clear_feedback)

    def _safe_focus_entry(self):
        """
        Focus the barcode entry only if the entry widget itself still exists.

        Checking self.winfo_exists() is NOT sufficient — CTk can destroy the
        internal canvas children of a CTkScrollableFrame before the outer
        SalesView frame is removed, leaving self alive but barcode_entry dead.
        We must check the entry widget directly and catch TclError as a
        final safety net.
        """
        try:
            if self.barcode_entry.winfo_exists():
                self.barcode_entry.focus()
        except Exception:
            pass

    def _safe_clear_feedback(self):
        """Clear the feedback label only if it still exists."""
        try:
            if self.feedback_label.winfo_exists():
                self.feedback_label.configure(text="")
        except Exception:
            pass

    def get_barcode_input(self) -> str:
        """Return the current (un-submitted) text in the barcode field."""
        return self.barcode_entry.get().strip()

    # ═══════════════════════ INTERNAL HELPERS ════════════════════════════

    def _refresh_count(self):
        """Sync the item-count badge with the number of rows in the cart."""
        count = len(self._cart_rows)
        self.item_count_label.configure(text=str(count))

    def _restripe(self):
        """
        Re-apply alternating stripe colours after a row is removed.
        Iterates over remaining row frames in grid order.
        """
        frames = list(self.cart_frame.winfo_children())
        # Filter to actual row frames (not the empty-state label)
        row_frames = [
            w for w in frames if isinstance(w, ctk.CTkFrame)
        ]
        self._row_count = 0
        for frame in row_frames:
            color = BG_ROW_ODD if self._row_count % 2 == 0 else BG_ROW_EVEN
            frame.configure(fg_color=color)
            # Update stored base color for the barcode this frame belongs to
            for bc, f in self._cart_rows.items():
                if f is frame:
                    self._row_base_colors[bc] = color
                    break
            self._row_count += 1


# ════════════════════════════ STANDALONE DEMO ════════════════════════════
# Run directly to preview with simulated cart data.
# python sales_view.py

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    DEMO_ITEMS = [
        {"barcode": "3400936069207", "name": "Paracetamol 500mg",
         "price": "150.00", "qty": 3, "subtotal": "450.00"},
        {"barcode": "3400935461446", "name": "Amoxicilline 1g",
         "price": "280.00", "qty": 1, "subtotal": "280.00"},
        {"barcode": "3400937362870", "name": "Ibuprofen 400mg",
         "price": "160.00", "qty": 2, "subtotal": "320.00"},
        {"barcode": "3400938154619", "name": "Oméprazole 20mg",
         "price": "130.00", "qty": 1, "subtotal": "130.00"},
    ]

    class _StubController:
        def __init__(self, view_ref): self.v = view_ref
        def on_add_to_cart(self, bc):
            self.v.show_feedback(f"Looking up {bc}…", success=True)
        def on_remove_from_cart(self, bc):
            self.v.remove_cart_row(bc)
            self.v.show_feedback("Item removed.", success=False)
        def on_qty_change(self, bc, delta):
            print(f"[stub] qty change → {bc}  Δ{delta:+}")
        def on_checkout(self):
            self.v.show_loading(True)
            self.v.after(2000, lambda: self.v.show_loading(False))
        def on_clear_cart(self):
            self.v.clear_cart()

    root = ctk.CTk()
    root.title("Sales View — Demo")
    root.geometry("1100x700")
    root.minsize(820, 520)
    root.grid_rowconfigure(0, weight=1)
    root.grid_columnconfigure(0, weight=1)

    view = SalesView(root)
    ctrl = _StubController(view)
    view.controller = ctrl

    # Pre-populate cart with demo data
    for item in DEMO_ITEMS:
        view.add_cart_row(item)
    view.set_total("1 180.00")

    root.mainloop()