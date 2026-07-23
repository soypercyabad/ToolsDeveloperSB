import tkinter as tk
from tkinter import ttk, filedialog, Menu
import customtkinter as ctk
from utils.helpers import Helpers
import threading
import os
from PIL import Image

from utils.theme import Theme
from utils.validateVersion import ValidateVersion
from utils.path import PathHelper
from utils.formatValueTable import format_value
from utils.ExcelExporter import ExcelExporter
from views.components.DataTable import DataTable
from views.components.ToastNotification import ToastNotification


class ContratosView(ctk.CTkToplevel):
    """Vista de Contratos Pendientes – usa el componente DataTable reutilizable."""

    HEADERS = ["Cod. Usuario", "Consultora ID", "Cod. Consultora", "Pago Contado"]

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Contratos Pendientes")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()
        self._results_data = []

        Theme.load_custom_fonts()

        self.geometry("700x490")
        self._build_ui()
        self.after(100, self._center_and_load)

    def _center_and_load(self):
        Helpers.center_window(self)
        self.listar_bases_datos()

    def _build_ui(self):
        self._configure_combobox_style()

        server_label = Helpers.get_text_server(self.controller.server) or self.controller.server
        server_label = server_label.split("(")[0].strip().split()[-1]

        # ── HEADER edge-to-edge ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"Contratos Pendientes - {server_label}",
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

        # ── FILA 1: BUSCADOR ──
        filtros_row = ctk.CTkFrame(content, fg_color="transparent")
        filtros_row.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            filtros_row,
            text="Base datos",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 16))

        wrapper_db = ctk.CTkFrame(
            filtros_row, fg_color=Theme.INPUT_BG, corner_radius=8, width=220, height=Theme.INPUT_H,
            border_width=2, border_color=Theme.INPUT_BORDER
        )
        wrapper_db.pack(side="left")
        wrapper_db.pack_propagate(False)

        self.combo_dbs = ttk.Combobox(
            wrapper_db, font=(Theme.FONT_MEDIUM, 12), state="readonly", style="Rounded.TCombobox"
        )
        self.combo_dbs.pack(fill="both", expand=True, padx=4, pady=4)

        self.btn_buscar = ctk.CTkButton(
            filtros_row, text="Buscar Consultoras",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=Theme.INPUT_H, width=180,
            command=self._search_contratos
        )
        self.btn_buscar.pack(side="right")

        # ── LÍNEA SEPARADORA SUAVE ──
        ctk.CTkFrame(content, height=2, fg_color="#DFDFDF").pack(fill="x", pady=(0, 12))

        # ── FILA 2: HEADER DE RESULTADOS ──
        res_header_row = ctk.CTkFrame(content, fg_color="transparent")
        res_header_row.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            res_header_row,
            text="Resultados",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT
        ).pack(side="left")

        # Controles derechos (Limit y CSV)
        right_res = ctk.CTkFrame(res_header_row, fg_color="transparent")
        right_res.pack(side="right")

        # Icono CSV
        try:
            icon_path = PathHelper.resource_path("images/icon/csv.png")
            pil_img = Image.open(icon_path)
            csv_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(18, 18))
        except Exception:
            csv_img = None

        ctk.CTkButton(
            right_res, text="", image=csv_img,
            fg_color=Theme.GREEN_BTN, hover_color=Theme.GREEN_BTN_HOVER,
            width=Theme.INPUT_H, height=Theme.INPUT_H, corner_radius=8,
            command=self._export_to_csv
        ).pack(side="right", padx=(10, 0))

        wrapper_lim = ctk.CTkFrame(
            right_res, fg_color=Theme.INPUT_BG, corner_radius=8, width=70, height=Theme.INPUT_H,
            border_width=2, border_color=Theme.INPUT_BORDER
        )
        wrapper_lim.pack(side="right")
        wrapper_lim.pack_propagate(False)

        self.combo_limit = ttk.Combobox(
            wrapper_lim, font=(Theme.FONT_MEDIUM, 12), state="readonly", style="Rounded.TCombobox",
            values=["10", "20", "50"]
        )
        self.combo_limit.set("10")
        self.combo_limit.pack(fill="both", expand=True, padx=4, pady=4)
        self.combo_limit.bind("<<ComboboxSelected>>", self._on_limit_change)

        # ── FOOTER (empacado antes que la tabla para no ser ocultado por expand) ──
        footer_row = ctk.CTkFrame(content, fg_color="transparent")
        footer_row.pack(side="bottom", fill="x")

        self.status_label = ctk.CTkLabel(
            footer_row, text="",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.TEXT
        )
        self.status_label.pack(side="left")

        ctk.CTkLabel(
            footer_row, text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE,
        ).pack(side="right")

        # ── TABLA (componente reutilizable DataTable) ──
        self.table = DataTable(
            content,
            on_right_click=self._show_context_menu,
            h_scroll=False
        )
        self.table.pack(fill="both", expand=True, pady=(0, 8))

    # ════════════════════════════════════════════════════════
    #  Helper: estilo de combobox
    # ════════════════════════════════════════════════════════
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
            padding=(8, 5)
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

    # ════════════════════════════════════════════════════════
    #  LÓGICA DE TABLA
    # ════════════════════════════════════════════════════════
    def _redraw_table(self):
        """Aplica el límite de filas y recarga la DataTable."""
        limit_str = self.combo_limit.get()
        limit = int(limit_str) if limit_str.isdigit() else 10
        data_to_show = self._results_data[:limit]
        self.table.load_data(self.HEADERS, data_to_show)

    def _on_limit_change(self, event=None):
        self._redraw_table()

    # ════════════════════════════════════════════════════════
    #  MENÚ CONTEXTUAL (clic derecho)
    # ════════════════════════════════════════════════════════
    def _show_context_menu(self, event, row_values, col_idx=None):
        menu = Menu(
            self, tearoff=0,
            bg=Theme.INPUT_BG,
            fg=Theme.TEXT,
            activebackground="#E0D4F0",
            activeforeground=Theme.TEXT,
            font=(Theme.FONT_REGULAR, 10),
            bd=1,
            relief="solid"
        )

        # Los valores vienen como tupla — asignamos cabeceras para el copiado completo
        vals_list = list(row_values)
        if col_idx is not None and 0 <= col_idx < len(vals_list):
            cell_value = vals_list[col_idx]
        else:
            cell_value = vals_list[0] if vals_list else ""

        menu.add_command(label="Copiar valor", command=lambda: self._copy_cell(cell_value))

        headers_text = "\t".join(self.HEADERS)
        row_text = "\t".join(str(v) for v in vals_list)
        full_text = f"{headers_text}\n{row_text}"
        menu.add_command(label="Copiar fila", command=lambda: self._copy_cell(full_text))

        menu.tk_popup(event.x_root, event.y_root)

    def _copy_cell(self, value):
        self.clipboard_clear()
        self.clipboard_append(str(value))
        self._show_result("📋 Copiado al portapapeles", "#397BB3")

    def _show_result(self, message: str, color: str):
        self.status_label.configure(text=message, text_color=color)

    # ════════════════════════════════════════════════════════
    #  BACKEND LOGIC
    # ════════════════════════════════════════════════════════
    def listar_bases_datos(self):
        databases = self.controller.get_all_databases()
        if databases:
            self.combo_dbs["values"] = databases
        else:
            self._show_result("❌ No hay bases de datos disponibles.", "#D50260")

    def _search_contratos(self):
        dbname = self.combo_dbs.get()
        if not dbname:
            self._show_result("❌ Seleccione una base de datos", "#D50260")
            return

        self.btn_buscar.configure(text="Buscando...", state="disabled")
        self._show_result("⏳ Buscando consultoras...", "#397BB3")

        thread = threading.Thread(target=self._search_in_background, args=(dbname,), daemon=True)
        thread.start()

    def _search_in_background(self, dbname):
        result = self.controller.listar_consultoras_contratos(dbname)
        self.after(0, self._on_data_loaded, result)

    def _on_data_loaded(self, result):
        self.btn_buscar.configure(text="Buscar Consultoras", state="normal")

        if not result.get("is_valid", False):
            err_msg = result.get("error_message", "Error desconocido")
            self._show_result(f"❌ {err_msg}", "#D50260")
            self.table.load_data([], [])
            return

        data = result.get("consultoras", [])
        self._results_data = [tuple(row) for row in data]
        self._show_result(f"✔ {len(data)} consultoras encontradas", "#2E753A")
        self._redraw_table()

    # ════════════════════════════════════════════════════════
    #  EXPORTACIÓN CSV
    # ════════════════════════════════════════════════════════
    def _export_to_csv(self):
        if not self._results_data:
            self._show_result("❌ No hay datos para exportar", "#D50260")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile="contratos_pendientes.csv",
            title="Guardar archivo exportado",
            filetypes=[("CSV files", "*.csv"), ("Todos los archivos", "*.*")]
        )
        if not file_path:
            return

        success, result = ExcelExporter.export_rows_to_csv(
            self.HEADERS, self._results_data,
            filename=os.path.basename(file_path),
            directory=os.path.dirname(file_path)
        )
        if success:
            self._show_result("✔ Archivo exportado exitosamente a Excel/CSV", "#2E753A")
        else:
            self._show_result("❌ Hubo un error al exportar", "#D50260")

    def _copy_sql_to_clipboard(self):
        
        sql = (
            "-- Script generado por Contratos Pendientes\n"
            ";WITH ContratosPendientes AS (\n"
            "    SELECT\n"
            "        CLV.ContratoLegalVersionID,\n"
            "        CL.Codigo\n"
            "    FROM ContratoLegal CL\n"
            "    INNER JOIN ContratoLegalVersion CLV\n"
            "        ON CL.ContratoLegalID = CLV.ContratoLegalID\n"
            "    WHERE CL.Activo = 1\n"
            "        AND CLV.Activo = 1\n"
            ")\n"
            "SELECT DISTINCT TOP (50)\n"
            "    U.CodigoUsuario AS [Cod. Usuario],\n"
            "    C.ConsultoraID,\n"
            "    C.Codigo AS [Cod. Consultora],\n"
            "    C.PagoContado AS [Pago Contado]\n"
            "FROM ods.Consultora C\n"
            "INNER JOIN Usuario U\n"
            "    ON U.CodigoConsultora = C.Codigo\n"
            "LEFT JOIN ConsultoraCCI CCI\n"
            "    ON C.Codigo = CCI.CodigoConsultora\n"
            "INNER JOIN ContratosPendientes CP\n"
            "    ON 1 = 1\n"
            "LEFT JOIN ContratoLegalConsultora CLC\n"
            "    ON CLC.ContratoLegalVersionID = CP.ContratoLegalVersionID\n"
            "    AND CLC.ConsultoraID = C.ConsultoraID\n"
            "WHERE C.AutorizaPedido = 1\n"
            "    AND U.Bloqueado = 0\n"
            "    AND CLC.ConsultoraID IS NULL\n"
            "    AND NOT (\n"
            "        (ISNULL(CCI.CodigoConsultora, '') = '' AND CP.Codigo = 'Contrato_MTO')\n"
            "        OR (C.PagoContado = 1 AND CP.Codigo = 'ContratoSB_CV')\n"
            "        OR (C.PagoContado = 0 AND CP.Codigo = 'ContratoSB_PC')\n"
            "    )\n"
            "    AND (\n"
            "        EXISTS (\n"
            "            SELECT 1\n"
            "            FROM ContratoLegalConsultora\n"
            "            WHERE ConsultoraID = C.ConsultoraID\n"
            "        )\n"
            "        OR EXISTS (\n"
            "            SELECT 1\n"
            "            FROM Contrato\n"
            "            WHERE ConsultoraID = C.ConsultoraID\n"
            "        )\n"
            "        OR EXISTS (\n"
            "            SELECT 1\n"
            "            FROM ConsultoraCCI_Contrato\n"
            "            WHERE ConsultoraID = C.ConsultoraID\n"
            "        )\n"
            "    )\n"
            "ORDER BY U.CodigoUsuario;\n"
        )

        try:
            self.clipboard_clear()
            self.clipboard_append(sql)
            self.update()
            ToastNotification.show_success(
                "Script copiado",
                "Se ha copiado el script de contratos pendientes al portapapeles."
            )
        except Exception as e:
            ToastNotification.show_error("Error", f"No se pudo copiar: {e}")

