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

class CampaignView(ctk.CTkToplevel):
    """Vista de Bajar Campaña – diseño fiel al Figma."""


    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Bajar Campaña")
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

        self.geometry("440x450")
        self._build_ui()
        self.after(100, self._center_and_load)

    def _center_and_load(self):
        Helpers.center_window(self)
        self.listar_bases_datos()
        self.listar_periodos()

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
            text=f"Bajar Campaña - {server_label}",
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
        
        # Max campaigns label (Italic or regular but matches Figma which is italic-like)
        # Using italic if supported, otherwise regular
        ctk.CTkLabel(
            footer,
            text="*Max. solo 3 campañas desde el actual",
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=12, slant="italic"),
            text_color=Theme.TEXT,
            anchor="w",
        ).pack(side="left")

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

        # -- Periodo --
        self.combo_periodo = self._create_combo_row(content, "Periodo")

        # -- Consultora --
        self.entry_consultora = self._create_entry_row(content, "Consultora", "Ej. 0012345")
        vconsultora = (self.register(self.validate_consultora), '%P')
        self.entry_consultora._entry.configure(validate='key', validatecommand=vconsultora)

        # -- Campaña --
        self.entry_campana = self._create_entry_row(content, "Campaña", "Ej. 202602")
        vcampaign = (self.register(self.validate_campaign), '%P')
        self.entry_campana._entry.configure(validate='key', validatecommand=vcampaign)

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
        result_section.pack(fill="x", pady=(0, 0))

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
            width=Theme.INPUT_W,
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
            width=Theme.INPUT_W,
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

    def listar_periodos(self):
        self.periodos_ids = [1, 2, 3]
        self.periodos_nombres = ["Venta", "Primeros días facturación", "Último día"]
        if self.periodos_nombres:
            self.combo_periodo['values'] = self.periodos_nombres

    def procesar_consulta(self):
        errors = []
        if not self.combo_database.get():
            errors.append("Seleccione base de datos")
        if not self.combo_periodo.get():
            errors.append("Seleccione un periodo")
        if not self.entry_consultora.get():
            errors.append("Ingrese el número de consultora")
        if not self.entry_campana.get():
            errors.append("Ingrese la campaña")
        elif len(self.entry_campana.get()) != 6:
            errors.append("La campaña debe tener 6 dígitos")
        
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
        indice_periodo = self.combo_periodo.current()
        periodo = self.periodos_ids[indice_periodo]
        
        success, message = self.controller.down_campaign_cs(
            database, 
            self.entry_campana.get(), 
            self.entry_consultora.get(), 
            periodo
        )
        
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
        self.entry_consultora.configure(state="disabled")
        self.entry_campana.configure(state="disabled")
        self.combo_database.config(state="disabled")
        self.combo_periodo.config(state="disabled")

    def validate_consultora(self, new_value):
        return new_value == "" or new_value.strip() != ""

    def validate_campaign(self, new_value):
        return new_value == "" or (new_value.isdigit() and len(new_value) <= 6)

    def limpiar_campos(self):
        self.combo_database.set('')
        self.combo_periodo.set('')
        self.entry_consultora.delete(0, "end")
        self.entry_campana.delete(0, "end")
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.configure(state="disabled")
        self.desbloquear_campos()

    def desbloquear_campos(self):
        self.entry_consultora.configure(state="normal")
        self.entry_campana.configure(state="normal")
        self.combo_database.config(state="readonly")
        self.combo_periodo.config(state="readonly")

    def _copy_sql_to_clipboard(self):

        sql = (
            "-- Script generado por Bajar Campaña\n"
            "-- Periodo: Venta (ID=1)\n"
            "-- Periodo: Primeros dias de Facturación (ID=2)\n"
            "-- Periodo: Ultimo día de Facturación (ID=3)\n\n"

            "DECLARE @CODCONSULTORA  VARCHAR(20) = '00000000';\n"
            "DECLARE @CAMPANA        VARCHAR(8)  = '202602';\n"
            "DECLARE @PERIODO        INT         = 1;\n"
            "DECLARE @ZONAID         INT;\n"
            "DECLARE @DIASFALTANTES  INT;\n"
            "DECLARE @DIASCRONOGRAMA INT;\n\n"

            "-- Cambiar campaña\n"
            "EXEC up_changecampaign @CODCONSULTORA, @CAMPANA;\n\n"

            "-- Lógica de periodo\n"
            "IF @PERIODO = 1\n"
            "BEGIN\n"
            "    SET @DIASFALTANTES = 4;\n"
            "    SET @DIASCRONOGRAMA = 5;\n"
            "END\n"
            "ELSE IF @PERIODO = 3\n"
            "BEGIN\n"
            "    SET @DIASFALTANTES = 0;\n"
            "    SET @DIASCRONOGRAMA = 1;\n"
            "END\n\n"

            "IF @PERIODO IN (1, 3)\n"
            "BEGIN\n"

            "    UPDATE ods.cronograma\n"
            "    SET fechainiciofacturacion = CONVERT(VARCHAR(10), GETDATE() + @DIASFALTANTES, 121),\n"
            "        fechafinfacturacion    = CONVERT(VARCHAR(10), GETDATE() + @DIASFALTANTES, 121),\n"
            "        fechainiciorefacturacion = CONVERT(VARCHAR(10), GETDATE() + @DIASFALTANTES, 121),\n"
            "        fechafinrefacturacion  = CONVERT(VARCHAR(10), GETDATE() + @DIASFALTANTES, 121)\n"
            "    FROM ods.consultora c\n"
            "    INNER JOIN ods.zona z\n"
            "        ON z.zonaid = c.zonaid\n"
            "        AND z.regionid = c.regionid\n"
            "    INNER JOIN ods.cronograma cc\n"
            "        ON cc.zonaid = z.zonaid\n"
            "        AND cc.regionid = z.regionid\n"
            "    INNER JOIN ods.campania ccc\n"
            "        ON ccc.campaniaid = cc.campaniaid\n"
            "        AND ccc.codigo IN (@CAMPANA)\n"
            "    WHERE c.AutorizaPedido = 1\n"
            "        AND c.codigo IN (@CODCONSULTORA);\n\n"

            "    SET @ZONAID = (\n"
            "        SELECT TOP 1 c.zonaid\n"
            "        FROM ods.consultora c\n"
            "        INNER JOIN ods.zona z\n"
            "            ON z.zonaid = c.zonaid\n"
            "            AND z.regionid = c.regionid\n"
            "        INNER JOIN ods.cronograma cc\n"
            "            ON cc.zonaid = z.zonaid\n"
            "            AND cc.regionid = z.regionid\n"
            "        INNER JOIN ods.campania ccc\n"
            "            ON ccc.campaniaid = cc.campaniaid\n"
            "            AND ccc.codigo IN (@CAMPANA)\n"
            "        WHERE c.AutorizaPedido = 1\n"
            "            AND c.codigo IN (@CODCONSULTORA)\n"
            "    );\n\n"

            "    UPDATE dbo.ConfiguracionValidacionZona\n"
            "    SET diasduracioncronograma = @DIASCRONOGRAMA\n"
            "    WHERE zonaid = @ZONAID;\n"

            "END"
        )

        try:
            self.clipboard_clear()
            self.clipboard_append(sql)
            self.update()
            ToastNotification.show_success(
                "Script copiado",
                "Se ha copiado el script de bajar campaña al portapapeles."
            )
        except Exception as e:
            ToastNotification.show_error("Error", f"No se pudo copiar: {e}")

