from __future__ import annotations

import logging
import threading

import customtkinter as ctk

logger = logging.getLogger(__name__)

from controllers.AwsSecretsController import AwsSecretsController
from models.AwsSecretsModel import AwsSecretsAuthorizationError, AwsSecretsError
from utils.helpers import Helpers
from utils.theme import Theme
from utils.validateVersion import ValidateVersion
from views.components.ToastNotification import ToastNotification
from PIL import Image
from utils.path import PathHelper


class AwsSecretsView(ctk.CTkToplevel):
    """Vista principal de AWS Secrets Manager. Diseño fiel al Figma."""

    def __init__(self, controller: AwsSecretsController):
        super().__init__()
        self.controller = controller

        self.current_version = ValidateVersion.get_app_version()
        self.aws_validated = False
        self.selected_domain = ""
        self.current_secret_id = ""
        self.current_secret_is_json = False
        self.original_secret_normalized = ""
        self.is_edit_mode = False
        self._editor_state = "disabled"
        self._editor_events_suspended = False
        self._secret_button_by_id: dict = {}
        self._selected_secret_button = None
        self._ctk_images: list = []

        Theme.load_custom_fonts()
        self.title("AWS Secrets")
        self.geometry("1160x760")
        self.minsize(1000, 680)
        self.resizable(True, True)
        self.configure(fg_color=Theme.BG_MAIN)
        Helpers.set_window_icon(self)

        self._load_icons()
        self._build_ui()
        self.after(100, lambda: Helpers.center_window(self))

    # ══════════════════════════════════════════════════════════════════════════
    #  Icons
    # ══════════════════════════════════════════════════════════════════════════

    def _load_icons(self):
        specs = [
            ("_copy_icon",   "images/icon/copy-white.png", (18, 18)),
            ("_save_icon",   "images/icon/save.png",        (18, 18)),
            ("_edit_icon",   "images/icon/edit-white.png",  (18, 18)),
            ("_server_icon", "images/icon/server.png",      (16, 16)),
        ]
        for attr, path, size in specs:
            try:
                pil = Image.open(PathHelper.resource_path(path))
                img = ctk.CTkImage(light_image=pil, dark_image=pil, size=size)
                setattr(self, attr, img)
                self._ctk_images.append(img)
            except Exception:
                setattr(self, attr, None)

    # ══════════════════════════════════════════════════════════════════════════
    #  Root layout
    # ══════════════════════════════════════════════════════════════════════════

    def _build_ui(self):
        # row 0 = header (fixed height)
        # row 1 = top cards (auto height)
        # row 2 = body panels (expands)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=0)
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_top_cards()
        self._build_body()

    # ══════════════════════════════════════════════════════════════════════════
    #  Header
    # ══════════════════════════════════════════════════════════════════════════

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.grid(row=0, column=0, sticky="ew", pady=(10, 0))
        header.grid_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"AWS Secrets",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF",
        ).pack(side="left", padx=24, pady=(10, 4))

        # ── Texto simple (no conectado) ──
        self.region_label = ctk.CTkLabel(
            header, text="Región AWS pendiente de validar",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=11),
            text_color="#DDD0F8",
        )
        self.region_label.pack(side="right", padx=24, pady=(10, 4))

        # ── Chip con círculo blanco (conectado) ──
        self.region_chip = ctk.CTkFrame(header, fg_color=Theme.WHITE, corner_radius=13, height=26)
        # Oculto inicialmente por defecto

        # Contenedor interno del chip para centrado de sus elementos
        chip_content = ctk.CTkFrame(self.region_chip, fg_color="transparent")
        chip_content.pack(expand=True, fill="both", padx=10)

        if self._server_icon:
            self._chip_icon = ctk.CTkLabel(chip_content, text="", image=self._server_icon, width=16)
            self._chip_icon.pack(side="left", padx=(0, 4))

        self._region_text = ctk.CTkLabel(
            chip_content, text="",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=11),
            text_color="#000000", fg_color="transparent"
        )
        self._region_text.pack(side="left")

    # ══════════════════════════════════════════════════════════════════════════
    #  Top cards (Credenciales | Selección de proyecto)
    # ══════════════════════════════════════════════════════════════════════════

    def _build_top_cards(self):
        """Dos cards lado a lado con ancho fijo en la de credenciales y dinámico en proyectos."""
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", padx=18, pady=(16, 10))
        row.grid_columnconfigure(0, minsize=640, weight=0)
        row.grid_columnconfigure(1, weight=1)
        # Sin weight en la fila → altura = máximo natural de ambas cards

        self._build_cred_card(row)
        self._build_project_card(row)

    # ── Card Credenciales ─────────────────────────────────────────────────────

    def _build_cred_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=Theme.BG_CARD, corner_radius=12,
                            border_width=1, border_color="#E4E4E4")
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        card.grid_columnconfigure(0, weight=1)
        self.credentials_card = card

        # Título
        ctk.CTkLabel(
            card, text="Credenciales AWS",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color=Theme.TEXT, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 8))

        # ── Formulario (estado desconectado) ──────────────────────────────────
        self.cred_form = ctk.CTkFrame(card, fg_color="transparent")
        self.cred_form.grid(row=1, column=0, sticky="ew", padx=2)
        self.cred_form.grid_columnconfigure(0, weight=1)
        self.cred_form.grid_columnconfigure(1, weight=1)
        self.cred_form.grid_columnconfigure(2, weight=0)

        self.access_entry = self._make_entry(
            self.cred_form, "Access Key", "Ingresa tu Access Key",
            row=0, col=0, padx=(18, 6)
        )
        self.secret_entry = self._make_entry(
            self.cred_form, "Secret Key", "Ingresa tu Secret Key",
            row=0, col=1, padx=(6, 6), show="*"
        )
        self.validate_button = ctk.CTkButton(
            self.cred_form, text="Validar Acceso",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=38, width=138,
            command=self._validate_credentials,
        )
        self.validate_button.grid(row=0, column=2, padx=(6, 18), pady=(22, 8), sticky="s")

        # ── Estado conectado ──────────────────────────────────────────────────
        self.connected_box = ctk.CTkFrame(
            card, fg_color="#F0FDF4", corner_radius=8,
            border_width=1, border_color="#BBF7D0",
        )
        self.connected_box.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 6))
        self.connected_box.grid_columnconfigure(0, weight=1)

        self.connected_title = ctk.CTkLabel(
            self.connected_box, text="Conectado a AWS Secrets Manager",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            text_color="#15803D", anchor="w",
        )
        self.connected_title.grid(row=0, column=0, sticky="w", padx=12, pady=(10, 2))

        self.connected_detail = ctk.CTkLabel(
            self.connected_box, text="",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=11),
            text_color="#166534", anchor="w",
        )
        self.connected_detail.grid(row=1, column=0, sticky="w", padx=12, pady=(0, 10))

        ctk.CTkButton(
            self.connected_box, text="Cambiar credenciales",
            width=148, height=30, corner_radius=6,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=11),
            fg_color="#DCEFE2", hover_color="#CFE6D7", text_color="#166534",
            command=self._change_credentials,
        ).grid(row=0, column=1, rowspan=2, padx=(6, 12), pady=10, sticky="e")

        self.connected_box.grid_remove()   # oculto por defecto

        # ── Label de estado (único para ambos estados) ────────────────────────
        self.cred_status = ctk.CTkLabel(
            card,
            text="Valida las credenciales para habilitar la consulta de secretos.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=11),
            text_color="#6B7280", anchor="w",
        )
        self.cred_status.grid(row=2, column=0, sticky="w", padx=18, pady=(0, 14))

    # ── Card Proyecto / Entorno ───────────────────────────────────────────────

    def _build_project_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=Theme.BG_CARD, corner_radius=12,
                            border_width=1, border_color="#E4E4E4")
        card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card, text="Selecciona el proyecto",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color=Theme.TEXT, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 8))

        # Botones de dominio
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.grid(row=1, column=0, sticky="ew", padx=18)
        btn_row.grid_columnconfigure(0, weight=1)
        btn_row.grid_columnconfigure(1, weight=1)

        self.domain_buttons: dict = {}
        for idx, domain in enumerate(self.controller.get_domains()):
            btn = ctk.CTkButton(
                btn_row, text=domain, height=34, corner_radius=8,
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
                fg_color="#DDDDDD", hover_color="#CFCFCF", text_color="#999999",
                state="disabled",
                command=lambda v=domain: self._select_domain(v),
            )
            btn.grid(row=0, column=idx, sticky="ew",
                     padx=(0, 4) if idx == 0 else (4, 0))
            self.domain_buttons[domain] = btn

        ctk.CTkLabel(
            card, text="Lista de entorno",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            text_color=Theme.TEXT, anchor="w",
        ).grid(row=2, column=0, sticky="w", padx=18, pady=(12, 4))

        self.env_container = ctk.CTkFrame(card, fg_color="transparent")
        self.env_container.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 6))
        self.env_buttons = {}
        self.current_env = "-"
        self._update_env_selector(["-"], state="disabled")

        self.selection_status = ctk.CTkLabel(
            card, text="Sin conexión AWS validada.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=11),
            text_color="#6B7280", anchor="w",
        )
        self.selection_status.grid(row=4, column=0, sticky="w", padx=18, pady=(0, 14))

    # ══════════════════════════════════════════════════════════════════════════
    #  Body  (Secretos Disponibles | Información del secreto)
    # ══════════════════════════════════════════════════════════════════════════

    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 16))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, minsize=480, weight=0)   # Ancho fijo para la lista de secretos
        body.grid_columnconfigure(1, weight=1)   # Detalle dinámico que se expande

        self._build_list_panel(body)
        self._build_detail_panel(body)

    # ── Panel izquierdo: lista de secretos ────────────────────────────────────

    def _build_list_panel(self, parent):
        panel = ctk.CTkFrame(parent, fg_color=Theme.BG_CARD, corner_radius=12,
                             border_width=1, border_color="#E4E4E4")
        panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        panel.grid_rowconfigure(2, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel, text="Secretos Disponibles",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color=Theme.TEXT, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 4))

        self.list_info_label = ctk.CTkLabel(
            panel, text="Selecciona proyecto y entorno para listar secretos.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=11),
            text_color="#6B7280", anchor="w",
        )
        self.list_info_label.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 6))

        self.secret_list_frame = ctk.CTkScrollableFrame(
            panel, fg_color="#F6F6F6", corner_radius=8,
            scrollbar_button_color="#C4C4C4",
            scrollbar_button_hover_color="#AAAAAA",
        )
        self.secret_list_frame.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
        self.secret_list_frame.grid_columnconfigure(0, weight=1)

    # ── Panel derecho: detalle del secreto ────────────────────────────────────

    def _build_detail_panel(self, parent):
        panel = ctk.CTkFrame(parent, fg_color=Theme.BG_CARD, corner_radius=12,
                             border_width=1, border_color="#E4E4E4")
        panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        panel.grid_rowconfigure(3, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        # Título fijo
        ctk.CTkLabel(
            panel, text="Información del secreto",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color=Theme.TEXT, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 4))

        # Subtítulo / SecretId activo
        self.secret_title_label = ctk.CTkLabel(
            panel,
            text="Selecciona un SecretId en el panel izquierdo para consultar y visualizar aquí el contenido del secreto.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#6B7280", anchor="w", justify="left", wraplength=900,
        )
        self.secret_title_label.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 6))

        # Fila acciones: [mensaje estado] [botones]
        action = ctk.CTkFrame(panel, fg_color="transparent")
        action.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 6))
        action.grid_columnconfigure(0, weight=1)

        self.editor_status_label = ctk.CTkLabel(
            action, text="",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#6B7280", anchor="w",
        )
        self.editor_status_label.grid(row=0, column=0, sticky="w")

        btns = ctk.CTkFrame(action, fg_color="transparent")
        btns.grid(row=0, column=1, sticky="e")

        # Copy — siempre azul
        self.copy_button = ctk.CTkButton(
            btns, text="", image=self._copy_icon,
            width=36, height=36, corner_radius=8,
            fg_color=Theme.BLUE_BTN, hover_color=Theme.BLUE_BTN_HOVER,
            command=self._copy_secret_content,
        )
        self.copy_button.pack(side="left", padx=(0, 6))

        # Edit — teal (morado cuando modo edición activo)
        self.edit_button = ctk.CTkButton(
            btns, text="", image=self._edit_icon,
            width=36, height=36, corner_radius=8,
            fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER,
            command=self._toggle_edit_mode,
        )
        self.edit_button.pack(side="left", padx=(0, 6))

        # Save — gris hasta que haya cambios válidos → verde
        self.update_button = ctk.CTkButton(
            btns, text="", image=self._save_icon,
            width=36, height=36, corner_radius=8,
            fg_color="#CCCCCC", hover_color="#BBBBBB",
            state="disabled", command=self._update_secret,
        )
        self.update_button.pack(side="left")

        # Editor de texto
        self.editor_text = ctk.CTkTextbox(
            panel,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            fg_color="#FBFBFB", text_color=Theme.TEXT,
            border_width=1, border_color="#E4E4E4",
            corner_radius=8, wrap="none", activate_scrollbars=True,
        )
        self.editor_text.grid(row=3, column=0, sticky="nsew", padx=18, pady=(0, 6))
        self.editor_text._textbox.bind("<KeyRelease>", self._on_editor_change)
        self._set_editor_state("disabled")

        # Footer: [* mensaje] [Versión]
        footer = ctk.CTkFrame(panel, fg_color="transparent")
        footer.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 12))
        footer.grid_columnconfigure(0, weight=1)

        self.footer_label = ctk.CTkLabel(
            footer, text="*Sin cambios por guardar",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=11),
            text_color="#6B7280", anchor="w",
        )
        self.footer_label.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            footer, text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=11),
            text_color="#6B7280",
        ).grid(row=0, column=1, sticky="e")

    # ══════════════════════════════════════════════════════════════════════════
    #  Helpers de construcción
    # ══════════════════════════════════════════════════════════════════════════

    def _make_entry(self, parent, label: str, placeholder: str,
                    row: int, col: int, padx, show=None) -> ctk.CTkEntry:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=col, sticky="ew", padx=padx, pady=(8, 10))
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            frame, text=label,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            text_color=Theme.TEXT, anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        entry = ctk.CTkEntry(
            frame, height=38, width=181,
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER,
            corner_radius=8, placeholder_text=placeholder,
            placeholder_text_color="#AAAAAA",
            text_color=Theme.TEXT,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            show=show,
        )
        entry.grid(row=1, column=0, sticky="ew")
        return entry

    # ══════════════════════════════════════════════════════════════════════════
    #  Helpers de estado UI
    # ══════════════════════════════════════════════════════════════════════════

    def _set_footer(self, text: str, color: str = "#6B7280"):
        """Actualiza el texto `*` del footer del panel derecho."""
        self.footer_label.configure(text=text, text_color=color)

    def _set_editor_status(self, text: str, color: str = "#6B7280"):
        self.editor_status_label.configure(text=text, text_color=color)

    def _save_btn_enable(self):
        self.update_button.configure(
            state="normal", fg_color=Theme.GREEN_BTN, hover_color=Theme.GREEN_BTN_HOVER,
        )

    def _save_btn_disable(self):
        self.update_button.configure(
            state="disabled", fg_color="#CCCCCC", hover_color="#BBBBBB",
        )

    def _edit_btn_active(self, active: bool):
        if active:
            self.edit_button.configure(fg_color=Theme.FG_ACCENT, hover_color="#4F2E95")
        else:
            self.edit_button.configure(fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER)

    def _set_editor_state(self, state: str):
        self._editor_state = state
        self.editor_text.configure(state=state)

    def _put_editor_text(self, content: str):
        saved = self._editor_state
        self._editor_events_suspended = True
        self._set_editor_state("normal")
        self.editor_text.delete("1.0", "end")
        if content:
            self.editor_text.insert("1.0", content)
        self._set_editor_state(saved)
        self._editor_events_suspended = False

    def _get_editor_text(self) -> str:
        return self.editor_text.get("1.0", "end-1c").strip()

    def _update_env_selector(self, envs: list[str], state: str = "normal"):
        for widget in self.env_container.winfo_children():
            widget.destroy()
        self.env_buttons.clear()

        num_envs = len(envs)
        for idx in range(num_envs):
            self.env_container.grid_columnconfigure(idx, weight=1)

        for idx, env in enumerate(envs):
            is_placeholder = env == "-"
            btn_state = "disabled" if state == "disabled" or is_placeholder else "normal"
            is_active = (env == self.current_env) and not is_placeholder

            btn = ctk.CTkButton(
                self.env_container, text=env, height=30, corner_radius=8,
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=12),
                fg_color=Theme.FG_ACCENT if is_active else "#E4E4E4",
                hover_color="#4F2E95" if is_active else "#D8D8D8",
                text_color="#FFFFFF" if is_active else Theme.TEXT,
                state=btn_state,
                command=lambda v=env: self._on_env_click(v)
            )
            btn.grid(row=0, column=idx, sticky="ew", padx=(0, 4) if idx < num_envs - 1 else (0, 0))
            self.env_buttons[env] = btn

    def _sync_env_colors(self):
        for val, btn in self.env_buttons.items():
            if val == self.current_env and val != "-":
                btn.configure(
                    fg_color=Theme.FG_ACCENT,
                    hover_color="#4F2E95",
                    text_color="#FFFFFF"
                )
            else:
                btn.configure(
                    fg_color="#E4E4E4",
                    hover_color="#D8D8D8",
                    text_color=Theme.TEXT
                )

    # ══════════════════════════════════════════════════════════════════════════
    #  Validación de credenciales
    # ══════════════════════════════════════════════════════════════════════════

    def _validate_credentials(self):
        access = self.access_entry.get().strip()
        secret = self.secret_entry.get().strip()
        if not access or not secret:
            ToastNotification.show_warning("Campos requeridos", "Ingresa Access Key y Secret Key.")
            return
        self.validate_button.configure(text="Validando...", state="disabled")
        self._set_footer("*Validando credenciales AWS...", "#6B7280")
        threading.Thread(
            target=self._bg_validate, args=(access, secret), daemon=True,
        ).start()

    def _bg_validate(self, access: str, secret: str):
        try:
            result = self.controller.validate_credentials(access, secret)
            self.after(0, self._on_validate_ok, result)
        except Exception as exc:
            self.after(0, self._on_validate_fail, exc)

    def _on_validate_ok(self, result: dict):
        self.aws_validated = True
        region = result["region"]

        # Chip en header
        self.region_label.pack_forget()
        self._region_text.configure(text=region)
        self.region_chip.configure(width=len(region) * 7 + 48)
        self.region_chip.pack(side="right", padx=24, pady=(11, 11))

        # Mostrar estado conectado
        access = self.access_entry.get().strip()
        masked = access[:4] + "*" * max(len(access) - 4, 0)
        self.connected_detail.configure(
            text=f"Conectado a {region} con Access Key {masked}."
        )
        self.cred_form.grid_remove()
        self.connected_box.grid()
        self.cred_status.configure(
            text="Acceso autorizado. | Conexión AWS activa.", text_color="#15803D",
        )
        self.validate_button.configure(text="Validar Acceso", state="normal")

        # Habilitar botones de dominio
        for btn in self.domain_buttons.values():
            btn.configure(state="normal")

        self.selection_status.configure(
            text="Selecciona el proyecto y el entorno.", text_color="#15803D",
        )
        self._set_footer("*Credenciales válidas. Selecciona proyecto y entorno.", "#15803D")

        ToastNotification.show_success("AWS validado", "Credenciales autorizadas correctamente.")
        self._select_domain(self.controller.get_domains()[0])

    def _on_validate_fail(self, exc: Exception):
        self.aws_validated = False
        self.validate_button.configure(text="Validar Acceso", state="normal")
        self.region_chip.pack_forget()
        self.region_label.configure(text="Región AWS pendiente de validar")
        self.region_label.pack(side="right", padx=24, pady=(10, 4))
        self.cred_status.configure(
            text="No se pudo validar el acceso a AWS.", text_color="#B91C1C",
        )
        self.selection_status.configure(text="Sin conexión AWS validada.", text_color="#6B7280")
        self._disable_domains()
        self._clear_list()
        self._reset_detail()

        if isinstance(exc, AwsSecretsAuthorizationError):
            msg = "Credenciales sin acceso autorizado."
        elif isinstance(exc, AwsSecretsError):
            msg = str(exc)
        else:
            msg = "Error al conectar con AWS Secrets Manager."

        self._set_footer(f"*Error de acceso: {msg}", "#B91C1C")
        ToastNotification.show_error("Acceso denegado", msg)

    def _change_credentials(self):
        self.aws_validated = False
        self.selected_domain = ""
        self.connected_box.grid_remove()
        self.cred_form.grid()
        self.cred_status.configure(
            text="Ingresa nuevas credenciales y vuelve a validar.",
            text_color="#6B7280",
        )
        self.region_chip.pack_forget()
        self.region_label.configure(text="Región AWS pendiente de validar")
        self.region_label.pack(side="right", padx=24, pady=(10, 4))
        self._disable_domains()
        self.current_env = "-"
        self._update_env_selector(["-"], state="disabled")
        self.selection_status.configure(text="Sin conexión AWS validada.", text_color="#6B7280")
        self._clear_list()
        self._reset_detail()
        self._set_footer("*Sin cambios por guardar", "#6B7280")

    # ══════════════════════════════════════════════════════════════════════════
    #  Dominio / Entorno
    # ══════════════════════════════════════════════════════════════════════════

    def _disable_domains(self):
        for btn in self.domain_buttons.values():
            btn.configure(state="disabled", fg_color="#DDDDDD",
                          hover_color="#CFCFCF", text_color="#999999")
        self._update_env_selector(list(self.env_buttons.keys()) if self.env_buttons else ["-"], state="disabled")

    def _select_domain(self, domain: str):
        if not self.aws_validated:
            return
        self.selected_domain = domain
        for d, btn in self.domain_buttons.items():
            if d == domain:
                btn.configure(fg_color=Theme.FG_ACCENT, hover_color="#4F2E95",
                              text_color="#FFFFFF", state="normal")
            else:
                btn.configure(fg_color="#E4E4E4", hover_color="#D8D8D8",
                              text_color=Theme.TEXT, state="normal")
        envs = self.controller.get_env_options(domain)
        self.current_env = envs[0]
        self._update_env_selector(envs, state="normal")
        self.selection_status.configure(
            text=f"Proyecto activo: {domain}", text_color="#6B7280",
        )
        self._refresh_secrets(envs[0])

    def _on_env_click(self, env: str):
        self.current_env = env
        self._sync_env_colors()
        if self.selected_domain:
            self._refresh_secrets(env)

    def _refresh_secrets(self, env: str):
        try:
            groups = self.controller.get_secret_groups(self.selected_domain, env)
        except AwsSecretsError as exc:
            ToastNotification.show_error("Catálogo inválido", str(exc))
            return
        self._render_groups(groups)
        total = sum(len(g["items"]) for g in groups)
        self.list_info_label.configure(
            text=f"{self.selected_domain} · entorno {env} · {total} secretos encontrados."
        )
        self._set_footer(
            f"*Listado cargado: {self.selected_domain} / {env}.", "#6B7280"
        )
        self._reset_detail()

    # ══════════════════════════════════════════════════════════════════════════
    #  Lista de secretos
    # ══════════════════════════════════════════════════════════════════════════

    def _clear_list(self):
        for w in self.secret_list_frame.winfo_children():
            w.destroy()
        self._secret_button_by_id.clear()
        self._selected_secret_button = None
        self.list_info_label.configure(
            text="Selecciona proyecto y entorno para listar secretos."
        )

    def _render_groups(self, groups: list[dict]):
        self._clear_list()
        if not groups:
            ctk.CTkLabel(
                self.secret_list_frame,
                text="Sin secretos configurados para este entorno.",
                font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
                text_color="#6B7280", anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=8, pady=8)
            return

        r = 0
        for group in groups:
            ctk.CTkLabel(
                self.secret_list_frame, text=group["group"],
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
                text_color=Theme.FG_ACCENT, anchor="w",
            ).grid(row=r, column=0, sticky="ew", padx=8, pady=(10, 2))
            r += 1
            for sid in group["items"]:
                btn = ctk.CTkButton(
                    self.secret_list_frame, text=sid, anchor="w",
                    height=32, corner_radius=6,
                    font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
                    fg_color="#F0F0F0", hover_color="#E4DDF5", text_color=Theme.TEXT,
                    command=lambda v=sid: self._load_secret(v),
                )
                btn.grid(row=r, column=0, sticky="ew", padx=6, pady=2)
                self._secret_button_by_id[sid] = btn
                r += 1

    # ══════════════════════════════════════════════════════════════════════════
    #  Carga de secreto
    # ══════════════════════════════════════════════════════════════════════════

    def _load_secret(self, sid: str):
        self.current_secret_id = sid
        self._highlight(sid)
        self.secret_title_label.configure(text=f"Cargando: {sid}", text_color="#6B7280")
        self._set_editor_status("Consultando secreto en AWS...", "#6B7280")
        self._set_footer("*Consultando secreto...", "#6B7280")
        self._save_btn_disable()
        self._put_editor_text("")
        threading.Thread(target=self._bg_load, args=(sid,), daemon=True).start()

    def _bg_load(self, sid: str):
        try:
            result = self.controller.load_secret(sid)
            self.after(0, self._on_load_ok, result)
        except Exception as exc:
            self.after(0, self._on_load_fail, sid, exc)

    def _on_load_ok(self, result: dict):
        self.current_secret_id = result["secret_id"]
        self.current_secret_is_json = result["is_json"]
        self.original_secret_normalized = result["normalized_text"]
        self.is_edit_mode = False

        self.secret_title_label.configure(
            text=f"SecretId: {result['secret_id']}", text_color=Theme.TEXT,
        )
        self._put_editor_text(result["display_text"])
        self._set_editor_state("disabled")
        self._edit_btn_active(False)
        self._save_btn_disable()

        if result["is_json"]:
            self.edit_button.configure(state="normal")
            self._set_editor_status("JSON cargado. Puedes copiarlo o editarlo.", "#15803D")
        else:
            self.edit_button.configure(
                state="disabled", fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER,
            )
            self._set_editor_status(
                "Secreto en modo lectura (no es JSON válido).", "#B45309",
            )
        self._set_footer("*Sin cambios por guardar", "#6B7280")

    def _on_load_fail(self, sid: str, exc: Exception):
        logger.exception("Error al consultar el secreto '%s'", sid)
        self.current_secret_id = ""
        self.current_secret_is_json = False
        self.original_secret_normalized = ""
        self.edit_button.configure(
            state="normal", fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER,
        )
        self._save_btn_disable()
        self.secret_title_label.configure(
            text=f"Error al cargar: {sid}", text_color="#B91C1C",
        )
        self._put_editor_text("")
        msg = str(exc) if isinstance(exc, AwsSecretsError) else "Error inesperado."
        self._set_editor_status("", "#6B7280")
        self._set_footer(f"*Error al consultar: {msg}", "#B91C1C")
        ToastNotification.show_error("Error al consultar", msg)

    # ══════════════════════════════════════════════════════════════════════════
    #  Acciones del editor
    # ══════════════════════════════════════════════════════════════════════════

    def _copy_secret_content(self):
        if not self.current_secret_id:
            return
        self.clipboard_clear()
        self.clipboard_append(self._get_editor_text())
        self._set_footer("*Contenido copiado al portapapeles.", "#15803D")
        ToastNotification.show_success("Copiado", "JSON copiado al portapapeles.")

    def _toggle_edit_mode(self):
        if not self.current_secret_id or not self.current_secret_is_json:
            return
        self.is_edit_mode = not self.is_edit_mode
        if self.is_edit_mode:
            self._set_editor_state("normal")
            self._edit_btn_active(True)
            self._set_editor_status(
                "Modo edición activo. El guardado se activa al detectar cambios.", "#0F766E",
            )
            self._set_footer("*Sin cambios por guardar", "#6B7280")
            self.editor_text.focus_set()
        else:
            self._set_editor_state("disabled")
            self._edit_btn_active(False)
            self._save_btn_disable()
            self._set_editor_status("Edición desactivada.", "#6B7280")
            self._set_footer("*Sin cambios por guardar", "#6B7280")

    def _on_editor_change(self, _=None):
        if self._editor_events_suspended or not self.is_edit_mode or not self.current_secret_is_json:
            return
        self._check_changes()

    def _check_changes(self):
        if not self.current_secret_id or not self.current_secret_is_json:
            self._save_btn_disable()
            return
        try:
            changed = self.controller.has_changes(
                self.original_secret_normalized, self._get_editor_text()
            )
        except Exception:
            self._save_btn_disable()
            self._set_editor_status("JSON inválido.", "#B91C1C")
            self._set_footer("*JSON inválido. Corrige antes de guardar.", "#B91C1C")
            return

        if changed and self.is_edit_mode:
            self._save_btn_enable()
            self._set_editor_status("Cambios detectados. Puedes guardar.", "#15803D")
            self._set_footer("*Cambios pendientes por guardar", "#B45309")
        else:
            self._save_btn_disable()
            self._set_editor_status("Sin cambios detectados.", "#6B7280")
            self._set_footer("*Sin cambios por guardar", "#6B7280")

    def _update_secret(self):
        if not self.current_secret_id:
            return
        txt = self._get_editor_text()
        try:
            if not self.controller.has_changes(self.original_secret_normalized, txt):
                ToastNotification.show_info("Sin cambios", "No hay cambios para guardar.")
                return
        except AwsSecretsError as exc:
            ToastNotification.show_error("JSON inválido", str(exc))
            return
        except Exception:
            ToastNotification.show_error("JSON inválido", "El contenido no es JSON válido.")
            return

        self._save_btn_disable()
        self.edit_button.configure(state="disabled")
        self.copy_button.configure(state="disabled")
        self._set_footer(f"*Actualizando '{self.current_secret_id}'...", "#6B7280")

        threading.Thread(
            target=self._bg_update, args=(self.current_secret_id, txt), daemon=True,
        ).start()

    def _bg_update(self, sid: str, txt: str):
        try:
            result = self.controller.update_secret(sid, txt)
            self.after(0, self._on_update_ok, result)
        except Exception as exc:
            self.after(0, self._on_update_fail, exc)

    def _on_update_ok(self, result: dict):
        self.original_secret_normalized = result["normalized_text"]
        self.current_secret_is_json = result["is_json"]
        self.is_edit_mode = False
        self.edit_button.configure(
            state="normal", fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER,
        )
        self.copy_button.configure(state="normal")
        self._save_btn_disable()
        self._set_editor_state("disabled")
        self._put_editor_text(result["display_text"])
        self._set_editor_status("Secreto actualizado en AWS.", "#15803D")
        self._set_footer("*Sin cambios por guardar", "#6B7280")
        ToastNotification.show_success("Actualizado", "El secreto se actualizó correctamente.")

    def _on_update_fail(self, exc: Exception):
        logger.exception("Error al actualizar el secreto '%s'", self.current_secret_id)
        self.edit_button.configure(
            state="normal", fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER,
        )
        self.copy_button.configure(state="normal")
        self._check_changes()
        msg = str(exc) if isinstance(exc, AwsSecretsError) else "No se pudo actualizar el secreto."
        self._set_editor_status(msg, "#B91C1C")
        self._set_footer("*Cambios pendientes por guardar", "#B45309")
        ToastNotification.show_error("Error al actualizar", msg)

    # ══════════════════════════════════════════════════════════════════════════
    #  Utilidades
    # ══════════════════════════════════════════════════════════════════════════

    def _highlight(self, sid: str):
        if self._selected_secret_button:
            self._selected_secret_button.configure(
                fg_color="#F0F0F0", hover_color="#E4DDF5", text_color=Theme.TEXT,
            )
        btn = self._secret_button_by_id.get(sid)
        if btn:
            btn.configure(
                fg_color="#E7DFFD", hover_color="#DDD1FF", text_color=Theme.FG_ACCENT,
            )
        self._selected_secret_button = btn

    def _reset_detail(self):
        self.current_secret_id = ""
        self.current_secret_is_json = False
        self.original_secret_normalized = ""
        self.is_edit_mode = False
        self.secret_title_label.configure(
            text="Selecciona un SecretId en el panel izquierdo para consultar y visualizar aquí el contenido del secreto.",
            text_color="#6B7280",
        )
        self._set_editor_status("", "#6B7280")
        self._put_editor_text("")
        self._set_editor_state("disabled")
        self._edit_btn_active(False)
        self.edit_button.configure(state="normal")
        self.copy_button.configure(state="normal")
        self._save_btn_disable()
        self._set_footer("*Sin cambios por guardar", "#6B7280")
