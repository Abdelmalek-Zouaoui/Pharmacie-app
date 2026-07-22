"""view/admin/report_view.py — Sales reports & reorder suggestions."""
import customtkinter as ctk
from datetime import date, timedelta

BG_DARK=("#F0F2F5","#242424"); BG_SIDEBAR=("#E2E8F0","#1a1a2e")
BG_CARD=("#FFFFFF","#2d2d2d"); BG_INPUT=("#F1F5F9","#1e1e2e")
BG_HEADER=("#E8EEFA","#1a1a2e"); BG_ODD=("#F8FAFC","#2a2a2a")
BG_EVEN=("#F1F5F9","#323232"); BG_HOVER=("#E2E8F0","#3a3a3a")
ACCENT_BLUE="#1f538d"; ACCENT_TEAL="#2fa572"; ACCENT_AMBER="#f59e0b"
ACCENT_RED="#ef4444"; ACCENT_GREEN="#16a34a"
TEXT_LIGHT=("#1a1a1a","#e2e8f0"); TEXT_MUTED=("#64748b","#94a3b8")
TEXT_HEAD=("#1d4ed8","#7dd3fc"); BORDER_CLR=("#D1D5DB","#374151")
BORDER_FOC="#1f538d"


class ReportView(ctk.CTkFrame):
    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller
        self._active_tab = "daily"
        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(2, weight=1); self.grid_columnconfigure(0, weight=1)
        self._build_header(); self._build_tab_bar(); self._build_content()

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_SIDEBAR, height=64, corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew"); hdr.grid_columnconfigure(1, weight=1)
        hdr.grid_propagate(False)
        ctk.CTkButton(hdr, text="←  Back", width=90, height=36, corner_radius=8,
            fg_color="transparent", hover_color=ACCENT_BLUE, text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica",13),
            command=lambda: self.controller and self.controller.navigate("dashboard")
        ).grid(row=0, column=0, padx=(16,0), pady=14)
        tf = ctk.CTkFrame(hdr, fg_color="transparent")
        tf.grid(row=0, column=1, padx=20, sticky="w")
        ctk.CTkLabel(tf, text="📊  Sales Reports",
            font=ctk.CTkFont("Helvetica",20,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(tf, text="Daily · Monthly · Reorder suggestions",
            font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED
        ).grid(row=1, column=0, sticky="w")
        # Date pickers
        ctrl = ctk.CTkFrame(hdr, fg_color="transparent")
        ctrl.grid(row=0, column=2, padx=20, sticky="e")
        ctk.CTkLabel(ctrl, text="Date:", font=ctk.CTkFont("Helvetica",12),
            text_color=TEXT_MUTED).grid(row=0, column=0, padx=(0,6))
        self._date_entry = ctk.CTkEntry(ctrl, width=110, height=32,
            fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
            corner_radius=8, text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica",12))
        self._date_entry.insert(0, date.today().isoformat())
        self._date_entry.grid(row=0, column=1, padx=(0,6))
        ctk.CTkButton(ctrl, text="⟳  Load", width=80, height=32, corner_radius=8,
            fg_color=ACCENT_BLUE, hover_color="#2563ab", text_color="white",
            command=self._on_load).grid(row=0, column=2, padx=(0,6))
        ctk.CTkButton(ctrl, text="🖨  PDF", width=80, height=32, corner_radius=8,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            command=self._on_export_pdf).grid(row=0, column=3)

    def _build_tab_bar(self):
        bar = ctk.CTkFrame(self, fg_color=BG_CARD, height=46, corner_radius=0)
        bar.grid(row=1, column=0, sticky="ew"); bar.grid_propagate(False)
        self._tab_btns = {}
        for i,(key,label) in enumerate([("daily","📋  Daily Report"),
                                         ("monthly","📅  Monthly Summary"),
                                         ("reorder","🔄  Reorder Suggestions")]):
            btn = ctk.CTkButton(bar, text=label, width=220, height=38, corner_radius=0,
                fg_color=ACCENT_BLUE if key==self._active_tab else "transparent",
                hover_color=ACCENT_BLUE, text_color=TEXT_LIGHT,
                font=ctk.CTkFont("Helvetica",13,"bold" if key==self._active_tab else "normal"),
                command=lambda k=key: self._switch_tab(k))
            btn.grid(row=0, column=i, padx=(16 if i==0 else 2,0), pady=4)
            self._tab_btns[key] = btn

    def _switch_tab(self, key):
        self._active_tab = key
        for k,btn in self._tab_btns.items():
            btn.configure(fg_color=ACCENT_BLUE if k==key else "transparent",
                font=ctk.CTkFont("Helvetica",13,"bold" if k==key else "normal"))
        for k,f in self._frames.items():
            f.grid() if k==key else f.grid_remove()

    def _build_content(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.grid(row=2, column=0, sticky="nsew")
        container.grid_rowconfigure(0, weight=1); container.grid_columnconfigure(0, weight=1)
        self._frames = {}

        # Daily
        df = ctk.CTkFrame(container, fg_color="transparent")
        df.grid(row=0, column=0, sticky="nsew")
        df.grid_rowconfigure(1, weight=1); df.grid_columnconfigure(0, weight=1)
        self._build_daily_panel(df)
        self._frames["daily"] = df

        # Monthly
        mf = ctk.CTkFrame(container, fg_color="transparent")
        mf.grid(row=0, column=0, sticky="nsew")
        mf.grid_rowconfigure(1, weight=1); mf.grid_columnconfigure(0, weight=1)
        self._build_monthly_panel(mf)
        self._frames["monthly"] = mf; mf.grid_remove()

        # Reorder
        rf = ctk.CTkFrame(container, fg_color="transparent")
        rf.grid(row=0, column=0, sticky="nsew")
        rf.grid_rowconfigure(1, weight=1); rf.grid_columnconfigure(0, weight=1)
        self._build_reorder_panel(rf)
        self._frames["reorder"] = rf; rf.grid_remove()

    def _build_daily_panel(self, parent):
        # Summary strip
        strip = ctk.CTkFrame(parent, fg_color="transparent")
        strip.grid(row=0, column=0, padx=16, pady=(12,6), sticky="ew")
        for i in range(3): strip.grid_columnconfigure(i, weight=1)
        for col,(icon,lbl,attr,color) in enumerate([
            ("💰","Total Revenue","_d_total",ACCENT_TEAL),
            ("🧾","Transactions","_d_count",ACCENT_BLUE),
            ("💊","Items Sold","_d_items",ACCENT_AMBER)]):
            tile = ctk.CTkFrame(strip, fg_color=BG_CARD, corner_radius=12,
                border_width=1, border_color=color)
            tile.grid(row=0, column=col, padx=6, sticky="ew", ipady=6)
            ctk.CTkLabel(tile, text=icon, font=ctk.CTkFont("Helvetica",20),
                text_color=color).grid(row=0, column=0, padx=14, pady=(10,0))
            v = ctk.CTkLabel(tile, text="—",
                font=ctk.CTkFont("Helvetica",24,"bold"), text_color=color)
            v.grid(row=1, column=0, padx=14)
            setattr(self, attr, v)
            ctk.CTkLabel(tile, text=lbl, font=ctk.CTkFont("Helvetica",10),
                text_color=TEXT_MUTED).grid(row=2, column=0, padx=14, pady=(0,10))
        # Table
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
            border_width=1, border_color=BORDER_CLR)
        card.grid(row=1, column=0, padx=16, pady=(0,16), sticky="nsew")
        card.grid_columnconfigure(0, weight=1); card.grid_rowconfigure(1, weight=1)
        cols = [("Sale #",6),("Time",12),("Cashier",14),("Items",8),("Total",12)]
        hrow = ctk.CTkFrame(card, fg_color=BG_HEADER, corner_radius=8)
        hrow.grid(row=0, column=0, padx=10, pady=(10,4), sticky="ew")
        for i,(l,w) in enumerate(cols):
            hrow.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hrow, text=l, anchor="w",
                font=ctk.CTkFont("Helvetica",11,"bold"), text_color=TEXT_HEAD
            ).grid(row=0, column=i, padx=8, pady=8, sticky="w")
        self._daily_rows = ctk.CTkScrollableFrame(card, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR, scrollbar_button_hover_color=ACCENT_BLUE)
        self._daily_rows.grid(row=1, column=0, padx=10, pady=(0,10), sticky="nsew")
        self._daily_rows.grid_columnconfigure(0, weight=1)

    def _build_monthly_panel(self, parent):
        strip = ctk.CTkFrame(parent, fg_color="transparent")
        strip.grid(row=0, column=0, padx=16, pady=(12,6), sticky="ew")
        for i in range(3): strip.grid_columnconfigure(i, weight=1)
        for col,(icon,lbl,attr,color) in enumerate([
            ("💰","Total Revenue","_m_total",ACCENT_TEAL),
            ("🧾","Transactions","_m_count",ACCENT_BLUE),
            ("📅","Period","_m_period",ACCENT_AMBER)]):
            tile = ctk.CTkFrame(strip, fg_color=BG_CARD, corner_radius=12,
                border_width=1, border_color=color)
            tile.grid(row=0, column=col, padx=6, sticky="ew", ipady=6)
            ctk.CTkLabel(tile, text=icon, font=ctk.CTkFont("Helvetica",20),
                text_color=color).grid(row=0, column=0, padx=14, pady=(10,0))
            v = ctk.CTkLabel(tile, text="—",
                font=ctk.CTkFont("Helvetica",20,"bold"), text_color=color)
            v.grid(row=1, column=0, padx=14)
            setattr(self, attr, v)
            ctk.CTkLabel(tile, text=lbl, font=ctk.CTkFont("Helvetica",10),
                text_color=TEXT_MUTED).grid(row=2, column=0, padx=14, pady=(0,10))
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
            border_width=1, border_color=BORDER_CLR)
        card.grid(row=1, column=0, padx=16, pady=(0,16), sticky="nsew")
        card.grid_columnconfigure(0, weight=1); card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(card, text="🏆  Top Selling Medicines",
            font=ctk.CTkFont("Helvetica",14,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, padx=16, pady=(14,8), sticky="w")
        cols = [("#",3),("Medicine",28),("Barcode",14),("Units Sold",10),("Revenue (DZD)",14)]
        hrow = ctk.CTkFrame(card, fg_color=BG_HEADER, corner_radius=8)
        hrow.grid(row=1, column=0, padx=10, pady=(0,4), sticky="ew")
        for i,(l,w) in enumerate(cols):
            hrow.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hrow, text=l, anchor="w",
                font=ctk.CTkFont("Helvetica",11,"bold"), text_color=TEXT_HEAD
            ).grid(row=0, column=i, padx=8, pady=8, sticky="w")
        self._monthly_rows = ctk.CTkScrollableFrame(card, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR, scrollbar_button_hover_color=ACCENT_BLUE)
        self._monthly_rows.grid(row=2, column=0, padx=10, pady=(0,10), sticky="nsew")
        self._monthly_rows.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(2, weight=1)

    def _build_reorder_panel(self, parent):
        card = ctk.CTkFrame(parent, fg_color=BG_CARD, corner_radius=16,
            border_width=1, border_color=BORDER_CLR)
        card.grid(row=0, column=0, padx=16, pady=(12,16), sticky="nsew")
        card.grid_columnconfigure(0, weight=1); card.grid_rowconfigure(2, weight=1)
        parent.grid_rowconfigure(0, weight=1)
        ctk.CTkLabel(card, text="🔄  Reorder Suggestions",
            font=ctk.CTkFont("Helvetica",14,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, padx=16, pady=(14,4), sticky="w")
        ctk.CTkLabel(card,
            text="Medicines at or below minimum stock level, cross-referenced with known suppliers.",
            font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED
        ).grid(row=1, column=0, padx=16, pady=(0,8), sticky="w")
        cols = [("#",3),("Medicine",22),("Current Stock",12),("Min Stock",10),
                ("Suppliers",20),("Export PO",10)]
        hrow = ctk.CTkFrame(card, fg_color=BG_HEADER, corner_radius=8)
        hrow.grid(row=2, column=0, padx=10, pady=(0,4), sticky="ew")
        for i,(l,w) in enumerate(cols):
            hrow.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hrow, text=l, anchor="w",
                font=ctk.CTkFont("Helvetica",11,"bold"), text_color=TEXT_HEAD
            ).grid(row=0, column=i, padx=8, pady=8, sticky="w")
        self._reorder_rows = ctk.CTkScrollableFrame(card, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR, scrollbar_button_hover_color=ACCENT_BLUE)
        self._reorder_rows.grid(row=3, column=0, padx=10, pady=(0,10), sticky="nsew")
        self._reorder_rows.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(3, weight=1)

    def _on_load(self):
        if self.controller: self.controller.on_load_report(
            self._date_entry.get().strip(), self._active_tab)

    def _on_export_pdf(self):
        if self.controller: self.controller.on_export_report_pdf(
            self._date_entry.get().strip(), self._active_tab)

    # ── Public API ──────────────────────────────────────────────────────
    def render_daily(self, sales):
        for w in self._daily_rows.winfo_children(): w.destroy()
        total_rev = sum(s["total"] for s in sales)
        total_items = sum(len(s["items"]) for s in sales)
        self._d_total.configure(text=f"{total_rev:,.0f} DA")
        self._d_count.configure(text=str(len(sales)))
        self._d_items.configure(text=str(total_items))
        if not sales:
            ctk.CTkLabel(self._daily_rows, text="No sales recorded for this date.",
                font=ctk.CTkFont("Helvetica",12), text_color=TEXT_MUTED
            ).grid(row=0, column=0, pady=40); return
        for i,s in enumerate(sales):
            bg = BG_ODD if i%2==0 else BG_EVEN
            row = ctk.CTkFrame(self._daily_rows, fg_color=bg, corner_radius=8, height=42)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew"); row.grid_propagate(False)
            for j,w in enumerate([6,12,14,8,12]): row.grid_columnconfigure(j, weight=w)
            def lbl(text,col,color=TEXT_LIGHT,bold=False):
                ctk.CTkLabel(row, text=text, anchor="w",
                    font=ctk.CTkFont("Helvetica",12,"bold" if bold else "normal"),
                    text_color=color).grid(row=0,column=col,padx=8,sticky="w")
            lbl(f"#{s['sale_id']}", 0, TEXT_MUTED)
            time_str = str(s["sale_date"])[11:16] if len(str(s["sale_date"]))>10 else "—"
            lbl(time_str, 1, TEXT_MUTED)
            lbl(s.get("cashier","—"), 2, TEXT_LIGHT)
            lbl(str(len(s["items"])), 3, TEXT_MUTED)
            lbl(f"{s['total']:,.2f} DA", 4, ACCENT_TEAL, bold=True)

    def render_monthly(self, data):
        for w in self._monthly_rows.winfo_children(): w.destroy()
        self._m_total.configure(text=f"{data['total_revenue']:,.0f} DA")
        self._m_count.configure(text=str(data['tx_count']))
        self._m_period.configure(text=f"{data['start']} → {data['end']}")
        meds = data.get("top_medicines", [])
        if not meds:
            ctk.CTkLabel(self._monthly_rows, text="No sales in this period.",
                font=ctk.CTkFont("Helvetica",12), text_color=TEXT_MUTED
            ).grid(row=0, column=0, pady=40); return
        for i,m in enumerate(meds):
            bg = BG_ODD if i%2==0 else BG_EVEN
            row = ctk.CTkFrame(self._monthly_rows, fg_color=bg, corner_radius=8, height=42)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew"); row.grid_propagate(False)
            for j,w in enumerate([3,28,14,10,14]): row.grid_columnconfigure(j, weight=w)
            def lbl(text,col,color=TEXT_LIGHT,bold=False):
                ctk.CTkLabel(row, text=text, anchor="w",
                    font=ctk.CTkFont("Helvetica",12,"bold" if bold else "normal"),
                    text_color=color).grid(row=0,column=col,padx=8,sticky="w")
            lbl(str(i+1), 0, TEXT_MUTED)
            lbl(m["name"], 1, TEXT_LIGHT, bold=True)
            lbl(m["barcode"], 2, TEXT_MUTED)
            lbl(str(m["units"]), 3, ACCENT_AMBER)
            lbl(f"{m['revenue']:,.2f}", 4, ACCENT_TEAL, bold=True)

    def render_reorder(self, items):
        for w in self._reorder_rows.winfo_children(): w.destroy()
        if not items:
            ctk.CTkLabel(self._reorder_rows,
                text="✅  All medicines are sufficiently stocked.",
                font=ctk.CTkFont("Helvetica",12), text_color=ACCENT_TEAL
            ).grid(row=0, column=0, pady=40); return
        for i,m in enumerate(items):
            bg = BG_ODD if i%2==0 else BG_EVEN
            row = ctk.CTkFrame(self._reorder_rows, fg_color=bg, corner_radius=8, height=46)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew"); row.grid_propagate(False)
            for j,w in enumerate([3,22,12,10,20,10]): row.grid_columnconfigure(j, weight=w)
            def lbl(text,col,color=TEXT_LIGHT,bold=False):
                ctk.CTkLabel(row, text=text, anchor="w",
                    font=ctk.CTkFont("Helvetica",12,"bold" if bold else "normal"),
                    text_color=color).grid(row=0,column=col,padx=8,sticky="w")
            lbl(str(i+1), 0, TEXT_MUTED)
            lbl(m["name"], 1, TEXT_LIGHT, bold=True)
            qty_color = ACCENT_RED if m["qty"]==0 else ACCENT_AMBER
            lbl(str(m["qty"]), 2, qty_color, bold=True)
            lbl(str(m.get("min_stock",5)), 3, TEXT_MUTED)
            sup = (m.get("suppliers") or "—")[:30]
            lbl(sup, 4, TEXT_MUTED)
            ctk.CTkButton(row, text="PO PDF", width=64, height=30, corner_radius=6,
                fg_color=ACCENT_BLUE, hover_color="#2563ab", text_color="white",
                font=ctk.CTkFont("Helvetica",10,"bold"),
                command=lambda bc=m["barcode"],n=m["name"]:
                    self.controller and self.controller.on_generate_po(bc,n)
            ).grid(row=0, column=5, padx=6, pady=8)