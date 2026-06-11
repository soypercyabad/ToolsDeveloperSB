import tkinter as tk
import customtkinter as ctk
from PIL import Image
from utils.theme import Theme
from utils.path import PathHelper


class AdminAuthView:
    """
    Diálogo modal de seguridad implementado como OVERLAY dentro de la ventana padre.
    Se utiliza para solicitar la contraseña de administrador.
    """

    def __init__(self, parent: tk.Misc, title: str, message: str):
        self._parent = parent
        self._password = None

        # ── Overlay oscuro sobre toda la ventana padre ────────────────────────
        self._overlay = tk.Frame(parent, bg="#EBEBEB")
        self._overlay.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        
        # Interceptar clicks en el overlay (no cierra el diálogo para obligar a interactuar)
        self._overlay.bind("<Button-1>", lambda e: "break")
        self._overlay.bind("<Button-2>", lambda e: "break")
        self._overlay.bind("<Button-3>", lambda e: "break")
        self._overlay.bind("<ButtonRelease-1>", lambda e: "break")

        # ── Tarjeta del diálogo centrada ──────────────────────────────────────
        self._card = ctk.CTkFrame(
            parent,
            fg_color="#FFFFFF",
            border_width=2.5,
            border_color="#5936AA", # Color del tema
            corner_radius=12,
            width=320,
            height=260
        )
        self._card.place(relx=0.5, rely=0.5, anchor="center")
        self._card.pack_propagate(False)

        # Elevar la tarjeta sobre el overlay
        self._card.lift()
        
        # ── Bloqueo modal estricto ────────────────────────────────────────────
        self._card.grab_set()

        self._build_ui(title, message)

    def _build_ui(self, title, message):
        # ── Ícono del candado (Seguridad) ──────────────────────────────────
        icon_container = ctk.CTkFrame(self._card, fg_color="#F3E8FF", corner_radius=25, width=50, height=50)
        icon_container.pack(pady=(20, 10))
        icon_container.pack_propagate(False)
        
        try:
            # Puedes usar tu propia imagen de seguridad si existe, o usar un símbolo
            icon_label = ctk.CTkLabel(
                icon_container, 
                text="🔒", 
                font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
                text_color="#5936AA"
            )
            icon_label.place(relx=0.5, rely=0.5, anchor="center")
        except Exception:
            pass

        # ── Título ───────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self._card,
            text=title,
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=18, weight="bold"),
            text_color="#1F2937"
        ).pack(pady=(0, 5))

        # ── Mensaje ──────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self._card,
            text=message,
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=13),
            text_color="#4B5563",
            wraplength=280,
            justify="center"
        ).pack(pady=(0, 5))

        # ── Input de Contraseña ──────────────────────────────────────────────
        self.pwd_entry = ctk.CTkEntry(
            self._card,
            show="*",
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=14),
            fg_color="#F9FAFB",
            border_color=Theme.INPUT_BORDER,
            text_color="#1F2937",
            height=36,
            placeholder_text="Contraseña",
            justify="center"
        )
        self.pwd_entry.pack(fill="x", padx=30, pady=(0, 20))
        self.pwd_entry.bind("<Return>", lambda e: self._on_accept())
        self.pwd_entry.bind("<Escape>", lambda e: self._on_cancel())
        self.pwd_entry.focus_set()

        # ── Botones ──────────────────────────────────────────────────────────
        btn_frame = ctk.CTkFrame(self._card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=30, pady=(0, 20))
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame,
            text="Cancelar",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            fg_color="#E6E7E8", hover_color="#989A9C", text_color="#374151",
            height=32,
            corner_radius=6,
            command=self._on_cancel
        ).grid(row=0, column=0, padx=(0, 5), sticky="ew")

        ctk.CTkButton(
            btn_frame,
            text="Ingresar",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            fg_color="#5936AA",
            text_color="#FFFFFF",
            hover_color="#442687",
            height=32,
            corner_radius=6,
            command=self._on_accept
        ).grid(row=0, column=1, padx=(5, 0), sticky="ew")


    # ── Manejo de Eventos y Ciclo de Vida ─────────────────────────────────────

    def _on_accept(self):
        self._password = self.pwd_entry.get()
        self._close()

    def _on_cancel(self):
        self._password = None
        self._close()

    def _close(self):
        try:
            self._card.grab_release()
            self._card.place_forget()
        except Exception:
            pass
            
        try:
            self._parent.after(300, self._final_destroy)
        except Exception:
            self._final_destroy()
        
        if hasattr(self._parent, "focus_set"):
            try:
                self._parent.focus_set()
            except Exception:
                pass
                
        # Detener el loop de espera local
        try:
            self._parent.quit()
        except Exception:
            pass

    def _final_destroy(self):
        try:
            self._card.destroy()
        except Exception:
            pass
        try:
            self._overlay.destroy()
        except Exception:
            pass

    @classmethod
    def ask_password(cls, parent: tk.Misc, title: str = "Seguridad", message: str = "Ingresa la Contraseña de Administrador:") -> str:
        """
        Bloquea la UI hasta que el usuario ingrese la contraseña o cancele.
        Devuelve el string ingresado o None si se canceló.
        """
        dialog = cls(parent, title, message)
        parent.update()
        parent.mainloop() # Bucle local hasta llamar a _close()
        return dialog._password
