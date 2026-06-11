import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from utils.helpers import Helpers
import threading
import ctypes
import os
from PIL import Image

from utils.theme import Theme
from utils.validateVersion import ValidateVersion
from utils.path import PathHelper
from views.components.ToastNotification import ToastNotification


class CloneUserView(ctk.CTkToplevel):
    """Vista de Clonar Usuario – diseño fiel al Figma."""

    # ── Flag para registrar las fuentes una sola vez ──
    # ── Familia tipográfica personalizada ──
    # Usamos Poppins (Google Fonts) desde la carpeta fonts/ del proyecto.
    # Cada variante .ttf se registra como familia independiente en Windows:
    #   "Poppins ExtraBold"  → título del header
    #   "Poppins SemiBold"   → labels del formulario y botón
    #   "Poppins Medium"     → inputs, combos, resultados
    #   "Poppins"            → versión (regular)

    
    # ── Paleta Figma ──


    # ── Dimensiones consistentes ──


    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Clonar Usuario")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()

        self._tag_colors = {
            "success": "#2E753A",
            "error": "#D50260",
            "info": "#397BB3",
        }

        # Registrar fuentes Poppins antes de construir la UI
        Theme.load_custom_fonts()

        self.geometry("440x400")
        self._build_ui()
        self.after(100, self._center_and_load)

    def _center_and_load(self):
        Helpers.center_window(self)
        self.listar_bases_datos()

    # ════════════════════════════════════════════════════════
    #  REGISTRO DE FUENTES PERSONALIZADAS
    # ════════════════════════════════════════════════════════# ════════════════════════════════════════════════════════
    #  UI
    # ════════════════════════════════════════════════════════
    def _build_ui(self):

        # ── Configurar ttk Combobox style ──
        self._configure_combobox_style()

        server_label = Helpers.get_text_server(self.controller.server) or self.controller.server
        server_label = server_label.split("(")[0].strip().split()[-1]

        # ── HEADER – edge-to-edge, sin espacio ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=46)
        header.pack(fill="x", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"Clonar Usuario - {server_label}",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color=Theme.WHITE,
        ).pack(side="left", padx=24, pady=(10, 4))

        # Icono de copiar SQL
        try:
            icon_path = PathHelper.resource_path("images/icon/copy.png")
            pil_img = Image.open(icon_path)
            copy_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(18, 18))
        except Exception:
            copy_img = None

        # ── Círculo blanco
        CIRCLE_SIZE = 32
        copy_circle = ctk.CTkFrame(
            header,
            width=CIRCLE_SIZE,
            height=CIRCLE_SIZE,
            corner_radius=CIRCLE_SIZE // 2,
            fg_color=Theme.WHITE,
            cursor="hand2",
        )
        copy_circle.pack(side="right", padx=12, pady=6)
        copy_circle.pack_propagate(False)

        copy_icon = ctk.CTkLabel(
            copy_circle,
            text="" if copy_img else "📋",
            image=copy_img,
            fg_color="transparent",
            cursor="hand2",
        )
        copy_icon.place(relx=0.5, rely=0.5, anchor="center")

        # Hover: oscurecer el círculo al pasar el mouse
        def _on_enter(e):
            copy_circle.configure(fg_color="#D8D8D8")
        def _on_leave(e):
            copy_circle.configure(fg_color=Theme.WHITE)

        for widget in (copy_circle, copy_icon):
            widget.bind("<Button-1>", lambda e: self._copy_sql_to_clipboard())
            widget.bind("<Enter>", _on_enter)
            widget.bind("<Leave>", _on_leave)


        # ── FORM CONTENT ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=(24, 0))

        # ── VERSIÓN (packed first at the bottom to guarantee visibility) ──
        ctk.CTkLabel(
            content,
            text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE,
            anchor="e",
        ).pack(side="bottom", fill="x", pady=(0, 0))

        # -- Base datos --
        self.combo_database = self._create_combo_row(content, "Base datos")
        self.combo_database.bind("<<ComboboxSelected>>", self._on_database_change)

        # -- Rol usuario --
        self.combo_rol = self._create_combo_row(content, "Rol usuario")

        # -- Usuario --
        row_user = ctk.CTkFrame(content, fg_color="transparent")
        row_user.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            row_user,
            text="Usuario",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),  # Poppins SemiBold
            text_color=Theme.TEXT,
            width=Theme.LABEL_W,
            anchor="w",
        ).pack(side="left")

        self.entry_usuario = ctk.CTkEntry(
            row_user,
            width=Theme.INPUT_W,
            height=Theme.INPUT_H,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),  # Poppins Medium (input)
            fg_color=Theme.INPUT_BG,
            border_color=Theme.INPUT_BORDER,
            corner_radius=8,
            placeholder_text="Ej. expjuarez",
            placeholder_text_color="#999999",
            text_color=Theme.TEXT,
        )
        self.entry_usuario.pack(side="right")

        # ── Ajuste de fuente Poppins (centrado vertical) ──
        # La fuente Poppins tiende a dibujarse "hacia arriba" en Tkinter.
        # Empujamos el texto y el placeholder 6px hacia abajo para centrarlo
        # dentro del alto fijo de 42px (Theme.INPUT_H).
        self.entry_usuario._entry.grid_configure(pady=(6, 2))
        if hasattr(self.entry_usuario, '_placeholder_label'):
            self.entry_usuario._placeholder_label.grid_configure(pady=(6, 2))

        # ── BOTÓN ──
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(8, 8))

        self.process_button = ctk.CTkButton(
            btn_frame,
            text="Procesar clonación",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),  # Poppins SemiBold
            fg_color=Theme.PURPLE_BTN,
            hover_color=Theme.PURPLE_BTN_HOVER,
            text_color=Theme.WHITE,
            corner_radius=10,
            height=40,
            width=230,
            command=self.procesar_consulta,
        )
        self.process_button.pack(anchor="center")

        # Ajuste vertical del texto del botón para fuente Poppins
        if hasattr(self.process_button, '_text_label'):
            self.process_button._text_label.grid_configure(pady=(4, 0))

        # ── RESULTADOS ──
        result_section = ctk.CTkFrame(content, fg_color="transparent")
        result_section.pack(fill="x", pady=(0, 0))

        ctk.CTkLabel(
            result_section,
            text="Resultados",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),  # Poppins SemiBold (label resultados)
            text_color=Theme.TEXT,
            anchor="w",
        ).pack(anchor="w", pady=(0, 4))

        self.result_text = ctk.CTkTextbox(
            result_section,
            width=Theme.INPUT_W,
            height=54,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),  # Poppins Medium (texto resultado)
            fg_color=Theme.INPUT_BG,
            border_color=Theme.INPUT_BORDER,
            border_width=2,
            corner_radius=8,
            text_color=Theme.TEXT,
            wrap="word",
            activate_scrollbars=True,
        )
        self.result_text.pack(fill="x")
        self.result_text.configure(state="disabled")



    # ────────────────────────────────────────────────────────
    #  Helper: fila de combobox con esquinas redondeadas
    # ────────────────────────────────────────────────────────
    def _configure_combobox_style(self):
        """Configura ttk.Combobox para que encaje visualmente en el diseño."""
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Rounded.TCombobox",
            fieldbackground=Theme.INPUT_BG,
            background=Theme.INPUT_BG,
            foreground=Theme.TEXT,
            arrowcolor=Theme.ARROW_COLOR,
            borderwidth=0,
            relief="flat",
            padding=(8, 5),
        )
        style.map(
            "Rounded.TCombobox",
            fieldbackground=[("readonly", Theme.INPUT_BG), ("disabled", "#D8D8D8")],
            foreground=[("readonly", Theme.TEXT), ("disabled", "#888888")],
            selectbackground=[("readonly", Theme.INPUT_BG)],
            selectforeground=[("readonly", Theme.TEXT)],
        )
        # Dropdown list styling
        # Fuente del dropdown del combobox
        self.option_add("*TCombobox*Listbox.font", (Theme.FONT_MEDIUM, 12))
        self.option_add("*TCombobox*Listbox.background", Theme.WHITE)
        self.option_add("*TCombobox*Listbox.foreground", Theme.TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", "#E0D4F0")
        self.option_add("*TCombobox*Listbox.selectForeground", Theme.TEXT)

    def _create_combo_row(self, parent, label_text):
        """Crea una fila con label + ttk.Combobox dentro de un frame redondeado."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 7))

        ctk.CTkLabel(
            row,
            text=label_text,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),  # Poppins SemiBold (label combo)
            text_color=Theme.TEXT,
            width=Theme.LABEL_W,
            anchor="w",
        ).pack(side="left")

        # Wrapper redondeado que contiene el combobox nativo
        wrapper = ctk.CTkFrame(
            row,
            fg_color=Theme.INPUT_BG,
            corner_radius=8,
            width=Theme.INPUT_W,
            height=Theme.INPUT_H,
            border_width=2,
            border_color=Theme.INPUT_BORDER,
        )
        wrapper.pack(side="right")
        wrapper.pack_propagate(False)

        combo = ttk.Combobox(
            wrapper,
            font=(Theme.FONT_MEDIUM, 12),  # Poppins Medium (items del combo)
            state="readonly",
            style="Rounded.TCombobox",
        )
        combo.pack(fill="both", expand=True, padx=4, pady=4)

        return combo

    # ════════════════════════════════════════════════════════
    #  COPIAR SQL AL PORTAPAPELES
    # ════════════════════════════════════════════════════════
    def _copy_sql_to_clipboard(self):

        sql = (
            f"-- Script generado por Clonar Usuario\n\n"

            f"DECLARE @NewUser   VARCHAR(50) = 'user';\n"
            f"DECLARE @Rol       INT         = 0;\n"
            f"DECLARE @UserBase  VARCHAR(50);\n\n"

            f"SELECT TOP 1 @UserBase = CodigoUsuario\n"
            f"FROM USUARIOROL\n"
            f"WHERE RolID = @Rol\n"
            f"    AND Activo = 1;\n\n"

            f"DELETE FROM UsuarioRol WHERE CodigoUsuario = @NewUser;\n"
            f"DELETE FROM Usuario WHERE CodigoConsultora = @NewUser;\n\n"

            f"EXEC [usp_CloneUser] @UserBase, @NewUser;\n"
        )

        try:
            self.clipboard_clear()
            self.clipboard_append(sql)
            self.update()  # Forzar flush al portapapeles de Windows
            ToastNotification.show_success(
                "Script copiado",
                f"Se ha copiado el script de clonación al portapapeles."
            )
        except Exception as e:
            ToastNotification.show_error("Error", f"No se pudo copiar: {e}")

    # ════════════════════════════════════════════════════════
    #  RESULT DISPLAY
    # ════════════════════════════════════════════════════════
    def _show_result(self, message: str, tag: str):
        """Muestra un mensaje en el área de resultados."""
        color = self._tag_colors.get(tag, Theme.TEXT)
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", message)
        self.result_text.configure(text_color=color)
        self.result_text.configure(state="disabled")

    # ════════════════════════════════════════════════════════
    #  BACKEND LOGIC (intacta)
    # ════════════════════════════════════════════════════════
    def listar_bases_datos(self):
        databases = self.controller.get_all_databases()
        if databases:
            self.combo_database["values"] = databases
        else:
            self._show_result("No hay bases de datos disponibles.", "error")

    def _on_database_change(self, event=None):
        """Se ejecuta al seleccionar o cambiar la base de datos."""
        self.combo_rol.set("")
        self.combo_rol["values"] = []
        self._show_result("Cargando roles...", "info")

        self.combo_database.config(state="disabled")
        self.combo_rol.config(state="disabled")
        self.process_button.configure(state="disabled")
        self.update_idletasks()

        db_name = self.combo_database.get()
        threading.Thread(target=self._cargar_roles_background, args=(db_name,), daemon=True).start()

    def _cargar_roles_background(self, db_name):
        """Carga roles en segundo plano."""
        roles = self.controller.get_all_roles(db_name)
        self.after(0, self._on_roles_loaded, db_name, roles)

    def _on_roles_loaded(self, db_name, roles):
        """Callback cuando terminan de cargar los roles."""
        self.combo_database.config(state="readonly")
        self.combo_rol.config(state="readonly")
        self.process_button.configure(state="normal")

        if roles:
            self.combo_rol["values"] = roles
            self._show_result(f"Roles obtenidos para {db_name}.", "success")
        else:
            self._show_result(f"No hay roles disponibles para {db_name}.", "error")

    def listar_roles(self):
        if not self.combo_database.get():
            self._show_result("Seleccione una base de datos primero.", "error")
            return
        self._on_database_change()

    def procesar_consulta(self, event=None):
        errors = []
        if not self.combo_database.get():
            errors.append("Seleccione una base de datos")
        if not self.entry_usuario.get():
            errors.append("Ingrese su usuario Belcorp")
        if not self.combo_rol.get():
            errors.append("Seleccione un rol")

        if errors:
            self._show_result("❌ " + "\n❌ ".join(errors), "error")
            return

        self.process_button.configure(text="Procesando...", state="disabled")
        self.bloquear_campos()
        self._show_result("Procesando...", "info")

        thread = threading.Thread(target=self._ejecutar_en_background, daemon=True)
        thread.start()

    def _ejecutar_en_background(self):
        """Ejecuta la operación en segundo plano."""
        database = self.combo_database.get()
        rol = self.combo_rol.get()
        usuario = self.entry_usuario.get()

        success, message = self.controller.clone_user(database, rol, usuario)
        self.after(0, self._on_execution_complete, success, message)

    def _on_execution_complete(self, success: bool, message: str):
        """Callback cuando termina la ejecución."""
        self.process_button.configure(text="Procesar clonación", state="normal")
        self.desbloquear_campos()

        if success:
            self._show_result(f"✔ {message}", "success")
        else:
            self._show_result(f"✗ {message}", "error")

        self.focus_force()

    def bloquear_campos(self):
        self.entry_usuario.configure(state="disabled")
        self.combo_rol.config(state="disabled")
        self.combo_database.config(state="disabled")

    def validate_usuario(self, new_value):
        return new_value == "" or new_value.strip() != ""

    def limpiar_campos(self):
        self.combo_database.set("")
        self.combo_rol.set("")
        self.entry_usuario.delete(0, "end")
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.configure(state="disabled")
        self.desbloquear_campos()

    def desbloquear_campos(self):
        self.entry_usuario.configure(state="normal")
        self.combo_database.config(state="readonly")
        self.combo_rol.config(state="readonly")
