"""view/admin/customer_view.py — Customer / Patient management page."""
import customtkinter as ctk
from tkinter import messagebox

BG_DARK=("#F0F2F5","#242424"); BG_SIDEBAR=("#E2E8F0","#1a1a2e")
BG_CARD=("#FFFFFF","#2d2d2d"); BG_INPUT=("#F1F5F9","#1e1e2e")
BG_HEADER=("#E8EEFA","#1a1a2e"); BG_ODD=("#F8FAFC","#2a2a2a")
BG_EVEN=("#F1F5F9","#323232"); BG_HOVER=("#E2E8F0","#3a3a3a")
ACCENT_BLUE="#1f538d"; ACCENT_TEAL="#2fa572"; ACCENT_RED="#ef4444"
ACCENT_AMBER="#f59e0b"
TEXT_LIGHT=("#1a1a1a","#e2e8f0"); TEXT_MUTED=("#64748b","#94a3b8")
TEXT_HEAD=("#1d4ed8","#7dd3fc"); BORDER_CLR=("#D1D5DB","#374151")
BORDER_FOC="#1f538d"; SUCCESS_BG=("#d1fae5","#1a3a2e"); ERROR_BG=("#fee2e2","#3a1a1a")


class CustomerView(ctk.CTkFrame):
    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller
        self._dialog = None
        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_header()
        self._build_table()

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
        ctk.CTkLabel(tf, text="👤  Customer Records",
            font=ctk.CTkFont("Helvetica",20,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(tf, text="Patient profiles · Purchase history · Contact details",
            font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED
        ).grid(row=1, column=0, sticky="w")
        ctk.CTkButton(hdr, text="➕  Add Customer", width=160, height=38, corner_radius=10,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            font=ctk.CTkFont("Helvetica",13,"bold"),
            command=self._open_add_dialog
        ).grid(row=0, column=2, padx=(0,20), pady=13)

    def _build_table(self):
        # Search bar
        sb = ctk.CTkFrame(self, fg_color="transparent")
        sb.grid(row=1, column=0, padx=20, pady=(12,0), sticky="ew")
        self._search_entry = ctk.CTkEntry(sb, placeholder_text="🔍  Search by name, phone or email…",
            height=38, fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
            corner_radius=10, text_color=TEXT_LIGHT, placeholder_text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica",13))
        self._search_entry.pack(side="left", fill="x", expand=True, padx=(0,10))
        self._search_entry.bind("<KeyRelease>", lambda e: self._on_search())
        ctk.CTkButton(sb, text="✕  Clear", width=80, height=38, corner_radius=10,
            fg_color=BG_INPUT, hover_color=BORDER_CLR, text_color=TEXT_MUTED,
            command=self._clear_search).pack(side="left")

        panel = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=16,
            border_width=1, border_color=BORDER_CLR)
        panel.grid(row=2, column=0, sticky="nsew", padx=20, pady=12)
        panel.grid_rowconfigure(2, weight=1); panel.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        tb = ctk.CTkFrame(panel, fg_color="transparent")
        tb.grid(row=0, column=0, padx=16, pady=(14,6), sticky="ew")
        tb.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(tb, text="👥  All Customers",
            font=ctk.CTkFont("Helvetica",15,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")
        self._count_lbl = ctk.CTkLabel(tb, text="0 customers",
            font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED)
        self._count_lbl.grid(row=0, column=2, sticky="e")

        cols = [("#",3),("Name",22),("Phone",14),("Email",20),("Notes",25),("Actions",8)]
        hrow = ctk.CTkFrame(panel, fg_color=BG_HEADER, corner_radius=8)
        hrow.grid(row=1, column=0, padx=10, pady=(0,4), sticky="ew")
        for i,(lbl,w) in enumerate(cols):
            hrow.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hrow, text=lbl, anchor="w",
                font=ctk.CTkFont("Helvetica",11,"bold"), text_color=TEXT_HEAD
            ).grid(row=0, column=i, padx=8, pady=8, sticky="w")

        self._rows = ctk.CTkScrollableFrame(panel, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR, scrollbar_button_hover_color=ACCENT_BLUE)
        self._rows.grid(row=2, column=0, padx=10, pady=(0,12), sticky="nsew")
        self._rows.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self._rows,
            text="👤  No customers yet.\nClick  ➕ Add Customer  to get started.",
            font=ctk.CTkFont("Helvetica",13), text_color=TEXT_MUTED, justify="center"
        ).grid(row=0, column=0, pady=80)
        self._all_customers = []

    def _add_row(self, idx, c):
        bg = BG_ODD if idx%2==0 else BG_EVEN
        row = ctk.CTkFrame(self._rows, fg_color=bg, corner_radius=8, height=44)
        row.grid(row=idx, column=0, padx=2, pady=2, sticky="ew"); row.grid_propagate(False)
        for i,w in enumerate([3,22,14,20,25,8]): row.grid_columnconfigure(i, weight=w)
        row.bind("<Enter>", lambda e,r=row: r.configure(fg_color=BG_HOVER))
        row.bind("<Leave>", lambda e,r=row,b=bg: r.configure(fg_color=b))
        def lbl(text,col,color=TEXT_LIGHT,bold=False):
            ctk.CTkLabel(row, text=text, anchor="w",
                font=ctk.CTkFont("Helvetica",12,"bold" if bold else "normal"),
                text_color=color).grid(row=0, column=col, padx=8, sticky="w")
        lbl(str(idx+1), 0, TEXT_MUTED)
        lbl(c["name"], 1, TEXT_LIGHT, bold=True)
        lbl(c.get("phone") or "—", 2, TEXT_MUTED)
        lbl(c.get("email") or "—", 3, TEXT_MUTED)
        notes = (c.get("notes") or "")[:35]
        lbl(notes, 4, TEXT_MUTED)
        act = ctk.CTkFrame(row, fg_color="transparent")
        act.grid(row=0, column=5, padx=4, pady=8)
        ctk.CTkButton(act, text="👁", width=30, height=28, corner_radius=6,
            fg_color=BG_INPUT, hover_color=ACCENT_BLUE, text_color=TEXT_LIGHT,
            command=lambda cid=c["customer_id"]: self._open_detail(cid)
        ).grid(row=0, column=0, padx=2)
        ctk.CTkButton(act, text="🗑", width=30, height=28, corner_radius=6,
            fg_color=BG_INPUT, hover_color="#3a1a1a", text_color=ACCENT_RED,
            command=lambda cid=c["customer_id"],n=c["name"]: self._confirm_delete(cid,n)
        ).grid(row=0, column=1, padx=2)

    def _confirm_delete(self, cid, name):
        if messagebox.askyesno("Delete Customer", f"Delete customer:\n\n  {name}\n\nThis cannot be undone."):
            if self.controller: self.controller.on_delete_customer(cid)

    def _on_search(self):
        q = self._search_entry.get().strip().lower()
        filtered = [c for c in self._all_customers if
            q in c["name"].lower() or q in (c.get("phone") or "").lower()
            or q in (c.get("email") or "").lower()] if q else self._all_customers
        self._render_rows(filtered)

    def _clear_search(self):
        self._search_entry.delete(0,"end"); self._render_rows(self._all_customers)

    def _open_add_dialog(self):
        if self._dialog and self._dialog.winfo_exists(): self._dialog.focus(); return
        dlg = ctk.CTkToplevel(self); dlg.title("Add Customer"); dlg.geometry("440x480")
        dlg.resizable(False,False); dlg.grab_set(); dlg.configure(fg_color=BG_DARK)
        self._dialog = dlg
        hdr = ctk.CTkFrame(dlg, fg_color=BG_SIDEBAR, height=52, corner_radius=0)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="➕  Add New Customer",
            font=ctk.CTkFont("Helvetica",14,"bold"), text_color=TEXT_LIGHT
        ).pack(side="left", padx=20, pady=12)
        sf = ctk.CTkScrollableFrame(dlg, fg_color=BG_DARK,
            scrollbar_button_color=BORDER_CLR, scrollbar_button_hover_color=ACCENT_BLUE)
        sf.pack(fill="both", expand=True); sf.grid_columnconfigure(0, weight=1)
        self._c_fields = {}; r = 0
        def section(txt, row):
            ctk.CTkLabel(sf, text=txt, font=ctk.CTkFont("Helvetica",10,"bold"),
                text_color=TEXT_MUTED).grid(row=row, column=0, padx=20, pady=(12,2), sticky="w")
        def field(key, ph, row):
            e = ctk.CTkEntry(sf, placeholder_text=ph, height=36,
                fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
                corner_radius=8, text_color=TEXT_LIGHT, placeholder_text_color=TEXT_MUTED)
            e.grid(row=row, column=0, padx=16, pady=(0,4), sticky="ew")
            e.bind("<FocusIn>",  lambda ev,w=e: w.configure(border_color=BORDER_FOC))
            e.bind("<FocusOut>", lambda ev,w=e: w.configure(border_color=BORDER_CLR))
            self._c_fields[key] = e
        section("PATIENT DETAILS", r); r+=1
        field("name",    "Full name  (required)", r); r+=1
        field("phone",   "Phone number",           r); r+=1
        field("email",   "Email address",          r); r+=1
        section("ADDRESS & NOTES", r); r+=1
        field("address", "Street address, city",   r); r+=1
        nb = ctk.CTkTextbox(sf, height=60, fg_color=BG_INPUT,
            border_color=BORDER_CLR, border_width=1, corner_radius=8, text_color=TEXT_LIGHT)
        nb.grid(row=r, column=0, padx=16, pady=(0,8), sticky="ew"); r+=1
        self._c_notes = nb
        ctk.CTkFrame(sf, height=1, fg_color=BORDER_CLR).grid(
            row=r, column=0, sticky="ew", padx=16, pady=(4,10)); r+=1
        bf = ctk.CTkFrame(sf, fg_color="transparent")
        bf.grid(row=r, column=0, padx=16, pady=(0,20), sticky="ew")
        bf.grid_columnconfigure(0, weight=1); bf.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(bf, text="✕  Cancel", height=40, corner_radius=10,
            fg_color=BG_INPUT, hover_color=BORDER_CLR, text_color=TEXT_MUTED,
            command=dlg.destroy).grid(row=0, column=0, padx=(0,6), sticky="ew")
        ctk.CTkButton(bf, text="✔  Save Customer", height=40, corner_radius=10,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            font=ctk.CTkFont("Helvetica",13,"bold"),
            command=self._submit_add).grid(row=0, column=1, padx=(6,0), sticky="ew")

    def _submit_add(self):
        f = self._c_fields
        data = {"name": f["name"].get().strip(), "phone": f["phone"].get().strip(),
                "email": f["email"].get().strip(), "address": f["address"].get().strip(),
                "notes": self._c_notes.get("1.0","end").strip()}
        if self.controller: self.controller.on_add_customer(data)

    def _open_detail(self, customer_id):
        if self.controller: self.controller.on_view_customer(customer_id)

    # ── Public API ──────────────────────────────────────────────────────
    def render(self, customers):
        self._all_customers = customers
        self._render_rows(customers)

    def _render_rows(self, customers):
        for w in self._rows.winfo_children(): w.destroy()
        n = len(customers)
        self._count_lbl.configure(text=f"{n} customer{'s' if n!=1 else ''}")
        if not customers:
            ctk.CTkLabel(self._rows,
                text="👤  No customers found.",
                font=ctk.CTkFont("Helvetica",13), text_color=TEXT_MUTED, justify="center"
            ).grid(row=0, column=0, pady=80); return
        for i,c in enumerate(customers): self._add_row(i,c)

    def show_message(self, msg, success=True):
        pass  # modal dialogs handle their own feedback

    def close_dialog(self):
        if self._dialog and self._dialog.winfo_exists(): self._dialog.destroy()