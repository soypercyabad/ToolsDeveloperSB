from __future__ import annotations

import logging
import threading
import tkinter as tk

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
        self._editor_state = "normal"
        self._editor_events_suspended = False
        self._secret_button_by_id = {}
        self._selected_secret_button = None

        Theme.load_custom_fonts()
        self.title("AWS Secrets")
        self.geometry("1160x760")
        self.minsize(1000, 680)
        self.resizable(True, True)
        self.configure(fg_color=Theme.BG_MAIN)
        Helpers.set_window_icon(self)

        self._build_ui()
        self.after(100, lambda: Helpers.center_window(self))
    def _build_ui(self):
        # Cargar iconos
        self._ctk_images = []
        try:
            pil_img_copy = Image.open(PathHelper.resource_path("images/icon/copy-white.png"))
            self._copy_icon = ctk.CTkImage(light_image=pil_img_copy, dark_image=pil_img_copy, size=(18, 18))
            self._ctk_images.append(self._copy_icon)
        except Exception:
            self._copy_icon = None

        try:
            pil_img_save = Image.open(PathHelper.resource_path("images/icon/save.png"))
            self._save_icon = ctk.CTkImage(light_image=pil_img_save, dark_image=pil_img_save, size=(18, 18))
            self._ctk_images.append(self._save_icon)
        except Exception:
            self._save_icon = None

        try:
            pil_img_edit = Image.open(PathHelper.resource_path("images/edit-white.png"))
            self._edit_icon = ctk.CTkImage(light_image=pil_img_edit, dark_image=pil_img_edit, size=(18, 18))
            self._ctk_images.append(self._edit_icon)
        except Exception:
            self._edit_icon = None

        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=52)
        header.grid(row=0, column=0, sticky="ew", padx=0, pady=(10, 0))
        header.grid_columnconfigure(1, weight=1)
        header.grid_propagate(False)

        ctk.CTkLabel(
            header,
            text="AWS Secrets",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF",
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(10, 4))

        self.region_label = ctk.CTkLabel(
            header,
            text="Región AWS pendiente de validar",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#F4EFFF",
        )
        self.region_label.grid(row=0, column=2, sticky="e", padx=24, pady=(10, 4))

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=1, column=0, sticky="ew", padx=20, pady=(18, 12))
        controls.grid_columnconfigure(0, weight=3)
        controls.grid_columnconfigure(1, weight=2)

        self.credentials_card = ctk.CTkFrame(
            controls,
            fg_color=Theme.BG_CARD,
            corner_radius=14,
            border_width=1,
            border_color="#E4E4E4",
        )
        self.credentials_card.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.credentials_card.grid_columnconfigure(0, weight=1)
        self.credentials_card.grid_columnconfigure(1, weight=1)
        self.credentials_card.grid_columnconfigure(2, weight=0)

        ctk.CTkLabel(
            self.credentials_card,
            text="Credenciales AWS",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT,
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=18, pady=(14, 10))

        self.credentials_form = ctk.CTkFrame(self.credentials_card, fg_color="transparent")
        self.credentials_form.grid(row=1, column=0, columnspan=3, sticky="ew", padx=0, pady=0)
        self.credentials_form.grid_columnconfigure(0, weight=1)
        self.credentials_form.grid_columnconfigure(1, weight=1)
        self.credentials_form.grid_columnconfigure(2, weight=0)

        self.access_entry = self._create_entry(
            self.credentials_form,
            "Access Key",
            "Ingresa tu Access Key",
            row=0,
            column=0,
            padx=(18, 8),
        )
        self.secret_entry = self._create_entry(
            self.credentials_form,
            "Secret Key",
            "Ingresa tu Secret Key",
            row=0,
            column=1,
            padx=(8, 8),
            show="*",
        )

        self.validate_button = ctk.CTkButton(
            self.credentials_form,
            text="Validar acceso",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            fg_color=Theme.PURPLE_BTN,
            hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF",
            corner_radius=10,
            height=42,
            width=150,
            command=self._validate_credentials,
        )
        self.validate_button.grid(row=0, column=2, sticky="s", padx=(8, 18), pady=(0, 14))

        self.connected_frame = ctk.CTkFrame(
            self.credentials_card,
            fg_color="#F0FDF4",
            corner_radius=10,
            border_width=1,
            border_color="#BBF7D0",
        )
        self.connected_frame.grid(row=1, column=0, columnspan=3, sticky="ew", padx=18, pady=(0, 14))
        self.connected_frame.grid_columnconfigure(0, weight=1)

        self.connected_status_title = ctk.CTkLabel(
            self.connected_frame,
            text="Conectado a AWS Secrets Manager",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
            text_color="#15803D",
            anchor="w",
        )
        self.connected_status_title.grid(row=0, column=0, sticky="w", padx=14, pady=(10, 2))

        self.connected_status_detail = ctk.CTkLabel(
            self.connected_frame,
            text="Credenciales validadas correctamente.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#166534",
            anchor="w",
        )
        self.connected_status_detail.grid(row=1, column=0, sticky="w", padx=14, pady=(0, 10))

        self.change_credentials_button = ctk.CTkButton(
            self.connected_frame,
            text="Cambiar credenciales",
            width=170,
            height=34,
            corner_radius=8,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            fg_color="#DCEFE2",
            hover_color="#CFE6D7",
            text_color="#166534",
            command=self._change_credentials,
        )
        self.change_credentials_button.grid(row=0, column=1, rowspan=2, sticky="e", padx=(10, 14), pady=10)
        self.connected_frame.grid_remove()

        self.connection_status_label = ctk.CTkLabel(
            self.credentials_card,
            text="Valida las credenciales para habilitar la consulta de secretos.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#6B7280",
        )
        self.connection_status_label.grid(
            row=2, column=0, columnspan=3, sticky="w", padx=18, pady=(0, 14)
        )

        filters_card = ctk.CTkFrame(
            controls,
            fg_color=Theme.BG_CARD,
            corner_radius=14,
            border_width=1,
            border_color="#E4E4E4",
        )
        filters_card.grid(row=0, column=1, sticky="nsew")
        filters_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            filters_card,
            text="Selección",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 10))

        domain_row = ctk.CTkFrame(filters_card, fg_color="transparent")
        domain_row.grid(row=1, column=0, sticky="ew", padx=18)
        domain_row.grid_columnconfigure(0, weight=1)
        domain_row.grid_columnconfigure(1, weight=1)

        self.domain_buttons = {}
        for idx, domain in enumerate(self.controller.get_domains()):
            btn = ctk.CTkButton(
                domain_row,
                text=domain,
                height=38,
                corner_radius=10,
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
                fg_color="#DADADA",
                hover_color="#CFCFCF",
                text_color="#666666",
                state="disabled",
                command=lambda value=domain: self._select_domain(value),
            )
            btn.grid(row=0, column=idx, sticky="ew", padx=(0, 8) if idx == 0 else (8, 0))
            self.domain_buttons[domain] = btn

        ctk.CTkLabel(
            filters_card,
            text="Entorno",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
            text_color=Theme.TEXT,
        ).grid(row=2, column=0, sticky="w", padx=18, pady=(14, 6))

        self.env_selector = ctk.CTkSegmentedButton(
            filters_card,
            values=["-"],
            height=34,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            fg_color="#E3E3E3",
            selected_color=Theme.FG_ACCENT,
            selected_hover_color="#4F2E95",
            unselected_color="#ECECEC",
            unselected_hover_color="#DDDDDD",
            text_color=Theme.TEXT,
            state="disabled",
            command=self._on_env_change,
        )
        self.env_selector.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 8))
        self._update_env_selector_text_colors()

        self.selection_status_label = ctk.CTkLabel(
            filters_card,
            text="Sin conexión AWS validada.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#6B7280",
        )
        self.selection_status_label.grid(row=4, column=0, sticky="w", padx=18, pady=(0, 14))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 16))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=5)

        list_panel = ctk.CTkFrame(
            body,
            fg_color=Theme.BG_CARD,
            corner_radius=14,
            border_width=1,
            border_color="#E4E4E4",
        )
        list_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        list_panel.grid_rowconfigure(2, weight=1)
        list_panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            list_panel,
            text="Secretos Disponibles",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 6))

        self.list_info_label = ctk.CTkLabel(
            list_panel,
            text="Selecciona dominio y entorno para listar secretos.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#6B7280",
        )
        self.list_info_label.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 8))

        self.secret_list_frame = ctk.CTkScrollableFrame(
            list_panel,
            fg_color="#F8F8F8",
            corner_radius=12,
            scrollbar_button_color="#C2C2C2",
            scrollbar_button_hover_color="#A0A0A0",
        )
        self.secret_list_frame.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 18))
        self.secret_list_frame.grid_columnconfigure(0, weight=1)

        detail_panel = ctk.CTkFrame(
            body,
            fg_color=Theme.BG_CARD,
            corner_radius=14,
            border_width=1,
            border_color="#E4E4E4",
        )
        detail_panel.grid(row=0, column=1, sticky="nsew")
        detail_panel.grid_rowconfigure(3, weight=1)
        detail_panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            detail_panel,
            text="Detalle del Secreto",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 6))

        self.secret_title_label = ctk.CTkLabel(
            detail_panel,
            text="Selecciona un SecretId desde el panel izquierdo.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color="#6B7280",
            justify="left",
            wraplength=640,
        )
        self.secret_title_label.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 8))

        actions_row = ctk.CTkFrame(detail_panel, fg_color="transparent")
        actions_row.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 10))
        actions_row.grid_columnconfigure(0, weight=1)

        self.editor_status_label = ctk.CTkLabel(
            actions_row,
            text="El contenido se mostrará aquí cuando consultes un secreto.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#6B7280",
        )
        self.editor_status_label.grid(row=0, column=0, sticky="w")

        buttons_row = ctk.CTkFrame(actions_row, fg_color="transparent")
        buttons_row.grid(row=0, column=1, sticky="e")

        self.copy_button = ctk.CTkButton(
            buttons_row,
            text="",
            image=self._copy_icon,
            width=36,
            height=36,
            corner_radius=8,
            fg_color=Theme.BLUE_BTN,
            hover_color=Theme.BLUE_BTN_HOVER,
            state="disabled",
            command=self._copy_secret_content,
        )
        self.copy_button.pack(side="left", padx=(0, 8))

        self.edit_button = ctk.CTkButton(
            buttons_row,
            text="",
            image=self._edit_icon,
            width=36,
            height=36,
            corner_radius=8,
            fg_color=Theme.TEAL_BTN,
            hover_color=Theme.TEAL_BTN_HOVER,
            state="disabled",
            command=self._toggle_edit_mode,
        )
        self.edit_button.pack(side="left", padx=(0, 8))

        self.update_button = ctk.CTkButton(
            buttons_row,
            text="",
            image=self._save_icon,
            width=36,
            height=36,
            corner_radius=8,
            fg_color=Theme.GREEN_BTN,
            hover_color=Theme.GREEN_BTN_HOVER,
            state="disabled",
            command=self._update_secret,
        )
        self.update_button.pack(side="left")

        self.editor_text = ctk.CTkTextbox(
            detail_panel,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            fg_color="#FBFBFB",
            text_color=Theme.TEXT,
            border_width=2,
            border_color=Theme.INPUT_BORDER,
            corner_radius=10,
            wrap="none",
            activate_scrollbars=True,
        )
        self.editor_text.grid(row=3, column=0, sticky="nsew", padx=18, pady=(0, 8))
        self.editor_text._textbox.bind("<KeyRelease>", self._on_editor_change)
        self._configure_editor_state("disabled")

        footer = ctk.CTkFrame(detail_panel, fg_color="transparent")
        footer.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 14))
        footer.grid_columnconfigure(0, weight=1)

        self.footer_status_label = ctk.CTkLabel(
            footer,
            text="Listo para validar credenciales.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#6B7280",
        )
        self.footer_status_label.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            footer,
            text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE,
        ).grid(row=0, column=1, sticky="e")

    def _create_entry(self, parent, label_text, placeholder, row, column, padx, show=None):
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.grid(row=row, column=column, sticky="ew", padx=padx, pady=(0, 0))
        container.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            container,
            text=label_text,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
            text_color=Theme.TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        entry = ctk.CTkEntry(
            container,
            height=42,
            fg_color=Theme.INPUT_BG,
            border_color=Theme.INPUT_BORDER,
            corner_radius=8,
            placeholder_text=placeholder,
            placeholder_text_color="#999999",
            text_color=Theme.TEXT,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),
            show=show,
        )
        entry.grid(row=1, column=0, sticky="ew")
        return entry

    def _validate_credentials(self):
        access_key = self.access_entry.get().strip()
        secret_key = self.secret_entry.get().strip()

        if not access_key or not secret_key:
            ToastNotification.show_warning(
                "Campos requeridos",
                "Debes ingresar Access Key y Secret Key para continuar.",
            )
            return

        self.validate_button.configure(text="Validando...", state="disabled")
        self.connection_status_label.configure(
            text="Validando acceso a AWS Secrets Manager...",
            text_color="#6B7280",
        )
        self.footer_status_label.configure(
            text="Validando credenciales AWS...",
            text_color="#6B7280",
        )

        thread = threading.Thread(
            target=self._validate_credentials_in_background,
            args=(access_key, secret_key),
            daemon=True,
        )
        thread.start()

    def _validate_credentials_in_background(self, access_key: str, secret_key: str):
        try:
            result = self.controller.validate_credentials(access_key, secret_key)
            self.after(0, self._on_validate_success, result)
        except Exception as exc:
            self.after(0, self._on_validate_error, exc)

    def _on_validate_success(self, result: dict):
        self.aws_validated = True
        self.validate_button.configure(text="Validar acceso", state="normal")
        self.region_label.configure(text=f"Región AWS: {result['region']}")
        self._show_connected_state(result["region"])
        self.connection_status_label.configure(
            text="Acceso autorizado. Conexión AWS activa.",
            text_color="#15803D",
        )
        self.selection_status_label.configure(
            text="Selecciona el dominio y el entorno para listar secretos.",
            text_color="#15803D",
        )
        self.footer_status_label.configure(
            text="Credenciales validadas correctamente.",
            text_color="#15803D",
        )

        for button in self.domain_buttons.values():
            button.configure(state="normal")

        ToastNotification.show_success("AWS validado", "Credenciales autorizadas correctamente.")
        first_domain = self.controller.get_domains()[0]
        self._select_domain(first_domain)

    def _on_validate_error(self, exc: Exception):
        self.aws_validated = False
        self.validate_button.configure(text="Validar acceso", state="normal")
        self.region_label.configure(text="Región AWS pendiente de validar")
        self._show_credentials_form()
        self.connection_status_label.configure(
            text="No se pudo validar el acceso a AWS Secrets Manager.",
            text_color="#B91C1C",
        )
        self.selection_status_label.configure(
            text="Sin conexión AWS validada.",
            text_color="#6B7280",
        )
        self.footer_status_label.configure(
            text="Las credenciales no cuentan con acceso autorizado.",
            text_color="#B91C1C",
        )
        self._set_domains_enabled(False)
        self._clear_secret_list()
        self._reset_secret_detail()

        if isinstance(exc, AwsSecretsAuthorizationError):
            message = "Las credenciales no cuentan con acceso autorizado."
        elif isinstance(exc, AwsSecretsError):
            message = str(exc)
        else:
            message = "No se pudo validar el acceso a AWS Secrets Manager."

        ToastNotification.show_error("Acceso denegado", message)

    def _set_domains_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        for button in self.domain_buttons.values():
            button.configure(
                state=state,
                fg_color="#DADADA",
                hover_color="#CFCFCF",
                text_color="#666666",
            )

        self.env_selector.configure(state=state if enabled else "disabled")

    def _select_domain(self, domain: str):
        if not self.aws_validated:
            return

        self.selected_domain = domain
        for current_domain, button in self.domain_buttons.items():
            if current_domain == domain:
                button.configure(
                    fg_color=Theme.FG_ACCENT,
                    hover_color="#4F2E95",
                    text_color="#FFFFFF",
                    state="normal",
                )
            else:
                button.configure(
                    fg_color="#E2E2E2",
                    hover_color="#D7D7D7",
                    text_color=Theme.TEXT,
                    state="normal",
                )

        envs = self.controller.get_env_options(domain)
        self.env_selector.configure(values=envs, state="normal")
        self.env_selector.set(envs[0])
        self._update_env_selector_text_colors()
        self.selection_status_label.configure(
            text=f"Dominio activo: {domain}",
            text_color="#6B7280",
        )
        self._refresh_secret_groups(envs[0])

    def _on_env_change(self, env: str):
        self._update_env_selector_text_colors()
        if self.selected_domain:
            self._refresh_secret_groups(env)

    def _update_env_selector_text_colors(self):
        current_val = self.env_selector.get()
        if hasattr(self.env_selector, "_buttons_dict"):
            for val, btn in self.env_selector._buttons_dict.items():
                if val == current_val:
                    btn.configure(text_color="#FFFFFF")
                else:
                    btn.configure(text_color=Theme.TEXT)

    def _refresh_secret_groups(self, env: str):
        try:
            groups = self.controller.get_secret_groups(self.selected_domain, env)
        except AwsSecretsError as exc:
            ToastNotification.show_error("Catálogo inválido", str(exc))
            return

        self._render_secret_groups(groups)
        total_items = sum(len(group["items"]) for group in groups)
        self.list_info_label.configure(
            text=f"{self.selected_domain} · entorno {env} · {total_items} secretos encontrados."
        )
        self.footer_status_label.configure(
            text=f"Listado cargado para {self.selected_domain} en {env}.",
            text_color="#6B7280",
        )
        self._reset_secret_detail()

    def _clear_secret_list(self):
        for child in self.secret_list_frame.winfo_children():
            child.destroy()
        self._secret_button_by_id = {}
        self._selected_secret_button = None
        self.list_info_label.configure(text="Selecciona dominio y entorno para listar secretos.")

    def _render_secret_groups(self, groups: list[dict]):
        self._clear_secret_list()

        if not groups:
            ctk.CTkLabel(
                self.secret_list_frame,
                text="No hay secretos configurados para este entorno.",
                font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
                text_color="#6B7280",
                anchor="w",
            ).grid(row=0, column=0, sticky="ew", padx=10, pady=10)
            return

        row_index = 0
        for group in groups:
            ctk.CTkLabel(
                self.secret_list_frame,
                text=group["group"],
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
                text_color=Theme.FG_ACCENT,
                anchor="w",
            ).grid(row=row_index, column=0, sticky="ew", padx=10, pady=(10, 4))
            row_index += 1

            for secret_id in group["items"]:
                button = ctk.CTkButton(
                    self.secret_list_frame,
                    text=secret_id,
                    anchor="w",
                    height=34,
                    corner_radius=8,
                    font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
                    fg_color="#F0F0F0",
                    hover_color="#E4DDF5",
                    text_color=Theme.TEXT,
                    command=lambda value=secret_id: self._load_secret(value),
                )
                button.grid(row=row_index, column=0, sticky="ew", padx=10, pady=3)
                self._secret_button_by_id[secret_id] = button
                row_index += 1

    def _load_secret(self, secret_id: str):
        self.current_secret_id = secret_id
        self._highlight_secret_button(secret_id)
        self.secret_title_label.configure(text=f"Cargando: {secret_id}")
        self.editor_status_label.configure(
            text="Consultando secreto en AWS...",
            text_color="#6B7280",
        )
        self.footer_status_label.configure(
            text=f"Consultando secreto {secret_id}...",
            text_color="#6B7280",
        )
        self._set_action_buttons(copy=False, edit=False, update=False)
        self._set_editor_text("")

        thread = threading.Thread(
            target=self._load_secret_in_background,
            args=(secret_id,),
            daemon=True,
        )
        thread.start()

    def _load_secret_in_background(self, secret_id: str):
        try:
            result = self.controller.load_secret(secret_id)
            self.after(0, self._on_load_secret_success, result)
        except Exception as exc:
            self.after(0, self._on_load_secret_error, secret_id, exc)

    def _on_load_secret_success(self, result: dict):
        self.current_secret_id = result["secret_id"]
        self.current_secret_is_json = result["is_json"]
        self.original_secret_normalized = result["normalized_text"]
        self.is_edit_mode = False

        self.secret_title_label.configure(text=f"SecretId: {result['secret_id']}")
        self._set_editor_text(result["display_text"])

        copy_enabled = True
        edit_enabled = result["is_json"]
        self._set_action_buttons(copy=copy_enabled, edit=edit_enabled, update=False)
        self.edit_button.configure(fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER)
        self._configure_editor_state("disabled")

        if result["is_json"]:
            editor_message = "JSON cargado correctamente. Puedes copiarlo o habilitar edición."
            editor_color = "#15803D"
        else:
            editor_message = (
                "El secreto no es JSON válido. Se muestra en modo lectura y no puede editarse."
            )
            editor_color = "#B45309"

        self.editor_status_label.configure(text=editor_message, text_color=editor_color)
        self.footer_status_label.configure(
            text=f"Secreto '{result['secret_id']}' cargado correctamente.",
            text_color=editor_color,
        )

    def _on_load_secret_error(self, secret_id: str, exc: Exception):
        logger.exception("Error al consultar el secreto '%s' en AWS", secret_id)
        self.current_secret_id = ""
        self.current_secret_is_json = False
        self.original_secret_normalized = ""
        self._set_action_buttons(copy=False, edit=False, update=False)
        self.secret_title_label.configure(text=f"No se pudo cargar el secreto: {secret_id}")
        self._set_editor_text("")
        self.editor_status_label.configure(
            text="Ocurrió un error al consultar el secreto seleccionado.",
            text_color="#B91C1C",
        )
        self.footer_status_label.configure(
            text=f"Error al consultar {secret_id}.",
            text_color="#B91C1C",
        )

        message = str(exc) if isinstance(exc, AwsSecretsError) else "Error inesperado al consultar el secreto."
        ToastNotification.show_error("Error al consultar", message)

    def _copy_secret_content(self):
        if not self.current_secret_id:
            return

        content = self._get_editor_text()
        self.clipboard_clear()
        self.clipboard_append(content)
        self.footer_status_label.configure(
            text=f"Contenido de '{self.current_secret_id}' copiado al portapapeles.",
            text_color="#15803D",
        )
        ToastNotification.show_success("Contenido copiado", "El JSON fue copiado al portapapeles.")

    def _toggle_edit_mode(self):
        if not self.current_secret_id or not self.current_secret_is_json:
            return

        self.is_edit_mode = not self.is_edit_mode
        if self.is_edit_mode:
            self._configure_editor_state("normal")
            self.edit_button.configure(fg_color=Theme.FG_ACCENT, hover_color="#4F2E95")
            self.editor_status_label.configure(
                text="Modo edición activo. El botón Actualizar se habilita al detectar cambios válidos.",
                text_color="#0F766E",
            )
            self.footer_status_label.configure(
                text="Modo edición activo.",
                text_color="#0F766E",
            )
            self.editor_text.focus_set()
        else:
            self._configure_editor_state("disabled")
            self.edit_button.configure(fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER)
            self._refresh_update_button_state()
            self.editor_status_label.configure(
                text="Edición bloqueada. Puedes volver a habilitarla con el botón Editar.",
                text_color="#6B7280",
            )
            self.footer_status_label.configure(
                text="Edición bloqueada.",
                text_color="#6B7280",
            )

    def _on_editor_change(self, _event=None):
        if self._editor_events_suspended or not self.is_edit_mode or not self.current_secret_is_json:
            return
        self._refresh_update_button_state()

    def _refresh_update_button_state(self):
        if not self.current_secret_id or not self.current_secret_is_json:
            self.update_button.configure(state="disabled")
            return

        current_text = self._get_editor_text()
        try:
            has_changes = self.controller.has_changes(
                self.original_secret_normalized,
                current_text,
            )
        except Exception:
            self.update_button.configure(state="disabled")
            self.editor_status_label.configure(
                text="El contenido editado no es un JSON válido.",
                text_color="#B91C1C",
            )
            return

        if has_changes and self.is_edit_mode:
            self.update_button.configure(state="normal")
            self.editor_status_label.configure(
                text="Se detectaron cambios válidos. Ya puedes actualizar el secreto.",
                text_color="#15803D",
            )
        else:
            self.update_button.configure(state="disabled")
            self.editor_status_label.configure(
                text="No hay cambios pendientes por actualizar.",
                text_color="#6B7280",
            )

    def _update_secret(self):
        if not self.current_secret_id:
            return

        current_text = self._get_editor_text()
        try:
            if not self.controller.has_changes(self.original_secret_normalized, current_text):
                ToastNotification.show_info("Sin cambios", "No hay cambios para actualizar.")
                return
        except AwsSecretsError as exc:
            ToastNotification.show_error("JSON inválido", str(exc))
            return
        except Exception:
            ToastNotification.show_error("JSON inválido", "El contenido editado no es un JSON válido.")
            return

        self.update_button.configure(state="disabled")
        self.edit_button.configure(state="disabled")
        self.copy_button.configure(state="disabled")
        self.footer_status_label.configure(
            text=f"Actualizando secreto '{self.current_secret_id}'...",
            text_color="#6B7280",
        )

        thread = threading.Thread(
            target=self._update_secret_in_background,
            args=(self.current_secret_id, current_text),
            daemon=True,
        )
        thread.start()

    def _update_secret_in_background(self, secret_id: str, current_text: str):
        try:
            result = self.controller.update_secret(secret_id, current_text)
            self.after(0, self._on_update_secret_success, result)
        except Exception as exc:
            self.after(0, self._on_update_secret_error, exc)

    def _on_update_secret_success(self, result: dict):
        self.original_secret_normalized = result["normalized_text"]
        self.current_secret_is_json = result["is_json"]
        self.is_edit_mode = False
        self.edit_button.configure(fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER, state="normal")
        self.copy_button.configure(state="normal")
        self.update_button.configure(state="disabled")
        self._configure_editor_state("disabled")
        self._set_editor_text(result["display_text"])
        self.editor_status_label.configure(
            text="Secreto actualizado correctamente en AWS.",
            text_color="#15803D",
        )
        self.footer_status_label.configure(
            text=f"Secreto '{result['secret_id']}' actualizado correctamente.",
            text_color="#15803D",
        )
        ToastNotification.show_success("Actualización exitosa", "El secreto se actualizó correctamente.")

    def _on_update_secret_error(self, exc: Exception):
        logger.exception("Error al actualizar el secreto '%s' en AWS", self.current_secret_id)
        self.edit_button.configure(state="normal")
        self.copy_button.configure(state="normal")
        self._refresh_update_button_state()
        message = str(exc) if isinstance(exc, AwsSecretsError) else "No se pudo actualizar el secreto."
        self.editor_status_label.configure(text=message, text_color="#B91C1C")
        self.footer_status_label.configure(text="Falló la actualización del secreto.", text_color="#B91C1C")
        ToastNotification.show_error("Error al actualizar", message)

    def _set_action_buttons(self, copy: bool, edit: bool, update: bool):
        self.copy_button.configure(state="normal" if copy else "disabled")
        self.edit_button.configure(state="normal" if edit else "disabled")
        self.update_button.configure(state="normal" if update else "disabled")

    def _configure_editor_state(self, state: str):
        self._editor_state = "normal" if state == "normal" else "disabled"
        self.editor_text.configure(state=self._editor_state)

    def _set_editor_text(self, content: str):
        current_state = self._editor_state
        self._editor_events_suspended = True
        self._configure_editor_state("normal")
        self.editor_text.delete("1.0", "end")
        if content:
            self.editor_text.insert("1.0", content)
        self._configure_editor_state(current_state)
        self._editor_events_suspended = False

    def _get_editor_text(self) -> str:
        return self.editor_text.get("1.0", "end-1c").strip()

    def _show_connected_state(self, region: str):
        access_key = self.access_entry.get().strip()
        masked_access = access_key[:4] + ("*" * max(len(access_key) - 4, 0)) if access_key else "Credencial cargada"
        self.connected_status_detail.configure(
            text=f"Conectado en {region} con Access Key {masked_access}."
        )
        self.credentials_form.grid_remove()
        self.connected_frame.grid()

    def _show_credentials_form(self):
        self.connected_frame.grid_remove()
        self.credentials_form.grid()

    def _change_credentials(self):
        self.aws_validated = False
        self.selected_domain = ""
        self._show_credentials_form()
        self._set_domains_enabled(False)
        self.env_selector.configure(values=["-"], state="disabled")
        self._update_env_selector_text_colors()
        self._clear_secret_list()
        self._reset_secret_detail()
        self.region_label.configure(text="Región AWS pendiente de validar")
        self.connection_status_label.configure(
            text="Ingresa nuevas credenciales y vuelve a validar el acceso.",
            text_color="#6B7280",
        )
        self.selection_status_label.configure(
            text="Sin conexión AWS validada.",
            text_color="#6B7280",
        )
        self.footer_status_label.configure(
            text="Credenciales listas para una nueva validación.",
            text_color="#6B7280",
        )

    def _highlight_secret_button(self, secret_id: str):
        if self._selected_secret_button is not None:
            self._selected_secret_button.configure(
                fg_color="#F0F0F0",
                hover_color="#E4DDF5",
                text_color=Theme.TEXT,
            )

        button = self._secret_button_by_id.get(secret_id)
        if button is not None:
            button.configure(
                fg_color="#E7DFFD",
                hover_color="#DDD1FF",
                text_color=Theme.FG_ACCENT,
            )
        self._selected_secret_button = button

    def _reset_secret_detail(self):
        self.current_secret_id = ""
        self.current_secret_is_json = False
        self.original_secret_normalized = ""
        self.is_edit_mode = False
        self.secret_title_label.configure(text="Selecciona un SecretId desde el panel izquierdo.")
        self.editor_status_label.configure(
            text="El contenido se mostrará aquí cuando consultes un secreto.",
            text_color="#6B7280",
        )
        self._set_editor_text("")
        self._configure_editor_state("disabled")
        self.edit_button.configure(fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER)
        self._set_action_buttons(copy=False, edit=False, update=False)
