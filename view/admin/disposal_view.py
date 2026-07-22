"""view/admin/disposal_view.py — Expiry disposal / write-off log."""
import customtkinter as ctk
from tkinter import messagebox

BG_DARK=("#F0F2F5","#242424"); BG_SIDEBAR=("#E2E8F0","#1a1a2e")
BG_CARD=("#FFFFFF","#2d2d2d"); BG_INPUT=("#F1F5F9","#1e1e2e")
BG_HEADER=("#E8EEFA","#1a1a2e"); BG_ODD=("#F8FAFC","#2a2a2a")
BG_EVEN=("#F1F5F9","#323232")
ACCENT_BLUE="#1f538d"; ACCENT_TEAL="#2fa572"; ACCENT_RED="#ef4444"
ACCENT_AMBER="#f59e0b"
TEXT_LIGHT=("#1a1a1a","#e2e8f0"); TEXT_MUTED=("#64748b","#94a3b8")
TEXT_HEAD=("#1d4ed8","#7dd3fc"); BORDER_CLR=("#D1D5DB","#374151")
BORDER_FOC="#1f538d"; SUCCESS_BG=("#d1fae5","#1a3a2e"); ERROR_BG=("#fee2e2","#3a1a1a")
REASONS=["Expired","Damaged","Contaminated","Recalled","Other"]


