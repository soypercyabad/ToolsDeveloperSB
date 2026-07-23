import tkinter as tk
from tkinter import ttk, font as tkfont, filedialog
from views.components.ToastNotification import ToastNotification
import customtkinter as ctk
from utils.helpers import Helpers
import threading
import ctypes
import os

from utils.theme import Theme
from utils.validateVersion import ValidateVersion
from utils.path import PathHelper
from utils.formatValueTable import format_value
from views.components.DataTable import DataTable


class OfertaFinalView(ctk.CTkToplevel):
    """Validador de Oferta Final – Upselling (CustomTkinter + Tabs Figma)."""

    _TAB_ACTIVE       = "#D9CCE8"
    _TAB_INACTIVE     = "#F5F5F5"

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Validador de Oferta Final - Upselling")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()

        self._tab_data = {"tab1": None, "tab2": None}

        Theme.load_custom_fonts()

        self.geometry("960x560")
        self._build_ui()
        self.after(100, self._center_window)

    def _center_window(self):
        Helpers.center_window(self)

    # ════════════════════════════════════════════════════════
    #  UI MAIN
    # ════════════════════════════════════════════════════════
    def _build_ui(self):
        self._configure_combobox_style()

        server_label = Helpers.get_text_server(self.controller.server) or self.controller.server
        server_label = server_label.split("(")[0].strip().split()[-1]

        # ── HEADER ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", padx=0, pady=(0, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text=f"Oferta Final – Upselling - {server_label}",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF",
        ).pack(side="left", padx=24, pady=(10, 4))

        # ── CONTENT ──
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=20, pady=(16, 0))

        # ── FOOTER (Pack first with side=bottom to anchor it) ──
        footer_row = ctk.CTkFrame(self.content, fg_color="transparent")
        footer_row.pack(side="bottom", fill="x", padx=12, pady=(0,8))

        # Status y versión
        self.status_label = ctk.CTkLabel(
            footer_row, text="",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=12), text_color=Theme.TEXT
        )
        self.status_label.pack(side="left")

        ctk.CTkLabel(
            footer_row, text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE if hasattr(Theme, "FG_TITLE") else Theme.TEXT,
        ).pack(side="right", padx=(0, 12))

        # ── TABVIEW (real CTkTabview estilizado Figma) ──
        self.tabview = ctk.CTkTabview(
            self.content,
            fg_color="transparent",
            segmented_button_fg_color="#FFFFFF",
            segmented_button_selected_color="#E2D3F5",
            segmented_button_selected_hover_color="#D0C0E5",
            segmented_button_unselected_color="#FFFFFF",
            segmented_button_unselected_hover_color="#F5F5F5",
            text_color=Theme.TEXT,
            text_color_disabled="#999999",
            corner_radius=8,
            border_width=0,
        )
        # Pack AFTER footer with expand=True will fill the remaining central space
        self.tabview.pack(fill="both", expand=True, pady=(0, 0))

        # Personalizar font y pill shape del segment button
        try:
            self.tabview._segmented_button.configure(
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
                corner_radius=20
            )
            # Asegurar padding interno en los botones del nav
            self.tabview._segmented_button.grid_configure(ipady=4)
        except Exception:
            pass

        tab1 = self.tabview.add("Listar consultoras")
        tab2 = self.tabview.add("Consultar Status")
        self.tabview.set("Listar consultoras")

        self._build_tab1(tab1)
        self._build_tab2(tab2)

        self.after(200, self._load_databases)

    # ════════════════════════════════════════════════════════
    #  TAB 1 – Listar Consultoras
    # ════════════════════════════════════════════════════════
    def _build_tab1(self, parent):

        # ── INPUTS ──
        inputs_row = ctk.CTkFrame(parent, fg_color="transparent")
        inputs_row.pack(pady=(20, 12), anchor="center")

        ctk.CTkLabel(inputs_row, text="Base datos",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 12))

        wrapper_db1 = ctk.CTkFrame(inputs_row, fg_color=Theme.INPUT_BG, corner_radius=8,
            width=200, height=Theme.INPUT_H, border_width=2, border_color=Theme.INPUT_BORDER)
        wrapper_db1.pack(side="left", padx=(0, 32))
        wrapper_db1.pack_propagate(False)
        self.combo_dbs_tab1 = ttk.Combobox(wrapper_db1, font=(Theme.FONT_MEDIUM, 12),
            state="readonly", style="Rounded.TCombobox")
        self.combo_dbs_tab1.pack(fill="both", expand=True, padx=4, pady=4)
        self.combo_dbs_tab1.bind("<<ComboboxSelected>>", self._trigger_segment_loading)

        ctk.CTkLabel(inputs_row, text="Campaña",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 12))

        self.campania_tab1 = ctk.CTkEntry(inputs_row, width=160, height=Theme.INPUT_H,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),
            placeholder_text="Ej. 202602",
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER,
            border_width=2, corner_radius=8, text_color=Theme.TEXT)
        self.campania_tab1.pack(side="left", padx=(0, 32))
        self.campania_tab1.bind("<KeyRelease>", self._trigger_segment_loading)

        ctk.CTkLabel(inputs_row, text="Segmento",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 12))

        wrapper_seg = ctk.CTkFrame(inputs_row, fg_color=Theme.INPUT_BG, corner_radius=8,
            width=200, height=Theme.INPUT_H, border_width=2, border_color=Theme.INPUT_BORDER)
        wrapper_seg.pack(side="left")
        wrapper_seg.pack_propagate(False)
        self.combo_segmento = ttk.Combobox(wrapper_seg, font=(Theme.FONT_MEDIUM, 12),
            state="readonly", style="Rounded.TCombobox")
        self.combo_segmento.pack(fill="both", expand=True, padx=4, pady=4)

        # ── Ajustes de placeholder y paddings ──
        self.campania_tab1._entry.grid_configure(pady=(6, 2))
        if hasattr(self.campania_tab1, '_placeholder_label'):
            self.campania_tab1._placeholder_label.grid_configure(pady=(6, 2))

        vcampaign1 = (self.register(self.validate_campaign), '%P')
        self.campania_tab1._entry.configure(validate='key', validatecommand=vcampaign1)

        # ── BOTÓN ──
        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(pady=(4, 16), anchor="center")

        self.btn_buscar_consultoras = ctk.CTkButton(
            btn_row, text="Buscar Consultoras",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=Theme.INPUT_H, width=220,
            command=self._buscar_consultoras)
        self.btn_buscar_consultoras.pack()
        if hasattr(self.btn_buscar_consultoras, '_text_label'):
            self.btn_buscar_consultoras._text_label.grid_configure(pady=(4, 0))

        # ── RESULTADOS HEADER ──
        res_header = ctk.CTkFrame(parent, fg_color="transparent")
        res_header.pack(fill="x", pady=(0, 4))

        ctk.CTkLabel(res_header, text="Resultados",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.TEXT
        ).pack(side="left")

        right_controls = ctk.CTkFrame(res_header, fg_color="transparent")
        right_controls.pack(side="right")

        try:
            from PIL import Image
            icon_path = PathHelper.resource_path("images/icon/csv.png")
            pil_img = Image.open(icon_path)
            csv_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(18, 18))
        except Exception:
            csv_img = None

        ctk.CTkButton(right_controls, text="", image=csv_img,
            fg_color=Theme.GREEN_BTN, hover_color=Theme.GREEN_BTN_HOVER,
            width=Theme.INPUT_H, height=Theme.INPUT_H, corner_radius=8,
            command=self._export_tab1).pack(side="right", padx=(8, 0))

        wrapper_lim = ctk.CTkFrame(right_controls, fg_color=Theme.INPUT_BG, corner_radius=8,
            width=70, height=Theme.INPUT_H, border_width=2, border_color=Theme.INPUT_BORDER)
        wrapper_lim.pack(side="right")
        wrapper_lim.pack_propagate(False)
        self.combo_limit_tab1 = ttk.Combobox(wrapper_lim, font=(Theme.FONT_MEDIUM, 11),
            state="readonly", style="Rounded.TCombobox", values=["10", "20", "50", "100"])
        self.combo_limit_tab1.set("10")
        self.combo_limit_tab1.pack(fill="both", expand=True, padx=4, pady=4)

        # ── DATATABLE ──
        # El contenedor de la tabla es results_tab1_box. Le damos alto fijo.
        self.results_tab1_box = ctk.CTkFrame(parent, fg_color="transparent", height=220)
        self.results_tab1_box.pack(fill="both", expand=True, pady=(0, 4))
        self.results_tab1_box.pack_propagate(False)  # Evita que el contenedor enccoja/crezca

        self.table_tab1 = DataTable(
            self.results_tab1_box, 
            h_scroll=False,
            on_right_click=lambda ev, row, col_idx=None: self._show_context_menu(ev, row, self.table_tab1.headers, col_idx)
        )
        self.table_tab1.pack(fill="both", expand=True)

    # ════════════════════════════════════════════════════════
    #  TAB 2 – Consultar Status
    # ════════════════════════════════════════════════════════
    def _build_tab2(self, parent):

        # ── INPUTS ──
        inputs_row = ctk.CTkFrame(parent, fg_color="transparent")
        inputs_row.pack(pady=(20, 12), anchor="center")

        ctk.CTkLabel(
            inputs_row, text="Base datos",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), 
            text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 12))

        wrapper_db2 = ctk.CTkFrame(
            inputs_row, fg_color=Theme.INPUT_BG, corner_radius=8,
            width=200, height=Theme.INPUT_H, border_width=2, border_color=Theme.INPUT_BORDER
        )
        wrapper_db2.pack(side="left", padx=(0, 32))
        wrapper_db2.pack_propagate(False)

        self.combo_dbs_tab2 = ttk.Combobox(
            wrapper_db2, font=(Theme.FONT_MEDIUM, 13),
            state="readonly", style="Rounded.TCombobox"
        )
        self.combo_dbs_tab2.pack(fill="both", expand=True, padx=4, pady=4)

        ctk.CTkLabel(inputs_row, text="Campaña",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 12))

        self.campania_tab2 = ctk.CTkEntry(inputs_row, width=160, height=Theme.INPUT_H,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),
            placeholder_text="Ej. 202602",
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER,
            border_width=2, corner_radius=8, text_color=Theme.TEXT)
        self.campania_tab2.pack(side="left", padx=(0, 32))

        ctk.CTkLabel(inputs_row, text="Consultora",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 12))

        self.consultora_entry = ctk.CTkEntry(inputs_row, width=160, height=Theme.INPUT_H,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),
            placeholder_text="Ej. 0012345",
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER,
            border_width=2, corner_radius=8, text_color=Theme.TEXT)
        self.consultora_entry.pack(side="left")

        # ── Ajustes de placeholder y paddings ──
        for entry in [self.campania_tab2, self.consultora_entry]:
            entry._entry.grid_configure(pady=(6, 2))
            if hasattr(entry, '_placeholder_label'):
                entry._placeholder_label.grid_configure(pady=(6, 2))

        vcampaign2 = (self.register(self.validate_campaign), '%P')
        self.campania_tab2._entry.configure(validate='key', validatecommand=vcampaign2)

        vconsultora = (self.register(self.validate_consultora), '%P')
        self.consultora_entry._entry.configure(validate='key', validatecommand=vconsultora)

        # ── BOTÓN ──
        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(pady=(4, 16), anchor="center")

        self.btn_consultar = ctk.CTkButton(
            btn_row, text="Consultar Status",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=Theme.INPUT_H, width=220,
            command=self._consultar_status)
        self.btn_consultar.pack()
        if hasattr(self.btn_consultar, '_text_label'):
            self.btn_consultar._text_label.grid_configure(pady=(4, 0))

        # ── INFO BAR ──
        self.info_bar = ctk.CTkFrame(parent, fg_color=Theme.INPUT_BG,
            border_color=Theme.PURPLE_HEADER, border_width=2, corner_radius=8, height=40)
        self.info_bar.pack(fill="x", pady=(0, 10))
        self.info_bar.pack_propagate(False)

        self.lbl_meta = ctk.CTkLabel(self.info_bar, text="Monto Meta $: —",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13), text_color=Theme.TEXT)
        self.lbl_meta.pack(side="left", padx=(16, 0), expand=True)

        self.lbl_participa = ctk.CTkLabel(self.info_bar, text="Participando: —",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13), text_color=Theme.TEXT)
        self.lbl_participa.pack(side="left", expand=True)

        self.lbl_upselling = ctk.CTkLabel(self.info_bar, text="Upselling: —",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13), text_color=Theme.TEXT)
        self.lbl_upselling.pack(side="left", padx=(0, 16), expand=True)

        # ── SCROLL AREA para múltiples DataTables ──
        self.scroll_area = ctk.CTkScrollableFrame(
            parent, fg_color="transparent", corner_radius=0)
        self.scroll_area.pack(fill="both", expand=True, pady=(0, 4))

        self.table_reserva = self._create_data_table(self.scroll_area, "Información de Reserva", h_scroll=True)
        self.table_popup = self._create_data_table(self.scroll_area, "Información Popup", h_scroll=True)
        self.table_premio = self._create_data_table(self.scroll_area, "Premios de Oferta Final", h_scroll=True)
        self.table_rango = self._create_data_table(self.scroll_area, "Rango de Monto", h_scroll=False)

    def _create_data_table(self, parent, title, h_scroll=True):
        """Crea un label de título y su DataTable nativo inmediatamente debajo."""
        ctk.CTkLabel(parent, text=title,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14), text_color=Theme.TEXT
        ).pack(anchor="w", pady=(8, 4))
        
        # Le damos un contenedor de alto fijo a cada tabla dentro del scrollable frame principal
        if title == "Información Popup" or title == "Información de Reserva":
            wrapper = ctk.CTkFrame(parent, fg_color="transparent", height=120)
        else:
            wrapper = ctk.CTkFrame(parent, fg_color="transparent", height=180)
            
        wrapper.pack(fill="x", pady=(0, 12))
        wrapper.pack_propagate(False) # Bloquear tamaño fijo

        table = DataTable(
            wrapper, h_scroll=h_scroll,
            on_right_click=lambda ev, row, col_idx=None: self._on_subtable_right_click(ev, row, title, col_idx)
        )
        table.pack(fill="both", expand=True)
        return table

    # ════════════════════════════════════════════════════════
    #  COMBOBOX STYLE
    # ════════════════════════════════════════════════════════
    def _configure_combobox_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Rounded.TCombobox",
            fieldbackground=Theme.INPUT_BG, background=Theme.INPUT_BG,
            foreground=Theme.TEXT, arrowcolor=Theme.ARROW_COLOR,
            borderwidth=0, relief="flat", padding=(8, 5))
        style.map("Rounded.TCombobox",
            fieldbackground=[("readonly", Theme.INPUT_BG), ("disabled", "#D8D8D8")],
            foreground=[("readonly", Theme.TEXT), ("disabled", "#888888")],
            selectbackground=[("readonly", Theme.INPUT_BG)],
            selectforeground=[("readonly", Theme.TEXT)])
        self.option_add("*TCombobox*Listbox.font", (Theme.FONT_MEDIUM, 11))
        self.option_add("*TCombobox*Listbox.background", Theme.INPUT_BG)
        self.option_add("*TCombobox*Listbox.foreground", Theme.TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", "#E0D4F0")
        self.option_add("*TCombobox*Listbox.selectForeground", Theme.TEXT)

    # ════════════════════════════════════════════════════════
    #  DATABASE LOADING
    # ════════════════════════════════════════════════════════
    def _load_databases(self):
        try:
            database_list = self.controller.get_all_databases()
            self.combo_dbs_tab1['values'] = database_list
            self.combo_dbs_tab2['values'] = database_list
            if not database_list:
                ToastNotification.show_error("Error", "No hay bases de datos disponibles.")
                self.focus_force()
        except Exception:
            pass

    # ════════════════════════════════════════════════════════
    #  TAB 1 LOGIC – Listar Consultoras
    # ════════════════════════════════════════════════════════
    def _trigger_segment_loading(self, event=None):
        val = self.campania_tab1.get().strip()
        if len(val) == 6 and val.isdigit():
            dbname = self.combo_dbs_tab1.get()
            if dbname:
                self.combo_segmento.set("Cargando...")
                self.combo_segmento['values'] = []
                self._show_status("⏳ Obteniendo segmentos...", "#397BB3")
                thread = threading.Thread(target=self._run_segmentos, args=(dbname, val), daemon=True)
                thread.start()

    def _run_segmentos(self, dbname, campania):
        segmentos = self.controller.get_all_segmentos(dbname, campania)
        self.after(0, self._on_segmentos_loaded, dbname, segmentos)

    def _on_segmentos_loaded(self, db_name, segmentos):
        self.combo_segmento.set("")
        if segmentos:
            self.combo_segmento['values'] = segmentos
            self._show_status(f"✔ Segmentos cargados ({len(segmentos)} registros).", Theme.GREEN_BTN)
            ToastNotification.show_success("Éxito", f"Segmentos cargados para {db_name}")
        else:
            self.combo_segmento['values'] = []
            self._show_status("⚠ No hay segmentos activos (0 registros).", "#D50260")
            ToastNotification.show_warning("Aviso", "No se encontraron segmentos activos.")

    def _buscar_consultoras(self):
        dbname = self.combo_dbs_tab1.get()
        campania = self.campania_tab1.get().strip()
        segmento = self.combo_segmento.get()
        limit_str = self.combo_limit_tab1.get()

        if not dbname or not campania or not segmento:
            ToastNotification.show_warning("Campos vacíos", "Llene Base de Datos, Campaña y Segmento para buscar.")
            return

        cantidad = int(limit_str) if limit_str.isdigit() else 10
        try:
            segmento_val = int(segmento.split(" - ")[0].strip())
        except (ValueError, IndexError):
            ToastNotification.show_warning("Segmento inválido", "El segmento seleccionado no es válido.")
            return

        self.btn_buscar_consultoras.configure(state="disabled")
        self._show_status("⏳ Buscando consultoras...", "#397BB3")
        
        thread = threading.Thread(target=self._run_cargar_consultoras, args=(dbname, segmento_val, cantidad), daemon=True)
        thread.start()

    def _run_cargar_consultoras(self, dbname, segmento_id, cantidad):
        consultoras = self.controller.get_all_consultoras(dbname, segmento_id, cantidad)
        self.after(0, self._on_consultoras_loaded, consultoras)

    def _on_consultoras_loaded(self, consultoras):
        self.btn_buscar_consultoras.configure(state="normal")
        if consultoras:
            headers = ["Cod. Usuario", "Cod. Consultora", "Segmento ID", "Meta"]
            # Convertimos la tupla/lista en un simple listado para el loader, formateamos y agregamos el símbolo de moneda a la Meta
            formatted = []
            for row in consultoras:
                row_list = [format_value(val) for val in row]
                if len(row_list) > 3 and row_list[3] != "NULL":
                    row_list[3] = f"$ {row_list[3]}"
                formatted.append(row_list)
            self.table_tab1.load_data(headers, formatted)
            self._show_status(f"✔ Búsqueda completada ({len(consultoras)} registros).", Theme.GREEN_BTN)
            ToastNotification.show_success("Éxito", f"{len(consultoras)} consultoras listadas.")
        else:
            self.table_tab1.load_data([], [])
            self._show_status("⚠ No se encontraron resultados (0 registros).", "#D50260")
            ToastNotification.show_warning("Aviso", "No se encontraron consultoras.")

    def _export_tab1(self):
        if not hasattr(self, 'table_tab1') or not self.table_tab1.data:
            ToastNotification.show_warning("Sin datos", "No hay datos para exportar")
            return
            
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="consultoras_upselling.csv",
            title="Guardar archivo exportado",
            filetypes=[("CSV files", "*.csv"), ("Todos los archivos", "*.*")]
        )
        if not file_path:
            return

        from utils.ExcelExporter import ExcelExporter
        success, result = ExcelExporter.export_rows_to_csv(
            self.table_tab1.headers, self.table_tab1.data,
            filename=os.path.basename(file_path),
            directory=os.path.dirname(file_path)
        )
        if success:
            ToastNotification.show_success("Exportado", "Archivo exportado exitosamente.")
        else:
            ToastNotification.show_error("Error", f"Fallo al exportar: {result}")

    # ════════════════════════════════════════════════════════
    #  TAB 2 LOGIC – Consultar Status
    # ════════════════════════════════════════════════════════
    def _consultar_status(self):
        codconsultora = self.consultora_entry.get().strip()
        campania = self.campania_tab2.get().strip()
        dbname = self.combo_dbs_tab2.get()

        if not codconsultora:
            self.consultora_entry.focus()
            ToastNotification.show_warning("Campo vacío", "Ingrese un Código de Consultora.")
            self.focus_force()
            return
        if not campania.isdigit():
            self.campania_tab2.focus()
            ToastNotification.show_warning("Campo vacío", "Ingrese una Campaña válida.")
            self.focus_force()
            return

        self.btn_consultar.configure(state="disabled")
        self._show_status("⏳ Consultando status...", "#397BB3")
        self.update_idletasks()

        thread = threading.Thread(
            target=self._validate_in_background,
            args=(dbname, campania, codconsultora), daemon=True)
        thread.start()

    def _validate_in_background(self, dbname, campania, codconsultora):
        result = self.controller.validate_oferta_final(dbname, campania, codconsultora)
        self.after(0, self._on_validation_complete, result)

    def _on_validation_complete(self, result):
        self.btn_consultar.configure(state="normal")
        if not result["is_valid"]:
            ToastNotification.show_error("Error", f"{result['error_message']}")
            self.table_popup.load_data([], [])
            self.table_premio.load_data([], [])
            self.table_reserva.load_data([], [])
            self.focus_force()
            return
        self._show_status("✔ Consulta exitosa.", Theme.GREEN_BTN)
        self._tab_data["tab2"] = result
        self._update_status_data(result)

    def _update_status_data(self, result):
        info_participa = self._get_info_data(result, "participa", {"Meta": "", "Activo": ""})
        info_upselling = self._get_info_data(result, "config_upselling", {"UpsellingActivo": ""})
        info_premios = result.get("premios_oferta_final", [])
        info_popup_data = result.get("info_popup", [])
        info_reserva = result.get("reserva", [])
        info_rango = result.get("rango", [])

        # Info bar
        meta_val = format_value(info_participa[0].get('Meta'))
        self.lbl_meta.configure(text=f"Monto Meta $: {meta_val or '0.00'}")

        pv = info_participa[0].get('Activo')
        self.lbl_participa.configure(
            text=f"Participando: {'Si' if pv == 1 else 'No' if pv == 0 else '—'}",
            text_color=Theme.GREEN_BTN if pv == 1 else "#FF2B00" if pv == 0 else Theme.TEXT)

        uv = info_upselling[0].get('UpsellingActivo')
        self.lbl_upselling.configure(
            text=f"Upselling: {'Activo' if uv == 1 else 'Desactivado' if uv == 0 else '—'}",
            text_color=Theme.GREEN_BTN if uv == 1 else "#FF2B00" if uv == 0 else Theme.TEXT)

        headers = {
            "popup": ["MetaLograda", "MontoFinal", "MontoFaltante", "EntregaInmediata",
                "MostrarPopupReserva", "MensajePopupReserva", "MensajeError"],
            "premio": ["OfertaFinalPremioID", "CUV", "Nombre", "RutaImagen",
                "Activo", "Precio"],
            "reserva": ["OfertaFinalEleccionID", "OfertaFinalGrupoConsultoraID",
                "OfertaFinalPremioID", "IdRango", "MetaFinal", "MontoReserva",
                "MontoPedido", "PedidoId", "FechaRegistro", "FechaModificacion"],
            "rango": ["OfertaFinalRangoID", "RangoInicial", "RangoFinal", "Incremental", "Descripcion"],
        }

        sources = {"popup": info_popup_data, "premio": info_premios, "reserva": info_reserva, "rango": info_rango}

        raw_popup = [[format_value(row.get(f)) for f in headers["popup"]] for row in sources["popup"]]      
        self.table_popup.load_data(headers["popup"], raw_popup)

        raw_premio = [[format_value(row.get(f)) for f in headers["premio"]] for row in sources["premio"]]
        self.table_premio.load_data(headers["premio"], raw_premio)

        raw_reserva = [[format_value(row.get(f)) for f in headers["reserva"]] for row in sources["reserva"]]
        self.table_reserva.load_data(headers["reserva"], raw_reserva)

        raw_rango = [[format_value(row.get(f)) for f in headers["rango"]] for row in sources["rango"]]
        self.table_rango.load_data(headers["rango"], raw_rango)

    # ════════════════════════════════════════════════════════
    #  HELPERS
    # ════════════════════════════════════════════════════════
    def validate_campaign(self, new_value):
        return new_value == "" or (new_value.isdigit() and len(new_value) <= 6)

    def validate_consultora(self, new_value):
        return new_value == "" or new_value.isdigit()

    def _show_status(self, message: str, color: str):
        if hasattr(self, 'status_label'):
            self.status_label.configure(text=message, text_color=color)

    def _get_info_data(self, result, key, default_structure):
        return result.get(key, [{}]) if result.get(key) else [default_structure]

    def _clear_form(self):
        self.consultora_entry.delete(0, "end")
        self.campania_tab2.delete(0, "end")
        self.consultora_entry.focus()

    # ════════════════════════════════════════════════════════
    #  MENÚ CONTEXTUAL (clic derecho)
    # ════════════════════════════════════════════════════════
    def _show_context_menu(self, event, row_values, headers, col_idx=None):
        menu = tk.Menu(
            self, tearoff=0,
            bg=Theme.INPUT_BG,
            fg=Theme.TEXT,
            activebackground="#E0D4F0",
            activeforeground=Theme.TEXT,
            font=(Theme.FONT_REGULAR, 10),
            bd=1,
            relief="solid"
        )
        vals_list = list(row_values)
        if col_idx is not None and 0 <= col_idx < len(vals_list):
            cell_value = vals_list[col_idx]
        else:
            cell_value = vals_list[0] if vals_list else ""
        
        # Copiar solo la celda seleccionada (o primera celda)
        menu.add_command(label="Copiar valor", command=lambda: self._copy_cell(cell_value))

        # Copiar toda la fila con sus cabeceras
        headers_text = "\t".join(headers)
        row_text = "\t".join(str(v) for v in vals_list)
        full_text = f"{headers_text}\n{row_text}"
        menu.add_command(label="Copiar fila", command=lambda: self._copy_cell(full_text))

        menu.tk_popup(event.x_root, event.y_root)

    def _on_subtable_right_click(self, event, row, title, col_idx=None):
        # Mapear título de la tabla con sus cabeceras
        headers_map = {
            "Información de Reserva": ["OfertaFinalEleccionID", "OfertaFinalGrupoConsultoraID",
                "OfertaFinalPremioID", "IdRango", "MetaFinal", "MontoReserva",
                "MontoPedido", "PedidoId", "FechaRegistro", "FechaModificacion"],
            "Información Popup": ["MetaLograda", "MontoFinal", "MontoFaltante", "EntregaInmediata",
                "MostrarPopupReserva", "MensajePopupReserva", "MensajeError"],
            "Premios de Oferta Final": ["OfertaFinalPremioID", "CUV", "Nombre", "RutaImagen",
                "Activo", "Precio"],
            "Rango de Monto": ["OfertaFinalRangoID", "RangoInicial", "RangoFinal", "Incremental", "Descripcion"]
        }
        headers = headers_map.get(title, [])
        self._show_context_menu(event, row, headers, col_idx)

    def _copy_cell(self, value):
        self.clipboard_clear()
        self.clipboard_append(str(value))
        self._show_status("📋 Copiado al portapapeles", "#397BB3")
