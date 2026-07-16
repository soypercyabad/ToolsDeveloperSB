import tkinter as tk
import customtkinter as ctk
from PIL import Image
from queue import Queue
from utils.theme import Theme
from utils.validateVersion import ValidateVersion
from utils.path import PathHelper


class MainView(ctk.CTkFrame):
    """Vista principal del menú con diseño moderno basado en CustomTkinter."""


    # Paleta de colores


    def __init__(self, parent, controller):
        super().__init__(parent, fg_color=Theme.BG_MAIN, corner_radius=0)
        self.controller = controller
        self.controller.set_parent(parent)
        self._ctk_images = []          # Evitar garbage collection de CTkImage
        self.update_queue = Queue()
        self.current_version = ValidateVersion.get_app_version()
        self.validator = ValidateVersion(version=self.current_version, view=self)
        self.loading_active = False

        self._build_ui()
        self.create_loading_screen()

    def _prompt_admin_password(self, event=None):
        from config import Config
        from views.components.AdminAuthView import AdminAuthView
        
        pwd = AdminAuthView.ask_password(
            self.winfo_toplevel(),
            title="Seguridad",
            message="Contraseña de Chamán:"
        )
        
        if pwd == Config.ADMIN_PWD:
            self._open_server_manager()
        elif pwd is not None:
            from views.components.ToastNotification import ToastNotification
            ToastNotification.show_error("Acceso Denegado", "Contraseña incorrecta.")

    def _open_server_manager(self, event=None):
        from views.ServerManagerView import ServerManagerView
        ServerManagerView(self.winfo_toplevel())

    # ─────────────────────────────────────────────────────────────────────────
    # Layout principal
    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Título ────────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self,
            text="Tools Developer SB",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=26, weight="bold"),
            text_color=Theme.FG_TITLE,
        ).grid(row=0, column=0, pady=(18, 8))

        # ── Scrollable frame para la parrilla ────────────────────────────────
        scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=Theme.BG_MAIN,
            scrollbar_button_color="#C2C2C2",
            scrollbar_button_hover_color="#A0A0A0",
        )
        scroll.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 6))

        # 3 columnas con peso uniforme
        for c in range(3):
            scroll.grid_columnconfigure(c, weight=1)

        menu_options = [
            ("Detalle\nConsultora",       self.controller.open_InfoConsultans,    "ConsultoraInfo.png"),
            ("Bajar\nCampaña",            self.controller.open_campaign,          "Consultora.png"),
            ("Restore\nde Paises",        self.controller.open_restore,           "BaseData.png"),
            #("Programa\nNuevas",         self.controller.open_new_consultants,   "regalo.png"),
            # ("Multi\nPedido",           self.controller.open_multi_order,       "multipedio.png"),
            ("Origen\nPedido",            self.controller.open_origen_pedido,     "origenpedido.png"),
            ("DevOps",                    self.controller.open_devops,            "devops.png"),
            ("AWS\nSecrets",              self.controller.open_aws_secrets,       "BaseData.png"),
            ("Log\nReserva",              self.controller.open_log_reserva,       "logreserva.png"),
            ("Upselling\nOft. Final",     self.controller.oferta_final,           "upselling.png"),
            ("Contratos\nsin firma",      self.controller.open_contratos,         "contrato.png"),
            ("Clonar\nUsuario",           self.controller.open_clone_user,        "cloneuser.png"),
            ("Admin\nPermisos",           self.controller.open_admin_permisos,    "permisoadmin.png"),
        ]

        for idx, (label, cmd, img_file) in enumerate(menu_options):
            ctk_img = self._load_ctk_image(img_file, size=36)
            card = self._make_card(scroll, label, ctk_img, cmd)
            card.grid(
                row=idx // 3,
                column=idx % 3,
                padx=4,
                pady=10,
                # Sin sticky="nsew", el botón conserva su tamaño fijo (cuadrado) y se centra en su columna
            )

        # ── Footer ────────────────────────────────────────────────────────────
        footer = ctk.CTkFrame(self, fg_color=Theme.BG_MAIN, height=36, corner_radius=0)
        footer.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 10))
        footer.grid_columnconfigure(1, weight=1)

        # Contenedor izquierdo: "Novedades" + badge
        left = ctk.CTkFrame(footer, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w")

        changelog_lbl = ctk.CTkLabel(
            left,
            text="Novedades",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12, underline=True),
            text_color=Theme.FG_ACCENT,
            cursor="hand2",
        )
        changelog_lbl.pack(side="left")
        changelog_lbl.bind("<Button-1>", lambda e: self.show_changelog())
        # Badge punto magenta (mini Canvas de Tkinter puro)
        badge = tk.Canvas(left, width=8, height=8, bg=Theme.BG_MAIN, highlightthickness=0, bd=0)
        badge.pack(side="left", padx=(3, 0), pady=(1, 0))
        badge.create_oval(1, 1, 7, 7, fill=Theme.FG_BADGE, outline="")
        badge.bind("<Double-Button-1>", self._prompt_admin_password)

        # Versión derecha
        self.version_label = ctk.CTkLabel(
            footer,
            text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE
        )
        self.version_label.grid(row=0, column=2, sticky="e")

    # ─────────────────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────────────────
    def _load_ctk_image(self, filename: str, size: int) -> ctk.CTkImage | None:
        """Carga una imagen PNG como CTkImage con tamaño fijo."""
        try:
            path = PathHelper.resource_path(f"images/{filename}")
            pil = Image.open(path).convert("RGBA")
            img = ctk.CTkImage(light_image=pil, dark_image=pil, size=(size, size))
            self._ctk_images.append(img)
            return img
        except Exception as e:
            print(f"[MainView] No se pudo cargar imagen '{filename}': {e}")
            return None

    def _make_card(self, parent, text: str, icon, command):
        """Crea una tarjeta cuadrada perfecta usando CTkFrame con hover unificado."""
        CARD_SIZE = 90
        
        card = ctk.CTkFrame(
            parent,
            width=CARD_SIZE,
            height=90, # Aumentado ligeramente de 96 a 100 para evitar desborde inferior
            corner_radius=20,
            fg_color=Theme.BG_CARD,
            bg_color=Theme.BG_MAIN, # Evita esquinas cuadradas/blancas en hover sobre fondo gris
            border_width=2,
            border_color=Theme.BG_CARD
        )
        card.pack_propagate(False)
        card.grid_propagate(False)
        card.configure(cursor="hand2")
        
        icon_label = ctk.CTkLabel(card, text="", image=icon, cursor="hand2")
        icon_label.pack(pady=(8, 2)) # Ajustado de (10, 2) a (8, 2)
        
        # Split text into lines to reduce spacing between them
        lines = text.split("\n")
        labels = []
        
        if len(lines) > 1:
            lbl1 = ctk.CTkLabel(
                card,
                text=lines[0],
                font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=12),
                text_color=Theme.FG_TITLE,
                justify="center",
                cursor="hand2",
                height=0
            )
            lbl1.pack(fill="x", padx=4, pady=(2, 0))
            labels.append(lbl1)
            
            lbl2 = ctk.CTkLabel(
                card,
                text=lines[1],
                font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=12),
                text_color=Theme.FG_TITLE,
                justify="center",
                cursor="hand2",
                height=0
            )
            lbl2.pack(fill="x", padx=4, pady=(0, 0))
            labels.append(lbl2)
        else:
            lbl1 = ctk.CTkLabel(
                card,
                text=lines[0],
                font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=11),
                text_color=Theme.FG_TITLE,
                justify="center",
                cursor="hand2",
                height=0
            )
            lbl1.pack(fill="x", padx=4, pady=(8, 0))
            labels.append(lbl1)
        
        # Lógica de Hover (Fondo y Borde) y Click generalizado a tarjeta y descendientes
        def on_enter(e):
            card.configure(fg_color="#F0ECFA", border_color=Theme.FG_ACCENT)
            
        def on_leave(e):
            card.configure(fg_color=Theme.BG_CARD, border_color=Theme.BG_CARD)
            
        def on_click(e):
            command()
            # Retornar "break" detiene la propagación del evento para que no se dispare 
            # 2 o 3 veces a la vez (por ejemplo, si CustomTkinter transfiere el click del label al frame)
            return "break" 
            
        # Bind events to card, icon, and all labels (no sub-frame to avoid transparency glitches)
        widgets_to_bind = [card, icon_label] + labels
        for widget in widgets_to_bind:
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<ButtonRelease-1>", on_click)
            
        return card

    # ─────────────────────────────────────────────────────────────────────────
    # Changelog
    # ─────────────────────────────────────────────────────────────────────────
    def show_changelog(self):
        """Abre la ventana dedicada para ver novedades y actualizaciones."""
        from views.ChangelogView import ChangelogView
        ChangelogView(self)

    # ─────────────────────────────────────────────────────────────────────────
    # Overlay de carga
    # ─────────────────────────────────────────────────────────────────────────
    def create_loading_screen(self):
        self.loading_frame = ctk.CTkFrame(
            self, fg_color="#FFFFFF", corner_radius=12,
            border_width=1, border_color="#E0E0E0"
        )
        self.loading_label = ctk.CTkLabel(
            self.loading_frame,
            text="",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color="#444444",
        )
        self.loading_label.pack(padx=24, pady=16)
        self.loading_frame.place_forget()

    def show_loading(self, message: str):
        self.loading_label.configure(text=message)
        self.loading_frame.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.72, relheight=0.2)
        self.update_idletasks()
        self.loading_active = True

    def hide_loading(self):
        self.loading_frame.place_forget()
        self.update_idletasks()
        self.loading_active = False
