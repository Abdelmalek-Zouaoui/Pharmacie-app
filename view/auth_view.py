"""
views/auth_view.py
------------------
Login View for Smart Pharmacy Management System (Algeria).
Pure UI layer — no logic, no SQL. All actions delegate to controller callbacks.
"""

import customtkinter as ctk
from PIL import Image
import os

# ─────────────────────────── Colour Tokens ────────────────────────────
BG_DARK     = "#1a1a2e"   # Deep navy background
BG_CARD     = "#16213e"   # Card background
BG_INPUT    = "#0f3460"   # Input field background
ACCENT_BLUE = "#1f538d"   # Primary accent
ACCENT_TEAL = "#2fa572"   # Secondary / success accent
TEXT_LIGHT  = "#e2e8f0"   # Primary text
TEXT_MUTED  = "#94a3b8"   # Muted / placeholder text
TEXT_ERROR  = "#f87171"   # Error red
BORDER_CLR  = "#334155"   # Subtle border


class LoginView(ctk.CTkFrame):
    """
    Centered login card with username, password (toggleable), and feedback labels.
    Controller wires commands after instantiation.
    """

    def __init__(self, parent, controller=None):
        super().__init__(parent, fg_color=BG_DARK, corner_radius=0)
        self.controller = controller
        self._password_visible = False

        # Make the outer frame fill the window
        self.grid(row=0, column=0, sticky="nsew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_background()
        self._build_card()

    # ──────────────────────── Background Layer ────────────────────────

    def _build_background(self):
        """Subtle decorative gradient-like overlay using nested frames."""
        # Top-left accent blob
        accent_tl = ctk.CTkFrame(self, width=300, height=300,
                                  fg_color=ACCENT_BLUE, corner_radius=150)
        accent_tl.place(x=-80, y=-80)
        accent_tl.lower()

        # Bottom-right accent blob
        accent_br = ctk.CTkFrame(self, width=250, height=250,
                                  fg_color=ACCENT_TEAL, corner_radius=125)
        accent_br.place(relx=1.0, rely=1.0, x=-100, y=-100)
        accent_br.lower()

    # ──────────────────────── Login Card ──────────────────────────────

    def _build_card(self):
        """Central glassmorphism-style login card."""
        card = ctk.CTkFrame(self, width=440, height=600,
                             fg_color=BG_CARD, corner_radius=24,
                             border_width=1, border_color=BORDER_CLR)
        card.grid(row=0, column=0)          # centered by grid weights
        card.grid_propagate(False)

        # Layout rows inside card
        for i, w in enumerate([0, 0, 1, 0, 0, 0, 0, 0, 0, 0]):
            card.grid_rowconfigure(i, weight=w, minsize=10 if w == 0 else 0)
        card.grid_columnconfigure(0, weight=1)

        row = 0

        # ── Logo / App name ──
        logo_frame = ctk.CTkFrame(card, fg_color="transparent")
        logo_frame.grid(row=row, column=0, pady=(40, 0))

        # Pharmacy cross icon (emoji fallback if icon missing)
        self._load_icon_label(logo_frame, "assets/icons/pharmacy_cross.png",
                               fallback_text="⚕", size=48,
                               text_color=ACCENT_TEAL)

        row += 1

        ctk.CTkLabel(card, text="PharmaSys Algeria",
                     font=ctk.CTkFont("Helvetica", 26, "bold"),
                     text_color=TEXT_LIGHT).grid(row=row, column=0, pady=(10, 2))
        row += 1

        ctk.CTkLabel(card, text="Secure Management Portal",
                     font=ctk.CTkFont("Helvetica", 12),
                     text_color=TEXT_MUTED).grid(row=row, column=0, pady=(0, 30))
        row += 1

        # ── Username field ──
        self._build_field_label(card, row, "Username")
        row += 1
        self.username_entry = ctk.CTkEntry(
            card, placeholder_text="Enter your username",
            height=48, corner_radius=10,
            fg_color=BG_INPUT, border_color=BORDER_CLR,
            text_color=TEXT_LIGHT, placeholder_text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica", 13)
        )
        self.username_entry.grid(row=row, column=0, padx=36, sticky="ew")
        row += 1

        # ── Password field ──
        self._build_field_label(card, row, "Password")
        row += 1

        pwd_frame = ctk.CTkFrame(card, fg_color="transparent")
        pwd_frame.grid(row=row, column=0, padx=36, sticky="ew")
        pwd_frame.grid_columnconfigure(0, weight=1)

        self.password_entry = ctk.CTkEntry(
            pwd_frame, placeholder_text="Enter your password",
            height=48, corner_radius=10, show="●",
            fg_color=BG_INPUT, border_color=BORDER_CLR,
            text_color=TEXT_LIGHT, placeholder_text_color=TEXT_MUTED,
            font=ctk.CTkFont("Helvetica", 13)
        )
        self.password_entry.grid(row=0, column=0, sticky="ew")

        # Toggle visibility button
        self.toggle_btn = ctk.CTkButton(
            pwd_frame, text="👁", width=44, height=48,
            fg_color=BG_INPUT, hover_color=ACCENT_BLUE,
            corner_radius=10, border_width=1, border_color=BORDER_CLR,
            text_color=TEXT_MUTED,
            command=self._toggle_password_visibility
        )
        self.toggle_btn.grid(row=0, column=1, padx=(6, 0))
        row += 1

        # ── Feedback label (hidden initially) ──
        self.feedback_label = ctk.CTkLabel(
            card, text="", font=ctk.CTkFont("Helvetica", 12),
            text_color=TEXT_ERROR
        )
        self.feedback_label.grid(row=row, column=0, pady=(10, 0))
        row += 1

        # ── Login button ──
        self.login_btn = ctk.CTkButton(
            card, text="Sign In",
            height=50, corner_radius=12,
            fg_color=ACCENT_BLUE, hover_color="#2563ab",
            text_color="white",
            font=ctk.CTkFont("Helvetica", 15, "bold"),
            command=self._on_login_click   # controller wires actual logic
        )
        self.login_btn.grid(row=row, column=0, padx=36, pady=(16, 0), sticky="ew")
        row += 1

        # ── Forgot password link ──
        ctk.CTkButton(
            card, text="Forgot password?",
            fg_color="transparent", hover_color=BG_DARK,
            text_color=TEXT_MUTED, font=ctk.CTkFont("Helvetica", 11),
            command=lambda: None   # placeholder
        ).grid(row=row, column=0, pady=(8, 30))

    # ──────────────────────── Helper Builders ─────────────────────────

    def _build_field_label(self, parent, row, text):
        ctk.CTkLabel(parent, text=text,
                     font=ctk.CTkFont("Helvetica", 12, "bold"),
                     text_color=TEXT_MUTED,
                     anchor="w").grid(row=row, column=0,
                                      padx=36, pady=(16, 4), sticky="w")

    def _load_icon_label(self, parent, path, fallback_text, size, text_color):
        """Load a CTkImage icon or fall back to an emoji label."""
        try:
            img = ctk.CTkImage(Image.open(path), size=(size, size))
            ctk.CTkLabel(parent, image=img, text="").pack()
        except Exception:
            ctk.CTkLabel(parent, text=fallback_text,
                         font=ctk.CTkFont("Helvetica", size),
                         text_color=text_color).pack()

    # ──────────────────────── UI Interactions ─────────────────────────

    def _toggle_password_visibility(self):
        """Toggle password masking — pure UI, no controller needed."""
        self._password_visible = not self._password_visible
        self.password_entry.configure(
            show="" if self._password_visible else "●"
        )
        self.toggle_btn.configure(
            text="🔒" if self._password_visible else "👁"
        )

    def _on_login_click(self):
        """Relay login action to controller if wired, otherwise no-op."""
        if self.controller and hasattr(self.controller, "on_login"):
            self.controller.on_login()

    # ──────────────────────── Public API (for Controller) ─────────────

    def get_credentials(self) -> tuple[str, str]:
        """Return (username, password) entered by the user."""
        return self.username_entry.get(), self.password_entry.get()

    def show_error(self, message: str):
        """Display a red error message below the fields."""
        self.feedback_label.configure(text=f"⚠  {message}", text_color=TEXT_ERROR)

    def show_success(self, message: str):
        """Display a green success message below the fields."""
        self.feedback_label.configure(text=f"✓  {message}", text_color=ACCENT_TEAL)

    def clear_feedback(self):
        """Clear any visible feedback message."""
        self.feedback_label.configure(text="")

    def set_loading(self, loading: bool):
        """Disable / re-enable the login button during async operations."""
        state = "disabled" if loading else "normal"
        text  = "Signing in…" if loading else "Sign In"
        self.login_btn.configure(state=state, text=text)