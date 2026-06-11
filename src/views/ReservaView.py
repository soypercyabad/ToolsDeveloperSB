import tkinter as tk
from tkinter import ttk, filedialog, Menu
from views.components.ToastNotification import ToastNotification
from views.components.DataTable import DataTable
import customtkinter as ctk
from utils.helpers import Helpers
from tkcalendar import DateEntry
import threading
import ctypes
import os
from PIL import Image

from utils.theme import Theme
from utils.path import PathHelper
from utils.formatValueTable import format_value
from utils.ExcelExporter import ExcelExporter
from utils.validateVersion import ValidateVersion
from utils.scriptGenerator import SQLScriptGenerator
from utils.scriptsTemplate import ScriptsTemplate


class ReservaView(ctk.CTkToplevel):


    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Reserva Interactiva – Logs")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()
        self._results_data = []
        self._headers = []

        self.script_generator = SQLScriptGenerator(
            ScriptsTemplate.templatePROL(), self
        )

        Theme.load_custom_fonts()

        self.geometry("850x560")
        self._build_ui()
        self.after(100, self._center_window)

    def _center_window(self):
        Helpers.center_window(self)

    def _build_ui(self):
        self._configure_combobox_style()

        # ── HEADER ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="Logs Reserva Interactiva",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF",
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

        # ── CONTENT ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=(24, 0))

        # ── FORMULARIO (2 COLUMNAS) ──
        form_frame = ctk.CTkFrame(content, fg_color="transparent")
        form_frame.pack(fill="x", pady=(0, 20))

        # Columna 1 (Base datos, Origen)
        col1 = ctk.CTkFrame(form_frame, fg_color="transparent")
        col1.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Base datos
        row_bd = ctk.CTkFrame(col1, fg_color="transparent")
        row_bd.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            row_bd, text="Base datos", font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT, width=Theme.LABEL_W, anchor="w"
        ).pack(side="left")
        
        wrapper_bd = ctk.CTkFrame(
            row_bd, fg_color=Theme.INPUT_BG, corner_radius=8, width=Theme.INPUT_W, height=Theme.INPUT_H,
            border_width=2, border_color=Theme.INPUT_BORDER
        )
        wrapper_bd.pack(side="right")
        wrapper_bd.pack_propagate(False)
        
        dbs = self.controller.get_all_databases()
        self.combo_db = ttk.Combobox(
            wrapper_bd, font=(Theme.FONT_MEDIUM, 12), state="readonly", style="Rounded.TCombobox",
            values=dbs
        )
        if dbs:
            self.combo_db.set(dbs[0])
        self.combo_db.pack(fill="both", expand=True, padx=4, pady=4)

        # Origen
        row_origen = ctk.CTkFrame(col1, fg_color="transparent")
        row_origen.pack(fill="x")
        ctk.CTkLabel(
            row_origen, text="Origen", font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT, width=Theme.LABEL_W, anchor="w"
        ).pack(side="left")
        
        wrapper_origen = ctk.CTkFrame(
            row_origen, fg_color=Theme.INPUT_BG, corner_radius=8, width=Theme.INPUT_W, height=Theme.INPUT_H,
            border_width=2, border_color=Theme.INPUT_BORDER
        )
        wrapper_origen.pack(side="right")
        wrapper_origen.pack_propagate(False)
        self.combo_origen = ttk.Combobox(
            wrapper_origen, font=(Theme.FONT_MEDIUM, 12), state="readonly", style="Rounded.TCombobox",
            values=["Actual", "Histórico"]
        )
        self.combo_origen.set("Actual")
        self.combo_origen.pack(fill="both", expand=True, padx=4, pady=4)


        # Columna 2 (Campaña, Consultora)
        col2 = ctk.CTkFrame(form_frame, fg_color="transparent")
        col2.pack(side="left", fill="both", expand=True, padx=(10, 0))

        # Campaña
        row_camp = ctk.CTkFrame(col2, fg_color="transparent")
        row_camp.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            row_camp, text="Campaña", font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT, width=Theme.LABEL_W, anchor="w"
        ).pack(side="left")
        
        self.entry_campania = ctk.CTkEntry(
            row_camp, width=Theme.INPUT_W, height=Theme.INPUT_H, fg_color=Theme.INPUT_BG,
            border_color=Theme.INPUT_BORDER, border_width=2, corner_radius=8,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),
            text_color=Theme.TEXT, placeholder_text="Ej. 202602", placeholder_text_color="#999999"
        )
        self.entry_campania.pack(side="right")
        
        self.entry_campania._entry.grid_configure(pady=(6, 2))
        if hasattr(self.entry_campania, '_placeholder_label'):
            self.entry_campania._placeholder_label.grid_configure(pady=(6, 2))

        vcampaign = (self.register(self.validate_campaign), '%P')
        self.entry_campania._entry.configure(validate='key', validatecommand=vcampaign)

        # Consultora
        row_cons = ctk.CTkFrame(col2, fg_color="transparent")
        row_cons.pack(fill="x")
        ctk.CTkLabel(
            row_cons, text="Consultora", font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT, width=Theme.LABEL_W, anchor="w"
        ).pack(side="left")
        
        self.entry_consultora = ctk.CTkEntry(
            row_cons, width=Theme.INPUT_W, height=Theme.INPUT_H, fg_color=Theme.INPUT_BG,
            border_color=Theme.INPUT_BORDER, border_width=2, corner_radius=8,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),
            text_color=Theme.TEXT, placeholder_text="0012345", placeholder_text_color="#999999"
        )
        self.entry_consultora.pack(side="right")
        
        self.entry_consultora._entry.grid_configure(pady=(6, 2))
        if hasattr(self.entry_consultora, '_placeholder_label'):
            self.entry_consultora._placeholder_label.grid_configure(pady=(6, 2))

        vconsultora = (self.register(self.validate_consultora), '%P')
        self.entry_consultora._entry.configure(validate='key', validatecommand=vconsultora)

        # ── BOTÓN CONSULTAR ──
        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(0, 16))

        self.btn_search = ctk.CTkButton(
            btn_frame, text="Consultar logs",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=Theme.INPUT_H, width=200,
            command=self._search_logs
        )
        self.btn_search.pack(anchor="center")
        
        if hasattr(self.btn_search, '_text_label'):
            self.btn_search._text_label.grid_configure(pady=(4, 0))

        # ── BARRA RESULTADOS (con filtros Fecha y Limit) ──
        res_header_row = ctk.CTkFrame(content, fg_color="transparent")
        res_header_row.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            res_header_row, text="Resultados",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18), text_color=Theme.TEXT
        ).pack(side="left")

        right_res = ctk.CTkFrame(res_header_row, fg_color="transparent")
        right_res.pack(side="right")

        # Icono CSV a la derecha
        try:
            icon_csv_path = PathHelper.resource_path("images/icon/csv.png")
            pil_img_csv = Image.open(icon_csv_path)
            csv_img = ctk.CTkImage(light_image=pil_img_csv, dark_image=pil_img_csv, size=(18, 18))
        except Exception:
            csv_img = None

        self.btn_export = ctk.CTkButton(
            right_res, text="", image=csv_img,
            fg_color=Theme.GREEN_BTN, hover_color=Theme.GREEN_BTN_HOVER,
            width=Theme.INPUT_H, height=Theme.INPUT_H, corner_radius=8,
            command=self._export_to_csv
        )
        self.btn_export.pack(side="right", padx=(10, 0))

        # Combo Limit (en medio)
        wrapper_lim = ctk.CTkFrame(
            right_res, fg_color=Theme.INPUT_BG, corner_radius=8, width=70, height=Theme.INPUT_H,
            border_width=2, border_color=Theme.INPUT_BORDER
        )
        wrapper_lim.pack(side="right", padx=(10, 0))
        wrapper_lim.pack_propagate(False)

        self.combo_top = ttk.Combobox(
            wrapper_lim, font=(Theme.FONT_MEDIUM, 12), state="readonly", style="Rounded.TCombobox",
            values=["10", "25", "50", "100"]
        )
        self.combo_top.set("10")
        self.combo_top.pack(fill="both", expand=True, padx=4, pady=4)

        # DateEntry (a la izquierda de Limit)
        wrapper_fecha = ctk.CTkFrame(
            right_res, fg_color=Theme.INPUT_BG, corner_radius=8, width=125, height=Theme.INPUT_H,
            border_width=2, border_color=Theme.INPUT_BORDER
        )
        wrapper_fecha.pack(side="right")
        wrapper_fecha.pack_propagate(False)

        self.entry_fecha = DateEntry(
            wrapper_fecha, font=(Theme.FONT_MEDIUM, 12),
            date_pattern="y-mm-dd", background=Theme.PURPLE_HEADER,
            foreground='white', borderwidth=0
        )
        self.entry_fecha.pack(fill="both", expand=True, padx=4, pady=8)


        # ── FOOTER (Se empaqueta al fondo para que nunca se oculte) ──
        footer_row = ctk.CTkFrame(content, fg_color="transparent")
        footer_row.pack(side="bottom", fill="x")

        ctk.CTkLabel(
            footer_row, text="* Las consultas al histórico pueden demorar más de 2 minutos.",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.TEXT
        ).pack(side="left")

        self.status_label = ctk.CTkLabel(
            footer_row, text="",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=12),
            text_color=Theme.TEXT
        )
        self.status_label.pack(side="left", padx=(15, 0))

        ctk.CTkLabel(
            footer_row, text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE,
        ).pack(side="right")

        # ── TABLA ──
        self.table = DataTable(
            content,
            on_right_click=self._show_context_menu,
        )
        self.table.pack(fill="both", expand=True, pady=(0, 2))

    def validate_campaign(self, new_value):
        return new_value == "" or (new_value.isdigit() and len(new_value) <= 6)

    def validate_consultora(self, new_value):
        return new_value == "" or new_value.strip() != ""

    def _configure_combobox_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Rounded.TCombobox",
            fieldbackground=Theme.INPUT_BG, background=Theme.INPUT_BG,
            foreground=Theme.TEXT, arrowcolor=Theme.ARROW_COLOR,
            borderwidth=0, relief="flat", padding=(8, 5)
        )
        style.map(
            "Rounded.TCombobox",
            fieldbackground=[("readonly", Theme.INPUT_BG), ("disabled", "#D8D8D8")],
            foreground=[("readonly", Theme.TEXT), ("disabled", "#888888")],
            selectbackground=[("readonly", Theme.INPUT_BG)],
            selectforeground=[("readonly", Theme.TEXT)],
        )
        self.option_add("*TCombobox*Listbox.font", (Theme.FONT_MEDIUM, 12))
        self.option_add("*TCombobox*Listbox.background", Theme.INPUT_BG)
        self.option_add("*TCombobox*Listbox.foreground", Theme.TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", "#E0D4F0")
        self.option_add("*TCombobox*Listbox.selectForeground", Theme.TEXT)

    def _show_context_menu(self, event, row_values):
        menu = Menu(
            self, tearoff=0, bg=Theme.INPUT_BG, fg=Theme.TEXT,
            activebackground="#E0D4F0", activeforeground=Theme.TEXT,
            font=(Theme.FONT_REGULAR, 10), bd=1, relief="solid"
        )
        menu.add_command(label="Generar script SQL", command=lambda r=row_values: self._generate_script_from_row(r))
        menu.tk_popup(event.x_root, event.y_root)

    def _show_result(self, message: str, color: str):
        self.status_label.configure(text=message, text_color=color)

    def _export_to_csv(self):
        if not self._results_data:
            self._show_result("❌ No hay datos para exportar", "#D50260")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="reserva_logs.csv",
            title="Guardar archivo exportado",
            filetypes=[("CSV files", "*.csv"), ("Todos los archivos", "*.*")]
        )
        if not file_path:
            return
        directory = os.path.dirname(file_path)
        filename  = os.path.basename(file_path)
        success, result = ExcelExporter.export_rows_to_csv(
            self._headers, self._results_data, filename=filename, directory=directory
        )
        if success:
            self._show_result("✔ Archivo CSV exportado exitosamente", "#2E753A")
        else:
            self._show_result("❌ Error al exportar", "#D50260")

    def _validate(self):
        errors = []
        if not self.combo_db.get():
            errors.append("Seleccione base de datos")
        if not self.entry_campania.get():
            errors.append("Ingrese campaña")
        if not self.entry_consultora.get():
            errors.append("Ingrese consultora")
        if errors:
            self._show_result("❌ " + " | ".join(errors), "#D50260")
            return False
        return True

    def _search_logs(self):
        if not self._validate():
            return
        self.btn_search.configure(text="Buscando...", state="disabled")
        self._show_result("⏳ Buscando...", "#397BB3")
        threading.Thread(target=self._search_in_background, daemon=True).start()

    def _search_in_background(self):
        headers, data = self.controller.get_logs_consultora(
            self.combo_db.get(),
            self.entry_campania.get(),
            self.entry_consultora.get(),
            self.combo_top.get(),
            self.entry_fecha.get(),
            'A' if self.combo_origen.get() == 'Actual' else 'H'
        )
        self.after(0, self._on_data_loaded, headers, data)

    def _on_data_loaded(self, headers, data):
        self.btn_search.configure(text="Consultar logs", state="normal")
        if not data:
            self._headers = []
            self._results_data = []
            self.table.clear()
            self._show_result("❌ Sin resultados", "#D50260")
            # Diferir el toast para que no compita con el re-render de la tabla
            self.after(150, lambda: ToastNotification.show_warning(
                "Sin resultados", "No se encontraron registros para los filtros ingresados"
            ))
            return
        self._headers = headers
        self._results_data = [tuple(row) for row in data]
        count = len(data)
        self._show_result(f"✔ {count} registros encontrados", "#2E753A")
        self.table.load_data(headers, self._results_data)
        # Diferir el toast 150ms para que el render de la tabla termine primero
        self.after(150, lambda c=count: ToastNotification.show_success(
            "Completado", f"{c} registros encontrados"
        ))

    def _generate_script_from_row(self, row_values):
        data   = dict(zip(self._headers, row_values))
        script = self.script_generator.generate_script_prol(data)
        self.script_generator.copy_to_clipboard(script)
        self._show_result("📋 Script SQL generado y copiado", "#397BB3")
        
    def _copy_sql_to_clipboard(self):

        sql = (
            "-- Script generado por Reserva\n\n"

            "DECLARE @CAMPANIA      INT         = 202602;\n"
            "DECLARE @CONSULTORA    VARCHAR(20) = '00000000';\n"
            "DECLARE @TOP           INT         = 50;\n"
            "DECLARE @ORIGEN        CHAR(1)     = 'A'; -- A=Actual | H=Historico\n"
            "DECLARE @FECHA         DATE        = NULL;\n\n"

            "IF @ORIGEN = 'A'\n"
            "BEGIN\n"

            "    SELECT TOP (@TOP)\n"
            "        'Principal' AS Origen,\n"
            "        LV.FEC_INICIO AS FEC_VALIDACION,\n"
            "        L.OID_LOG,\n"
            "        L.MENSAJE_ERROR,\n"
            "        L.LINEAS_VALIDADAS,\n"
            "        L.COD_ZONA,\n"
            "        L.COD_CONSULTORA,\n"
            "        L.COD_PERIODO,\n"
            "        L.TIPOVALIDACION,\n"
            "        L.FEC_INICIO AS FEC_EJECUCION,\n"
            "        L.FEC_FIN,\n"
            "        LV.FECHAPROCESO,\n"
            "        LV.LISTA_CODVTA,\n"
            "        LV.LISTA_CANT,\n"
            "        LV.LISTA_INDRECUPERA,\n"
            "        LV.ESTADOCONSULTORA,\n"
            "        LV.MONTO_MINIMO,\n"
            "        LV.MONTO_MAXIMO\n"
            "    FROM PRL_LOG L WITH (NOLOCK)\n"
            "    INNER JOIN PRL_LOGVALIDACIONES LV WITH (NOLOCK)\n"
            "        ON LV.COD_CONSULTORA = L.COD_CONSULTORA\n"
            "        AND LV.PERIODO = L.COD_PERIODO\n"
            "        AND LV.FEC_INICIO BETWEEN\n"
            "            DATEADD(SECOND, -1, L.FEC_INICIO)\n"
            "            AND DATEADD(SECOND, 1, L.FEC_INICIO)\n"
            "    WHERE L.COD_PERIODO = @CAMPANIA\n"
            "        AND L.COD_CONSULTORA = @CONSULTORA\n"
            "        AND L.LINEAS_VALIDADAS > 0\n"
            "        AND (\n"
            "            @FECHA IS NULL\n"
            "            OR (\n"
            "                L.FEC_INICIO >= @FECHA\n"
            "                AND L.FEC_INICIO < DATEADD(DAY, 1, @FECHA)\n"
            "            )\n"
            "        )\n"
            "    ORDER BY L.FEC_INICIO DESC;\n"

            "END\n"
            "ELSE\n"
            "BEGIN\n"

            "    SELECT TOP (@TOP)\n"
            "        'Historica' AS Origen,\n"
            "        LV.FEC_INICIOLOG AS FEC_VALIDACION,\n"
            "        L.OID_LOG,\n"
            "        L.MENSAJE_ERROR,\n"
            "        L.LINEAS_VALIDADAS,\n"
            "        L.COD_ZONA,\n"
            "        L.COD_CONSULTORA,\n"
            "        L.COD_PERIODO,\n"
            "        L.TIPOVALIDACION,\n"
            "        L.FEC_INICIO AS FEC_EJECUCION,\n"
            "        L.FEC_FIN,\n"
            "        LV.FECHAPROCESO,\n"
            "        LV.LISTA_CODVTA,\n"
            "        LV.LISTA_CANT,\n"
            "        LV.LISTA_INDRECUPERA,\n"
            "        LV.ESTADOCONSULTORA,\n"
            "        LV.MONTO_MINIMO,\n"
            "        LV.MONTO_MAXIMO\n"
            "    FROM PRL_LOG_HISTORICO L WITH (NOLOCK)\n"
            "    INNER JOIN PRL_LOGVALIDACIONES_HIS LV WITH (NOLOCK)\n"
            "        ON LV.COD_CONSULTORA = L.COD_CONSULTORA\n"
            "        AND LV.PERIODO = L.COD_PERIODO\n"
            "        AND LV.FEC_INICIOLOG BETWEEN\n"
            "            DATEADD(SECOND, -1, L.FEC_INICIO)\n"
            "            AND DATEADD(SECOND, 1, L.FEC_INICIO)\n"
            "    WHERE L.COD_PERIODO = @CAMPANIA\n"
            "        AND L.COD_CONSULTORA = @CONSULTORA\n"
            "        AND L.LINEAS_VALIDADAS > 0\n"
            "        AND (\n"
            "            @FECHA IS NULL\n"
            "            OR (\n"
            "                L.FEC_INICIO >= @FECHA\n"
            "                AND L.FEC_INICIO < DATEADD(DAY, 1, @FECHA)\n"
            "            )\n"
            "        )\n"
            "    ORDER BY L.FEC_INICIO DESC;\n"

            "END\n"
        )

        try:
            self.clipboard_clear()
            self.clipboard_append(sql)
            self.update()

            ToastNotification.show_success(
                "Script copiado",
                "Se ha copiado el script de reserva al portapapeles."
            )

        except Exception as e:
            ToastNotification.show_error(
                "Error",
                f"No se pudo copiar: {e}"
            )