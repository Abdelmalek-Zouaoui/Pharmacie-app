"""view/change_password_dialog.py — Password change modal for all roles."""
import customtkinter as ctk

BG_DARK=("#F0F2F5","#242424"); BG_SIDEBAR=("#E2E8F0","#1a1a2e")
BG_CARD=("#FFFFFF","#2d2d2d"); BG_INPUT=("#F1F5F9","#1e1e2e")
ACCENT_BLUE="#1f538d"; ACCENT_TEAL="#2fa572"; ACCENT_RED="#ef4444"
TEXT_LIGHT=("#1a1a1a","#e2e8f0"); TEXT_MUTED=("#64748b","#94a3b8")
BORDER_CLR=("#D1D5DB","#374151"); BORDER_FOC="#1f538d"
SUCCESS_BG=("#d1fae5","#1a3a2e"); ERROR_BG=("#fee2e2","#3a1a1a")


def open_change_password(parent, controller, user_id: int, username: str):
    """Open a modal dialog to change the logged-in user's password."""
    dlg = ctk.CTkToplevel(parent)
    dlg.title("Change Password")
    dlg.geometry("420x420")
    dlg.minsize(420, 420)
    dlg.resizable(False, False)
    dlg.grab_set()
    dlg.configure(fg_color=BG_DARK)

    # ── Header ──────────────────────────────────────────────────────
    hdr = ctk.CTkFrame(dlg, fg_color=BG_SIDEBAR, height=56, corner_radius=0)
    hdr.pack(fill="x")
    hdr.pack_propagate(False)
    ctk.CTkLabel(hdr,
        text=f"🔑  Change Password  —  {username}",
        font=ctk.CTkFont("Helvetica", 14, "bold"),
        text_color=TEXT_LIGHT
    ).pack(side="left", padx=20, pady=14)

    # ── Body (uses grid so rows fill predictably) ────────────────────
    body = ctk.CTkFrame(dlg, fg_color=BG_DARK)
    body.pack(fill="both", expand=True, padx=24, pady=20)
    body.grid_columnconfigure(0, weight=1)
    # Row 6 = msg label (fixed), row 7 = buttons (fixed) — no expansion needed

    fields = {}
    FIELD_DEFS = [
        ("current", "Current password",          "•"),
        ("new",     "New password  (min 6 chars)","•"),
        ("confirm", "Confirm new password",       "•"),
    ]
    for i, (key, ph, show) in enumerate(FIELD_DEFS):
        label_row  = i * 2
        entry_row  = i * 2 + 1
        top_pad    = 0 if i == 0 else 10

        ctk.CTkLabel(body,
            text=ph.split("  (")[0].upper(),
            font=ctk.CTkFont("Helvetica", 10, "bold"),
            text_color=TEXT_MUTED, anchor="w"
        ).grid(row=label_row, column=0, pady=(top_pad, 2), sticky="w")

        e = ctk.CTkEntry(body,
            placeholder_text=ph, height=40, show=show,
            fg_color=BG_INPUT, border_color=BORDER_CLR, border_width=1,
            corner_radius=8, text_color=TEXT_LIGHT,
            placeholder_text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica", 13))
        e.grid(row=entry_row, column=0, sticky="ew", pady=(0, 2))
        e.bind("<FocusIn>",  lambda ev, w=e: w.configure(border_color=BORDER_FOC))
        e.bind("<FocusOut>", lambda ev, w=e: w.configure(border_color=BORDER_CLR))
        # Press Enter in last field → save
        if key == "confirm":
            e.bind("<Return>", lambda ev: _save())
        fields[key] = e

    # Feedback message label (row 6)
    msg_lbl = ctk.CTkLabel(body,
        text="", height=30,
        font=ctk.CTkFont("Helvetica", 11),
        text_color=ACCENT_TEAL,
        fg_color="transparent",
        corner_radius=6)
    msg_lbl.grid(row=6, column=0, pady=(8, 0), sticky="ew")

    # ── Action buttons (row 7) ────────────────────────────────────────
    bf = ctk.CTkFrame(body, fg_color="transparent")
    bf.grid(row=7, column=0, pady=(10, 0), sticky="ew")
    bf.grid_columnconfigure(0, weight=1)
    bf.grid_columnconfigure(1, weight=1)

    def _save():
        cur = fields["current"].get()
        new = fields["new"].get()
        cfm = fields["confirm"].get()

        if not cur or not new or not cfm:
            msg_lbl.configure(
                text="✘  All fields are required.",
                text_color=ACCENT_RED, fg_color=ERROR_BG)
            return
        if len(new) < 6:
            msg_lbl.configure(
                text="✘  New password must be at least 6 characters.",
                text_color=ACCENT_RED, fg_color=ERROR_BG)
            return
        if new != cfm:
            msg_lbl.configure(
                text="✘  Passwords do not match.",
                text_color=ACCENT_RED, fg_color=ERROR_BG)
            return

        if controller:
            ok, err = controller.on_change_password(user_id, cur, new)
            if ok:
                msg_lbl.configure(
                    text="✔  Password changed successfully!",
                    text_color=ACCENT_TEAL, fg_color=SUCCESS_BG)
                dlg.after(1500, dlg.destroy)
            else:
                msg_lbl.configure(
                    text=f"✘  {err}",
                    text_color=ACCENT_RED, fg_color=ERROR_BG)

    ctk.CTkButton(bf,
        text="✕  Cancel",
        height=44, corner_radius=10,
        fg_color=BG_INPUT, hover_color=BORDER_CLR,
        text_color=TEXT_MUTED,
        font=ctk.CTkFont("Helvetica", 13),
        command=dlg.destroy
    ).grid(row=0, column=0, padx=(0, 6), sticky="ew")

    ctk.CTkButton(bf,
        text="✔  Save Password",
        height=44, corner_radius=10,
        fg_color=ACCENT_TEAL, hover_color="#26a066",
        text_color="white",
        font=ctk.CTkFont("Helvetica", 13, "bold"),
        command=_save
    ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

    # Auto-focus first field
    dlg.after(100, lambda: fields["current"].focus() if fields["current"].winfo_exists() else None)