"""
view/admin/supplier_view.py
---------------------------
Supplier Management — full-page roster + modal dialogs.

Add Supplier  → ➕ button in header  → CTkToplevel form
Manage Products → click any row      → CTkToplevel medicine-types panel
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


WILAYA_LIST = [
    "Adrar","Chlef","Laghouat","Oum El Bouaghi","Batna","Béjaïa","Biskra",
    "Béchar","Blida","Bouira","Tamanrasset","Tébessa","Tlemcen","Tiaret",
    "Tizi Ouzou","Alger","Djelfa","Jijel","Sétif","Saïda","Skikda",
    "Sidi Bel Abbès","Annaba","Guelma","Constantine","Médéa","Mostaganem",
    "M'Sila","Mascara","Ouargla","Oran","El Bayadh","Illizi",
    "Bordj Bou Arréridj","Boumerdès","El Tarf","Tindouf","Tissemsilt",
    "El Oued","Khenchela","Souk Ahras","Tipaza","Mila","Aïn Defla","Naâma",
    "Aïn Témouchent","Ghardaïa","Relizane","Timimoun","Bordj Badji Mokhtar",
    "Ouled Djellal","Béni Abbès","In Salah","In Guezzam","Touggourt","Djanet",
    "El M'Ghair","El Meniaa",
]

MED_CATEGORIES = [
    "Antibiotics","Analgesics / Pain Relief","Antipyretics",
    "Antivirals","Antifungals","Antiparasitics",
    "Cardiovascular","Antidiabetics","Antihypertensives",
    "Respiratory / Bronchodilators","Gastrointestinal",
    "Dermatology","Ophthalmology","Neurology / CNS",
    "Oncology","Immunology / Vaccines","Vitamins & Supplements",
    "Hormones & Endocrinology","Psychiatric / Psychotropic",
    "Surgical / Anaesthesia","Paediatrics","Gynaecology",
    "Medical Devices & Consumables","Herbal / Traditional","Other",
]


class SupplierView(ctk.CTkFrame):
    """Supplier Management — full-page roster + modal dialogs."""

    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller
        self._selected_supplier_id = None
        self._selected_supplier_name = ""
        self._add_dialog = None
        self._prod_dialog = None
        self._fields = {}

        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_roster()

    # ── Header ─────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_SIDEBAR, height=64, corner_radius=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)
        hdr.grid_propagate(False)

        ctk.CTkButton(hdr, text="←  Back", width=90, height=36, corner_radius=8,
            fg_color="transparent", hover_color=ACCENT_BLUE, text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica",13),
            command=lambda: self.controller and self.controller.navigate("dashboard")
        ).grid(row=0, column=0, padx=(16,0), pady=14)

        tf = ctk.CTkFrame(hdr, fg_color="transparent")
        tf.grid(row=0, column=1, padx=20, sticky="w")
        ctk.CTkLabel(tf, text="🏭  Supplier Management",
            font=ctk.CTkFont("Helvetica",20,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(tf, text="Track suppliers · Medicine types · Contact details",
            font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED
        ).grid(row=1, column=0, sticky="w")

        ctk.CTkButton(hdr, text="➕  Add Supplier",
            width=160, height=38, corner_radius=10,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            font=ctk.CTkFont("Helvetica",13,"bold"),
            command=self._open_add_dialog
        ).grid(row=0, column=2, padx=(0,20), pady=13)

    # ── Full-width roster ──────────────────────────────────────────────
    def _build_roster(self):
        panel = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=16,
                             border_width=1, border_color=BORDER_CLR)
        panel.grid(row=1, column=0, sticky="nsew", padx=20, pady=16)
        panel.grid_rowconfigure(2, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        tb = ctk.CTkFrame(panel, fg_color="transparent")
        tb.grid(row=0, column=0, padx=16, pady=(14,6), sticky="ew")
        tb.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(tb, text="🏭  Supplier Roster",
            font=ctk.CTkFont("Helvetica",15,"bold"), text_color=TEXT_LIGHT
        ).grid(row=0, column=0, sticky="w")

        # Hint about clicking rows
        ctk.CTkLabel(tb, text="Click any row to manage its medicine types",
            font=ctk.CTkFont("Helvetica",10), text_color=TEXT_MUTED
        ).grid(row=0, column=1, padx=16, sticky="w")

        self._count_lbl = ctk.CTkLabel(tb, text="0 suppliers",
            font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED)
        self._count_lbl.grid(row=0, column=2, sticky="e")

        cols = [
            ("#",3),("Supplier / Company",22),("Phone",12),
            ("Wilaya",10),("Medicine Types",30),("Products",8),("Actions",8),
        ]
        hdr_r = ctk.CTkFrame(panel, fg_color=BG_HEADER, corner_radius=8)
        hdr_r.grid(row=1, column=0, padx=10, pady=(0,4), sticky="ew")
        for i,(lbl,w) in enumerate(cols):
            hdr_r.grid_columnconfigure(i, weight=w)
            ctk.CTkLabel(hdr_r, text=lbl, anchor="w",
                font=ctk.CTkFont("Helvetica",11,"bold"), text_color=TEXT_HEAD
            ).grid(row=0, column=i, padx=8, pady=8, sticky="w")

        self._rows_frame = ctk.CTkScrollableFrame(panel, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        self._rows_frame.grid(row=2, column=0, padx=10, pady=(0,12), sticky="nsew")
        self._rows_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self._rows_frame,
            text="🏭  No suppliers yet.\nClick  ➕ Add Supplier  to get started.",
            font=ctk.CTkFont("Helvetica",13), text_color=TEXT_MUTED, justify="center"
        ).grid(row=0, column=0, pady=80)

    def _add_roster_row(self, idx, sup):
        bg = BG_ODD if idx % 2 == 0 else BG_EVEN
        row = ctk.CTkFrame(self._rows_frame, fg_color=bg, corner_radius=8, height=48)
        row.grid(row=idx, column=0, padx=2, pady=2, sticky="ew")
        row.grid_propagate(False)
        for i,w in enumerate([3,22,12,10,30,8,8]):
            row.grid_columnconfigure(i, weight=w)

        def h_in(e,r=row,b=bg):
            if r.cget("fg_color") != ACCENT_BLUE: r.configure(fg_color=BG_HOVER)
        def h_out(e,r=row,b=bg):
            if r.cget("fg_color") != ACCENT_BLUE: r.configure(fg_color=b)
        row.bind("<Enter>", h_in); row.bind("<Leave>", h_out)
        row.bind("<Button-1>",
            lambda e, sid=sup["supplier_id"]: self._on_row_click(sid, sup["name"]))

        def lbl(text, col, color=TEXT_LIGHT, bold=False):
            w = ctk.CTkLabel(row, text=text, anchor="w",
                font=ctk.CTkFont("Helvetica",12,"bold" if bold else "normal"),
                text_color=color)
            w.grid(row=0, column=col, padx=8, sticky="w")
            w.bind("<Button-1>",
                lambda e, sid=sup["supplier_id"]: self._on_row_click(sid, sup["name"]))

        lbl(str(idx+1), 0, TEXT_MUTED)
        name_text = sup["name"] + (f"\n  {sup['company']}" if sup.get("company") else "")
        lbl(name_text, 1, TEXT_LIGHT, bold=True)
        lbl(sup.get("phone") or "—", 2, TEXT_MUTED)
        lbl(sup.get("wilaya") or "—", 3, TEXT_MUTED)
        types_text = sup.get("types","—")
        if len(types_text) > 42: types_text = types_text[:40]+"…"
        lbl(types_text, 4, ACCENT_TEAL)

        count = sup.get("product_count",0)
        bf = ctk.CTkFrame(row, fg_color=BG_INPUT, corner_radius=6, height=26)
        bf.grid(row=0, column=5, padx=8, pady=11, sticky="w")
        ctk.CTkLabel(bf, text=f" {count} ",
            font=ctk.CTkFont("Helvetica",11,"bold"), text_color=ACCENT_AMBER).pack(padx=2)

        ctk.CTkButton(row, text="🗑", width=32, height=28, corner_radius=6,
            fg_color="transparent", hover_color="#3a1a1a",
            text_color=ACCENT_RED, font=ctk.CTkFont("Helvetica",14),
            command=lambda sid=sup["supplier_id"], n=sup["name"]:
                self._on_delete_supplier(sid, n)
        ).grid(row=0, column=6, padx=6, pady=10)

    def _on_row_click(self, supplier_id, name):
        self._selected_supplier_id = supplier_id
        self._selected_supplier_name = name
        if self.controller:
            self.controller.on_select_supplier(supplier_id)

    def _on_delete_supplier(self, sid, name):
        ok = messagebox.askyesno("Confirm Delete",
            f"Delete supplier:\n\n  {name}\n\n"
            "All their medicine records will also be removed.\nThis cannot be undone.",
            icon="warning")
        if ok and self.controller:
            self.controller.on_delete_supplier(sid, name)

    # ── Add Supplier Modal ─────────────────────────────────────────────
    def _open_add_dialog(self):
        if self._add_dialog and self._add_dialog.winfo_exists():
            self._add_dialog.focus(); return

        dlg = ctk.CTkToplevel(self)
        dlg.title("Add New Supplier")
        dlg.geometry("500x660")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.configure(fg_color=BG_DARK)
        self._add_dialog = dlg
        self._fields = {}

        hdr = ctk.CTkFrame(dlg, fg_color=BG_SIDEBAR, height=56, corner_radius=0)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="➕  Add New Supplier",
            font=ctk.CTkFont("Helvetica",15,"bold"), text_color=TEXT_LIGHT
        ).pack(side="left", padx=20, pady=14)

        sf = ctk.CTkScrollableFrame(dlg, fg_color=BG_DARK,
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        sf.pack(fill="both", expand=True)
        sf.grid_columnconfigure(0, weight=1)

        self._form_msg = ctk.CTkLabel(sf, text="", height=28,
            font=ctk.CTkFont("Helvetica",11), text_color=ACCENT_TEAL,
            fg_color="transparent")
        self._form_msg.grid(row=0, column=0, padx=14, pady=(8,2), sticky="ew")

        r = 1
        def section(txt, row):
            ctk.CTkLabel(sf, text=txt, font=ctk.CTkFont("Helvetica",10,"bold"),
                text_color=TEXT_MUTED).grid(row=row, column=0, padx=18,
                pady=(10,2), sticky="w")

        def field(key, ph, row):
            e = ctk.CTkEntry(sf, placeholder_text=ph, height=36,
                fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
                corner_radius=8, text_color=TEXT_LIGHT,
                placeholder_text_color=TEXT_MUTED)
            e.grid(row=row, column=0, padx=14, pady=(0,4), sticky="ew")
            e.bind("<FocusIn>",  lambda ev, w=e: w.configure(border_color=BORDER_FOC))
            e.bind("<FocusOut>", lambda ev, w=e: w.configure(border_color=BORDER_CLR))
            self._fields[key] = e
            return e

        section("CONTACT PERSON", r); r+=1
        field("name",    "Full name  (required)", r); r+=1
        field("phone",   "Phone number",           r); r+=1
        field("email",   "Email address",          r); r+=1

        section("COMPANY", r); r+=1
        field("company", "Company / Lab name",     r); r+=1
        field("address", "Street address",          r); r+=1

        section("WILAYA", r); r+=1
        wm = ctk.CTkOptionMenu(sf, values=WILAYA_LIST,
            fg_color=BG_INPUT, button_color=ACCENT_BLUE,
            button_hover_color="#2563ab", dropdown_fg_color=BG_CARD,
            dropdown_hover_color=ACCENT_BLUE, text_color=TEXT_LIGHT,
            dropdown_text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica",12), height=36)
        wm.set("Blida")
        wm.grid(row=r, column=0, padx=14, pady=(0,4), sticky="ew")
        self._fields["wilaya"] = wm; r+=1

        section("NOTES  (optional)", r); r+=1
        nb = ctk.CTkTextbox(sf, height=52, fg_color=BG_INPUT,
            border_color=BORDER_CLR, border_width=1, corner_radius=8,
            text_color=TEXT_LIGHT, font=ctk.CTkFont("Helvetica",12))
        nb.grid(row=r, column=0, padx=14, pady=(0,6), sticky="ew")
        nb.bind("<FocusIn>",  lambda e: nb.configure(border_color=BORDER_FOC))
        nb.bind("<FocusOut>", lambda e: nb.configure(border_color=BORDER_CLR))
        self._notes_box = nb; r+=1

        ctk.CTkFrame(sf, height=1, fg_color=BORDER_CLR).grid(
            row=r, column=0, sticky="ew", padx=14, pady=(4,10)); r+=1

        btn_f = ctk.CTkFrame(sf, fg_color="transparent")
        btn_f.grid(row=r, column=0, padx=14, pady=(0,18), sticky="ew")
        btn_f.grid_columnconfigure(0, weight=1); btn_f.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(btn_f, text="✕  Cancel", height=40, corner_radius=10,
            fg_color=BG_INPUT, hover_color=BORDER_CLR, text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica",13),
            command=dlg.destroy
        ).grid(row=0, column=0, padx=(0,5), sticky="ew")

        ctk.CTkButton(btn_f, text="✔  Save Supplier", height=40, corner_radius=10,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            font=ctk.CTkFont("Helvetica",13,"bold"),
            command=self._on_save_supplier
        ).grid(row=0, column=1, padx=(5,0), sticky="ew")

    # ── Medicine Types Modal (opened on row click) ─────────────────────
    def _open_products_dialog(self, medicines, supplier_name):
        if self._prod_dialog and self._prod_dialog.winfo_exists():
            self._prod_dialog.focus()
            self._refresh_med_list(medicines, supplier_name)
            return

        dlg = ctk.CTkToplevel(self)
        dlg.title(f"Medicine Types — {supplier_name}")
        dlg.geometry("560x500")
        dlg.resizable(False, False)
        dlg.configure(fg_color=BG_DARK)
        self._prod_dialog = dlg

        hdr = ctk.CTkFrame(dlg, fg_color=BG_SIDEBAR, height=56, corner_radius=0)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text=f"💊  Products — {supplier_name}",
            font=ctk.CTkFont("Helvetica",14,"bold"), text_color=TEXT_LIGHT
        ).pack(side="left", padx=20, pady=14)

        body = ctk.CTkFrame(dlg, fg_color=BG_DARK)
        body.pack(fill="both", expand=True, padx=16, pady=12)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        # Add row
        add_row = ctk.CTkFrame(body, fg_color=BG_CARD, corner_radius=12)
        add_row.grid(row=0, column=0, sticky="ew", pady=(0,10))
        add_row.grid_columnconfigure(0, weight=1)
        add_row.grid_columnconfigure(1, weight=1)

        self._med_type_menu = ctk.CTkOptionMenu(add_row, values=MED_CATEGORIES,
            fg_color=BG_INPUT, button_color=ACCENT_BLUE,
            button_hover_color="#2563ab", dropdown_fg_color=BG_CARD,
            dropdown_hover_color=ACCENT_BLUE, text_color=TEXT_LIGHT,
            dropdown_text_color=TEXT_LIGHT,
            font=ctk.CTkFont("Helvetica",11), height=34)
        self._med_type_menu.set("Antibiotics")
        self._med_type_menu.grid(row=0, column=0, padx=(10,4), pady=10, sticky="ew")

        self._brand_entry = ctk.CTkEntry(add_row,
            placeholder_text="Brand names (optional)",
            fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
            corner_radius=8, height=34, text_color=TEXT_LIGHT,
            placeholder_text_color=TEXT_MUTED, font=ctk.CTkFont("Helvetica",11))
        self._brand_entry.grid(row=0, column=1, padx=(0,4), pady=10, sticky="ew")

        ctk.CTkButton(add_row, text="＋", width=36, height=34, corner_radius=8,
            fg_color=ACCENT_TEAL, hover_color="#26a066", text_color="white",
            font=ctk.CTkFont("Helvetica",15,"bold"),
            command=self._on_add_med_type
        ).grid(row=0, column=2, padx=(0,10), pady=10)

        # List
        list_card = ctk.CTkFrame(body, fg_color=BG_CARD, corner_radius=12)
        list_card.grid(row=1, column=0, sticky="nsew")
        list_card.grid_rowconfigure(0, weight=1)
        list_card.grid_columnconfigure(0, weight=1)

        self._med_list = ctk.CTkScrollableFrame(list_card, fg_color="transparent",
            scrollbar_button_color=BORDER_CLR,
            scrollbar_button_hover_color=ACCENT_BLUE)
        self._med_list.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        self._med_list.grid_columnconfigure(0, weight=1)

        self._refresh_med_list(medicines, supplier_name)

    def _refresh_med_list(self, medicines, supplier_name=""):
        for w in self._med_list.winfo_children(): w.destroy()
        if not medicines:
            ctk.CTkLabel(self._med_list,
                text="No medicine types added yet.",
                font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED
            ).grid(row=0, column=0, pady=30)
            return
        for i, med in enumerate(medicines):
            bg = BG_ODD if i%2==0 else BG_EVEN
            row = ctk.CTkFrame(self._med_list, fg_color=bg, corner_radius=8, height=38)
            row.grid(row=i, column=0, padx=2, pady=2, sticky="ew")
            row.grid_propagate(False)
            row.grid_columnconfigure(0, weight=1)
            row.grid_columnconfigure(1, weight=2)
            row.grid_columnconfigure(2, weight=0)

            ctk.CTkLabel(row, text=f"💊  {med['medicine_type']}",
                font=ctk.CTkFont("Helvetica",12,"bold"),
                text_color=ACCENT_TEAL, anchor="w"
            ).grid(row=0, column=0, padx=10, sticky="w")

            brands = med.get("brand_names","")
            if brands:
                ctk.CTkLabel(row, text=brands,
                    font=ctk.CTkFont("Helvetica",11), text_color=TEXT_MUTED, anchor="w"
                ).grid(row=0, column=1, padx=4, sticky="w")

            ctk.CTkButton(row, text="✕", width=28, height=26, corner_radius=6,
                fg_color="transparent", hover_color="#3a1a1a",
                text_color=ACCENT_RED, font=ctk.CTkFont("Helvetica",13),
                command=lambda rid=med["id"], sid=med["supplier_id"]:
                    self._confirm_delete_med(rid, sid, med["medicine_type"])
            ).grid(row=0, column=2, padx=6, pady=6)

    def _confirm_delete_med(self, row_id, supplier_id, med_type):
        ok = messagebox.askyesno("Remove Medicine Type",
            f"Remove  '{med_type}'  from this supplier?")
        if ok and self.controller:
            self.controller.on_delete_supplier_medicine(row_id, supplier_id)

    def _on_add_med_type(self):
        if not self._selected_supplier_id:
            return
        if self.controller:
            self.controller.on_add_supplier_medicine({
                "supplier_id":   self._selected_supplier_id,
                "medicine_type": self._med_type_menu.get(),
                "brand_names":   self._brand_entry.get().strip(),
            })
        self._brand_entry.delete(0,"end")

    def _on_save_supplier(self):
        if self.controller:
            self.controller.on_save_supplier(self.get_supplier_form_data())

    # ── Public API ──────────────────────────────────────────────────────
    def render_suppliers(self, suppliers):
        for w in self._rows_frame.winfo_children(): w.destroy()
        n = len(suppliers)
        self._count_lbl.configure(text=f"{n} supplier{'s' if n!=1 else ''}")
        if not suppliers:
            ctk.CTkLabel(self._rows_frame,
                text="🏭  No suppliers yet.\nClick  ➕ Add Supplier  to get started.",
                font=ctk.CTkFont("Helvetica",13), text_color=TEXT_MUTED, justify="center"
            ).grid(row=0, column=0, pady=80)
            return
        for i, sup in enumerate(suppliers):
            self._add_roster_row(i, sup)

    def render_supplier_medicines(self, medicines, supplier_name=""):
        """Called by controller after on_select_supplier — opens/refreshes the products modal."""
        if self._prod_dialog and self._prod_dialog.winfo_exists():
            self._refresh_med_list(medicines, supplier_name)
        else:
            self._open_products_dialog(medicines, supplier_name)

    def show_form_message(self, msg, success=True):
        if not hasattr(self,"_form_msg") or not self._form_msg.winfo_exists(): return
        color = ACCENT_TEAL if success else ACCENT_RED
        bg    = "#1a3a2e"   if success else "#3a1a1a"
        icon  = "✔  "       if success else "✘  "
        self._form_msg.configure(text=f"{icon}{msg}", text_color=color, fg_color=bg)
        self._form_msg.after(4000, lambda: self._form_msg.configure(text="", fg_color="transparent")
                             if self._form_msg.winfo_exists() else None)
        if success and self._add_dialog and self._add_dialog.winfo_exists():
            self._add_dialog.after(1200, self._add_dialog.destroy)

    def clear_supplier_form(self):
        for key, w in self._fields.items():
            if isinstance(w, ctk.CTkEntry): w.delete(0,"end")
            elif isinstance(w, ctk.CTkOptionMenu): w.set("Blida")
        if hasattr(self,"_notes_box"): self._notes_box.delete("1.0","end")
        if hasattr(self,"_form_msg"):  self._form_msg.configure(text="", fg_color="transparent")

    def get_supplier_form_data(self):
        f = self._fields
        return {
            "name":    f["name"].get().strip()    if "name"    in f else "",
            "phone":   f["phone"].get().strip()   if "phone"   in f else "",
            "email":   f["email"].get().strip()   if "email"   in f else "",
            "company": f["company"].get().strip() if "company" in f else "",
            "address": f["address"].get().strip() if "address" in f else "",
            "wilaya":  f["wilaya"].get()           if "wilaya"  in f else "",
            "notes":   self._notes_box.get("1.0","end").strip() if hasattr(self,"_notes_box") else "",
        }