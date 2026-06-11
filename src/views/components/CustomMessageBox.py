import tkinter as tk
import customtkinter as ctk
from utils.theme import Theme


class CustomMessageBox:
    """
    Diálogo modal implementado como OVERLAY dentro de la ventana padre.
    Sin CTkToplevel, sin overrideredirect → cero ghost clicks garantizados.

    Uso:
        CustomMessageBox.show_success(parent, "Título", "Mensaje")
        result = CustomMessageBox.ask_yes_no(parent, "Título", "Mensaje")
    """

    def __init__(self, parent: tk.Misc, title: str, message: str,
                 icon_type: str = "info", btn_text: str = "Aceptar",
                 is_ask: bool = False):

        self._parent = parent
        self._result = False

        self._configure_styles(icon_type)

        # ── Overlay oscuro sobre toda la ventana padre ────────────────────────
        self._overlay = tk.Frame(parent, bg="#EBEBEB")
        self._overlay.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        self._overlay.attributes = lambda *a, **k: None  # no-op guard
        # Absorber cualquier click sobre el overlay (no cierra el diálogo)
        self._overlay.bind("<Button-1>", lambda e: "break")
        self._overlay.bind("<Button-2>", lambda e: "break")
        self._overlay.bind("<Button-3>", lambda e: "break")
        self._overlay.bind("<ButtonRelease-1>", lambda e: "break")

        # ── Tarjeta del diálogo centrada ──────────────────────────────────────
        self._card = ctk.CTkFrame(
            parent,
            fg_color="#FFFFFF",
            border_width=2.5,
            border_color="#5936AA",
            corner_radius=12,
            width=284,
            height=184
        )
        self._card.place(relx=0.5, rely=0.5, anchor="center")
        self._card.pack_propagate(False)

        # Elevar la tarjeta sobre el overlay
        self._card.lift()

        self._build_ui(title, message, btn_text, is_ask)

    # ── Estilos ───────────────────────────────────────────────────────────────

    def _configure_styles(self, icon_type):
        styles = {
            "success": ("#EAF8F1", "#10A36E", "✓", 22),
            "error":   ("#FEE2E2", "#EF4444", "✕", 20),
            "warning": ("#FEF3C7", "#F59E0B", "!", 22),
            "info":    ("#DBEAFE", "#3B82F6", "ℹ", 22),
            "ask":     ("#DBEAFE", "#3B82F6", "ℹ", 22),
        }
        self.bg_color, self.fg_color, self.icon_char, self.icon_size = styles.get(
            icon_type, styles["info"]
        )

    def _darken_color(self, hex_color):
        try:
            h = hex_color.lstrip('#')
            rgb = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
            dark = tuple(int(max(0, c * 0.8)) for c in rgb)
            return '#%02x%02x%02x' % dark
        except Exception:
            return hex_color

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self, title, message, btn_text, is_ask):
        # Icono
        icon_frame = ctk.CTkFrame(
            self._card, fg_color=self.bg_color,
            width=44, height=44, corner_radius=22
        )
        icon_frame.pack(pady=(14, 6))
        icon_frame.pack_propagate(False)
        ctk.CTkLabel(
            icon_frame, text=self.icon_char,
            font=ctk.CTkFont(family="Arial", size=self.icon_size, weight="bold"),
            text_color=self.fg_color
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Título
        ctk.CTkLabel(
            self._card, text=title,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
            text_color="#1E1E1E"
        ).pack(pady=(0, 2))

        # Mensaje
        ctk.CTkLabel(
            self._card, text=message,
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=12),
            text_color="#1E1E1E",
            wraplength=250, justify="center"
        ).pack(pady=(0, 10))

        # Botones
        btn_frame = ctk.CTkFrame(self._card, fg_color="transparent")
        btn_frame.pack(pady=(0, 12))

        if is_ask:
            ctk.CTkButton(
                btn_frame, text="Cancelar",
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=12),
                fg_color="#E6E7E8", hover_color="#989A9C", text_color="#374151",
                corner_radius=6, width=90, height=32,
                command=self._cancel
            ).pack(side="left", padx=5)

            ctk.CTkButton(
                btn_frame, text="Sí",
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=12),
                fg_color=self.fg_color,
                hover_color=self._darken_color(self.fg_color),
                text_color="#FFFFFF",
                corner_radius=6, width=90, height=32,
                command=self._ok
            ).pack(side="left", padx=5)
        else:
            ctk.CTkButton(
                btn_frame, text=btn_text,
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
                fg_color=self.fg_color,
                hover_color=self._darken_color(self.fg_color),
                text_color="#FFFFFF",
                corner_radius=6, width=120, height=34,
                command=self._ok
            ).pack()

    # ── Acciones ──────────────────────────────────────────────────────────────

    def _ok(self):
        self._result = True
        self._destroy()

    def _cancel(self):
        self._result = False
        self._destroy()

    def _destroy(self):
        try:
            self._card.place_forget()
        except Exception as e:
            pass
        try:
            self._parent.after(300, self._final_destroy)
        except Exception:
            self._final_destroy()

    def _final_destroy(self):
        try:
            self._card.destroy()
        except Exception:
            pass
        try:
            self._overlay.destroy()
        except Exception:
            pass

    def wait(self):
        """Bloquea el event loop hasta que el usuario cierre el diálogo."""
        self._parent.wait_window(self._card)

    # ── API pública (factory methods) ─────────────────────────────────────────

    @classmethod
    def show_success(cls, parent, title, message):
        box = cls(parent, title, message, icon_type="success")
        box.wait()

    @classmethod
    def show_error(cls, parent, title, message):
        box = cls(parent, title, message, icon_type="error")
        box.wait()

    @classmethod
    def show_warning(cls, parent, title, message):
        box = cls(parent, title, message, icon_type="warning")
        box.wait()

    @classmethod
    def show_info(cls, parent, title, message):
        box = cls(parent, title, message, icon_type="info")
        box.wait()

    @classmethod
    def ask_yes_no(cls, parent, title, message) -> bool:
        box = cls(parent, title, message, icon_type="ask", is_ask=True)
        box.wait()
        return box._result