class DisposalView(ctk.CTkFrame):
    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller
        self._dialog = None
        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(1, weight=1); self.grid_columnconfigure(0, weight=1)
        self._build_header(); self._build_table()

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
        ctk.CTkLabel(tf, text="🗑  Disposal Log",
            font=ctk.CTkFont("Helvetica",20,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(tf, text="Expired · Damaged · Recalled · Write-off records",
            font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED
        ).grid(row=1, column=0, sticky="w")
        ctk.CTkButton(hdr, text="➕  Log Disposal", width=160, height=38, corner_radius=10,
            fg_color=ACCENT_RED, hover_color="#dc2626", text_color="white",
            font=ctk.CTkFont("Helvetica",13,"bold"),
            command=self._open_log_dialog
        ).grid(row=0, column=2, padx=(0,20), pady=13)

    def _build_table(self):
        panel = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=16,
            border_width=1, border_color=BORDER_CLR)
        panel.grid(row=1, column=0, sticky="nsew", padx=20, pady=16)
        panel.grid_rowconfigure(2, weight=1); panel.grid_columnconfigure(0, weight=1)
        tb = ctk.CTkFrame(panel, fg_color="transparent")
        tb.grid(row=0, column=0, padx=16, pady=(14,6), sticky="ew")
        tb.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(tb, text="📋  Disposal Records",
            font=ctk.CTkFont("Helvetica",15,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")
        self._count_lbl = ctk.CTkLabel(tb, text="0 records",
            font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED)
        self._count_lbl.grid(row=0, column=2, sticky="e")
        cols = [("#",3),("Medicine",22),("Barcode",12),("Qty",6),
                ("Reason",12),("Disposed By",12),("Date",14),("Notes",15)]
        hrow = ctk.CTkFrame(panel, fg_color=BG_HEADER, corner_radius=8)
        hrow.grid(row=1, column=0, padx=10, pady=(0,4), sticky="ew")
        for i,(l,w) in enumerate(cols):
            hrow.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hrow, text=l, anchor="w",
                font=ctk.CTkFont("Helvetica",11,"bold"), text_color=TEXT_HEAD
            ).grid(row=0, column=i, padx=8, pady=8, sticky="w")
        self._rows = ctk.CTkScrollableFrame(panel, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR, scrollbar_button_hover_color=ACCENT_BLUE)
        self._rows.grid(row=2, column=0, padx=10, pady=(0,12), sticky="nsew")
        self._rows.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self._rows, text="No disposal records yet.",
            font=ctk.CTkFont("Helvetica",13), text_color=TEXT_MUTED, justify="center"
        ).grid(row=0, column=0, pady=80)

    def _open_log_dialog(self):
        if self._dialog and self._dialog.winfo_exists(): self._dialog.focus(); return
        dlg = ctk.CTkToplevel(self); dlg.title("Log Disposal")
        dlg.geometry("420x400"); dlg.resizable(False,False)
        dlg.grab_set(); dlg.configure(fg_color=BG_DARK)
        self._dialog = dlg
        hdr = ctk.CTkFrame(dlg, fg_color=BG_SIDEBAR, height=52, corner_radius=0)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="🗑  Log Medicine Disposal",
            font=ctk.CTkFont("Helvetica",14,"bold"), text_color=TEXT_LIGHT
        ).pack(side="left", padx=20, pady=12)
        sf = ctk.CTkScrollableFrame(dlg, fg_color=BG_DARK,
            scrollbar_button_color=BORDER_CLR, scrollbar_button_hover_color=ACCENT_BLUE)
        sf.pack(fill="both", expand=True); sf.grid_columnconfigure(0, weight=1)
        self._d_fields = {}; r = 0
        def section(txt, row):
            ctk.CTkLabel(sf, text=txt, font=ctk.CTkFont("Helvetica",10,"bold"),
                text_color=TEXT_MUTED).grid(row=row, column=0, padx=20, pady=(12,2), sticky="w")
        def field(key, ph, row):
            e = ctk.CTkEntry(sf, placeholder_text=ph, height=36,
                fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
                corner_radius=8, text_color=TEXT_LIGHT, placeholder_text_color=TEXT_MUTED)
            e.grid(row=row, column=0, padx=16, pady=(0,4), sticky="ew")
            self._d_fields[key] = e
        section("MEDICINE", r); r+=1
        field("barcode", "Barcode (scan or type)", r); r+=1
        field("name",    "Medicine name",          r); r+=1
        section("DISPOSAL DETAILS", r); r+=1
        field("quantity", "Quantity to write off", r); r+=1
        ctk.CTkLabel(sf, text="REASON", font=ctk.CTkFont("Helvetica",10,"bold"),
            text_color=TEXT_MUTED).grid(row=r, column=0, padx=20, pady=(12,2), sticky="w"); r+=1
        rm = ctk.CTkOptionMenu(sf, values=REASONS,
            fg_color=BG_INPUT, button_color=ACCENT_BLUE, button_hover_color="#2563ab",
            dropdown_fg_color=BG_CARD, dropdown_hover_color=ACCENT_BLUE,
            text_color=TEXT_LIGHT, dropdown_text_color=TEXT_LIGHT, height=36)
        rm.set("Expired"); rm.grid(row=r, column=0, padx=16, pady=(0,4), sticky="ew")
        self._d_reason = rm; r+=1
        section("NOTES (optional)", r); r+=1
        nb = ctk.CTkTextbox(sf, height=52, fg_color=BG_INPUT,
            border_color=BORDER_CLR, border_width=1, corner_radius=8, text_color=TEXT_LIGHT)
        nb.grid(row=r, column=0, padx=16, pady=(0,8), sticky="ew"); r+=1
        self._d_notes = nb
        ctk.CTkFrame(sf, height=1, fg_color=BORDER_CLR).grid(
            row=r, column=0, sticky="ew", padx=16, pady=(4,10)); r+=1
        bf = ctk.CTkFrame(sf, fg_color="transparent")
        bf.grid(row=r, column=0, padx=16, pady=(0,20), sticky="ew")
        bf.grid_columnconfigure(0, weight=1); bf.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(bf, text="✕  Cancel", height=40, corner_radius=10,
            fg_color=BG_INPUT, hover_color=BORDER_CLR, text_color=TEXT_MUTED,
            command=dlg.destroy).grid(row=0, column=0, padx=(0,6), sticky="ew")
        ctk.CTkButton(bf, text="✔  Log Disposal", height=40, corner_radius=10,
            fg_color=ACCENT_RED, hover_color="#dc2626", text_color="white",
            font=ctk.CTkFont("Helvetica",13,"bold"),
            command=self._submit_disposal).grid(row=0, column=1, padx=(6,0), sticky="ew")

    def _submit_disposal(self):
        f = self._d_fields
        data = {"barcode":f["barcode"].get().strip(),"name":f["name"].get().strip(),
                "quantity":f["quantity"].get().strip(),"reason":self._d_reason.get(),
                "notes":self._d_notes.get("1.0","end").strip()}
        if self.controller: self.controller.on_log_disposal(data)

    def render(self, records):
        for w in self._rows.winfo_children(): w.destroy()
        n = len(records)
        self._count_lbl.configure(text=f"{n} record{'s' if n!=1 else ''}")
        if not records:
            ctk.CTkLabel(self._rows, text="No disposal records yet.",
                font=ctk.CTkFont("Helvetica",13), text_color=TEXT_MUTED, justify="center"
            ).grid(row=0, column=0, pady=80); return
        for i,rec in enumerate(records):
            bg = BG_ODD if i%2==0 else BG_EVEN
            row = ctk.CTkFrame(self._rows, fg_color=bg, corner_radius=8, height=44)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew"); row.grid_propagate(False)
            for j,w in enumerate([3,22,12,6,12,12,14,15]):
                row.grid_columnconfigure(j, weight=w)
            def lbl(text,col,color=TEXT_LIGHT,bold=False):
                ctk.CTkLabel(row, text=str(text), anchor="w",
                    font=ctk.CTkFont("Helvetica",12,"bold" if bold else "normal"),
                    text_color=color).grid(row=0,column=col,padx=8,sticky="w")
            lbl(i+1, 0, TEXT_MUTED)
            lbl(rec["name"], 1, TEXT_LIGHT, bold=True)
            lbl(rec["barcode"], 2, TEXT_MUTED)
            lbl(rec["quantity"], 3, ACCENT_RED, bold=True)
            reason_col = ACCENT_RED if rec["reason"]=="Expired" else ACCENT_AMBER
            lbl(rec["reason"], 4, reason_col)
            lbl(rec["disposed_by"], 5, TEXT_MUTED)
            dt = str(rec["disposed_at"])[:10]
            lbl(dt, 6, TEXT_MUTED)
            lbl((rec.get("notes") or "")[:20], 7, TEXT_MUTED)

    def close_dialog(self):
        if self._dialog and self._dialog.winfo_exists(): self._dialog.destroy()