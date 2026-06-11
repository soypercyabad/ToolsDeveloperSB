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

class AdminPermisosView(ctk.CTkToplevel):
    """Vista de Admin Permisos – diseño fiel al Figma."""


    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Admin Permisos")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()

        self._tag_colors = {
            "success": "#2E753A",
            "error": "#D50260",
            "info": "#397BB3",
        }

        Theme.load_custom_fonts()

        self.geometry("500x450")
        self._build_ui()
        self.after(100, self._center_and_load)

    def _center_and_load(self):
        Helpers.center_window(self)
        self.listar_bases_datos()

    def _build_ui(self):
        self._configure_combobox_style()

        server_label = Helpers.get_text_server(self.controller.server) or self.controller.server
        server_label = server_label.split("(")[0].strip().split()[-1]

        # ── HEADER ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=46)
        header.pack(fill="x", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"Admin Permisos - {server_label}",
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

        # ── FOOTER (packed first at the bottom to guarantee visibility) ──
        footer = ctk.CTkFrame(content, fg_color="transparent")
        footer.pack(side="bottom", fill="x", pady=(0, 0))

        # Version
        ctk.CTkLabel(
            footer,
            text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE,
            anchor="e",
        ).pack(side="right")

        # -- Base datos --
        self.combo_database = self._create_combo_row(content, "Base datos")
        self.combo_database.bind("<<ComboboxSelected>>", self._on_database_change)

        # -- Perfil --
        self.combo_perfil = self._create_combo_row(content, "Perfil Admin")
        self.combo_perfil.bind("<<ComboboxSelected>>", self._on_perfil_change)

        # -- Permisos --
        self.combo_permisos = self._create_combo_row(content, "Permisos")

        # -- Usuario --
        self.entry_usuario = self._create_entry_row(content, "Usuario", "Ej. Jperez")
        vusuario = (self.register(self.validate_usuario), '%P')
        self.entry_usuario._entry.configure(validate='key', validatecommand=vusuario)

        # ── BOTÓN ──
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(8, 8))

        self.process_button = ctk.CTkButton(
            btn_frame,
            text="Procesar cambio",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            fg_color=Theme.PURPLE_BTN,
            hover_color=Theme.PURPLE_BTN_HOVER,
            text_color=Theme.WHITE,
            corner_radius=10,
            height=40,
            width=230,
            command=self.procesar_consulta,
        )
        self.process_button.pack(anchor="center")

        if hasattr(self.process_button, '_text_label'):
            self.process_button._text_label.grid_configure(pady=(4, 0))

        # ── RESULTADOS ──
        result_section = ctk.CTkFrame(content, fg_color="transparent")
        result_section.pack(fill="x", pady=(0, 4))

        ctk.CTkLabel(
            result_section,
            text="Resultados",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT,
            anchor="w",
        ).pack(anchor="w", pady=(0, 4))

        self.result_text = ctk.CTkTextbox(
            result_section,
            width=Theme.INPUT_W,
            height=54,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),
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




    def _create_entry_row(self, parent, label_text, placeholder):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 7))

        ctk.CTkLabel(
            row,
            text=label_text,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT,
            width=Theme.LABEL_W,
            anchor="w",
        ).pack(side="left")

        entry = ctk.CTkEntry(
            row,
            width=Theme.INPUT_W + 80,
            height=Theme.INPUT_H,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),
            fg_color=Theme.INPUT_BG,
            border_color=Theme.INPUT_BORDER,
            corner_radius=8,
            placeholder_text=placeholder,
            placeholder_text_color="#999999",
            text_color=Theme.TEXT,
        )
        entry.pack(side="right")

        entry._entry.grid_configure(pady=(6, 2))
        if hasattr(entry, '_placeholder_label'):
            entry._placeholder_label.grid_configure(pady=(6, 2))

        return entry

    def _configure_combobox_style(self):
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
        self.option_add("*TCombobox*Listbox.font", (Theme.FONT_MEDIUM, 12))
        self.option_add("*TCombobox*Listbox.background", Theme.WHITE)
        self.option_add("*TCombobox*Listbox.foreground", Theme.TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", "#E0D4F0")
        self.option_add("*TCombobox*Listbox.selectForeground", Theme.TEXT)

    def _create_combo_row(self, parent, label_text):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 7))

        ctk.CTkLabel(
            row,
            text=label_text,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT,
            width=Theme.LABEL_W,
            anchor="w",
        ).pack(side="left")

        wrapper = ctk.CTkFrame(
            row,
            fg_color=Theme.INPUT_BG,
            corner_radius=8,
            width=Theme.INPUT_W + 80,
            height=Theme.INPUT_H,
            border_width=2,
            border_color=Theme.INPUT_BORDER,
        )
        wrapper.pack(side="right")
        wrapper.pack_propagate(False)

        combo = ttk.Combobox(
            wrapper,
            font=(Theme.FONT_MEDIUM, 12),
            state="readonly",
            style="Rounded.TCombobox",
        )
        combo.pack(fill="both", expand=True, padx=4, pady=4)

        return combo

    def _show_result(self, message: str, tag: str):
        color = self._tag_colors.get(tag, Theme.TEXT)
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", message)
        self.result_text.configure(text_color=color)
        self.result_text.configure(state="disabled")

    def listar_bases_datos(self):
        databases = self.controller.get_all_databases()
        if databases:
            self.combo_database['values'] = databases
        else:
            self._show_result("No hay bases de datos disponibles.", "error")

    def _on_database_change(self, event=None):
        """Se ejecuta al seleccionar la base de datos: limpia y carga perfiles."""
        self.combo_perfil.set("")
        self.combo_perfil["values"] = []
        self._show_result("Cargando perfiles admin...", "info")
        
        self.combo_permisos.set("")
        self.combo_permisos["values"] = []

        self.combo_database.config(state="disabled")
        self.combo_perfil.config(state="disabled")
        self.combo_permisos.config(state="disabled")
        self.process_button.configure(state="disabled")
        self.update_idletasks()

        db_name = self.combo_database.get()
        threading.Thread(target=self._cargar_perfiles_background, args=(db_name,), daemon=True).start()
                    
    def _cargar_perfiles_background(self, db_name):
        """Carga perfiles en segundo plano."""
        perfiles = self.controller.get_all_profiles_admin(db_name)
        self.after(0, self._on_perfiles_loaded, db_name, perfiles)

    def _on_perfiles_loaded(self, db_name, perfiles):
        """Callback cuando terminan de cargar los perfiles."""
        self.combo_database.config(state="readonly")
        self.combo_perfil.config(state="readonly")
        self.combo_permisos.config(state="readonly")
        self.process_button.configure(state="normal")

        if perfiles:
            self.combo_perfil["values"] = perfiles
            self._show_result(f"Perfiles obtenidos para {db_name}.", "success")
        else:
            self._show_result(f"No hay perfiles disponibles para {db_name}.", "error")

    def listar_perfiles(self):
        if not self.combo_database.get():
            self._show_result("Seleccione una base de datos primero.", "error")
            return
        self._on_database_change()

    def _on_perfil_change(self, event=None):
        """Se ejecuta al seleccionar el perfil: limpia y carga permisos."""
        self.combo_permisos.set("")
        self.combo_permisos["values"] = []
        self._show_result("Cargando permisos...", "info")
        
        self.combo_database.config(state="disabled")
        self.combo_perfil.config(state="disabled")
        self.combo_permisos.config(state="disabled")
        self.process_button.configure(state="disabled")
        self.update_idletasks()

        db_name = self.combo_database.get()
        perfil = self.combo_perfil.get().split(" - ")[0]
        threading.Thread(target=self._cargar_permisos_background, args=(db_name, perfil), daemon=True).start()

    def _cargar_permisos_background(self, db_name, perfil):
        """Carga permisos en segundo plano."""
        permisos = self.controller.get_all_permissions_admin(db_name, perfil)
        self.after(0, self._on_permisos_loaded, db_name, perfil, permisos)

    def _on_permisos_loaded(self, db_name, perfil, permisos):
        """Callback cuando terminan de cargar los permisos."""
        self.combo_database.config(state="readonly")
        self.combo_perfil.config(state="readonly")
        self.combo_permisos.config(state="readonly")
        self.process_button.configure(state="normal")

        perfil_description = self.combo_perfil.get().split(" - ")[1]

        if permisos:
            self.combo_permisos["values"] = permisos
            self._show_result(f"Permisos de {perfil_description} cargados.", "success")
        else:
            self._show_result(f"{perfil_description} sin permisos en {db_name}.", "error")

    def procesar_consulta(self):
        errors = []
        if not self.combo_database.get():
            errors.append("Seleccione base de datos")
        if not self.combo_perfil.get():
            errors.append("Seleccione un perfil")
        if not self.combo_permisos.get():
            errors.append("Seleccione un permiso")
        if not self.entry_usuario.get():
            errors.append("Ingrese el número de usuario")
        
        if errors:
            self._show_result("❌ " + "\n❌ ".join(errors), "error")
            return

        self.process_button.configure(text="Procesando...", state="disabled")
        self.bloquear_campos()
        self._show_result("Procesando...", "info")
        
        thread = threading.Thread(target=self._ejecutar_en_background, daemon=True)
        thread.start()

    def _ejecutar_en_background(self):
        database = self.combo_database.get()
        permiso_raw = self.combo_permisos.get()
        permiso_id = permiso_raw.split(" - ", 1)[0]  # extrae solo el ID
        usuario = self.entry_usuario.get()
        
        result = self.controller.admin_permission(
            database,
            usuario,   
            permiso_id 
        )
        success, message = result
        
        self.after(0, self._on_execution_complete, success, message)

    def _on_execution_complete(self, success: bool, message: str):
        self.process_button.configure(text="Procesar cambio", state="normal")
        self.desbloquear_campos()
        
        if success:
            self._show_result(f"✔ {message}", "success")
        else:
            self._show_result(f"✗ {message}", "error")
        
        self.focus_force()

    def bloquear_campos(self):
        self.entry_usuario.configure(state="disabled")
        self.combo_database.config(state="disabled")
        self.combo_perfil.config(state="disabled")
        self.combo_permisos.config(state="disabled")

    def validate_usuario(self, new_value):
        return new_value == "" or new_value.strip() != ""

    def limpiar_campos(self):
        self.combo_database.set('')
        self.combo_perfil.set('')
        self.combo_permisos.set('')
        self.entry_usuario.delete(0, "end")
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.configure(state="disabled")
        self.desbloquear_campos()

    def desbloquear_campos(self):
        self.entry_usuario.configure(state="normal")
        self.combo_database.config(state="readonly")
        self.combo_perfil.config(state="readonly")
        self.combo_permisos.config(state="readonly")

    def _copy_sql_to_clipboard(self):

        sql = (
            "DECLARE @Usuario VARCHAR(50) = 'JperezR';\n"
            "DECLARE @PermisoID INT = 00000;\n"
            "DECLARE @RolID INT;\n\n"

            "SELECT @RolID = RolID FROM USUARIOROL WHERE CodigoUsuario = @Usuario;\n\n"

            "IF @RolID IS NULL\n"
            "BEGIN\n"
            "    SELECT 'El usuario no tiene rol asignado' AS Mensaje;\n"
            "END\n"
            "ELSE IF EXISTS (\n"
            "    SELECT 1 FROM RolPermiso WHERE RolID = @RolID AND PermisoID = @PermisoID\n"
            ")\n"
            "BEGIN \n"
            "    UPDATE RolPermiso\n"
            "    SET Activo = 1, Mostrar = 1\n"
            "    WHERE RolID = @RolID  AND PermisoID = @PermisoID;\n"
            "    SELECT 'Permiso activado' AS Mensaje;\n"
            "END\n"
            "ELSE\n"
            "BEGIN\n"

            "    INSERT INTO RolPermiso (RolID, PermisoID, Activo, Mostrar)\n"
            "    VALUES (@RolID, @PermisoID, 1, 1);\n"
            "    SELECT 'Permiso agregado' AS Mensaje;\n"
            "END;\n"
        )

        try:
            self.clipboard_clear()
            self.clipboard_append(sql)
            self.update()
            ToastNotification.show_success(
                "Script copiado",
                "Se ha copiado el script de admin permisos al portapapeles."
            )
        except Exception as e:
            ToastNotification.show_error("Error", f"No se pudo copiar: {e}")

