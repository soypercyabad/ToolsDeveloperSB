import tkinter as tk
from tkinter import ttk
import threading
import customtkinter as ctk

from utils.theme import Theme
from utils.helpers import Helpers
from utils.ExcelExporter import ExcelExporter


class MultiOrderView(ctk.CTkToplevel):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Consultoras Multipedido")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self._results_data = []
        
        Theme.load_custom_fonts()

        self.geometry("850x530")
        self._build_ui()
        self.after(100, self._center_window)
        self.after(200, self.listar_bases_datos)

    def _center_window(self):
        Helpers.center_window(self)

    def _build_ui(self):
        self._configure_combobox_style()

        ambiente = Helpers.get_text_server(self.controller.server)

        # ── HEADER ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"Consultoras Multipedido - {ambiente}",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF",
        ).pack(side="left", padx=24, pady=(10, 4))

        self.export_button = ctk.CTkButton(
            header, text="Exportar a CSV",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            fg_color=Theme.TEAL_BTN, hover_color=Theme.TEAL_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=6, height=28,
            command=self._export_to_csv,
        )
        self.export_button.pack(side="right", padx=24, pady=10)

        # ── CONTENT ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=(18, 0))

        filters_frame = ctk.CTkFrame(content, fg_color="transparent")
        filters_frame.pack(fill="x", pady=(0, 6))
        
        # Fila 1 - Filtros
        row1 = ctk.CTkFrame(filters_frame, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 10))

        # Base de datos
        col1 = ctk.CTkFrame(row1, fg_color="transparent")
        col1.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkLabel(
            col1, text="Seleccionar Base de Datos *",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color=Theme.TEXT
        ).pack(anchor="w", pady=(0, 2))
        
        db_wrapper = ctk.CTkFrame(
            col1, fg_color=Theme.INPUT_BG, corner_radius=8,
            height=Theme.INPUT_H, border_width=2, border_color=Theme.INPUT_BORDER
        )
        db_wrapper.pack(fill="x")
        db_wrapper.pack_propagate(False)
        self.combo_database = ttk.Combobox(db_wrapper, font=(Theme.FONT_REGULAR, 11), state="readonly", style="Rounded.TCombobox")
        self.combo_database.pack(fill="both", expand=True, padx=4, pady=4)

        # 1er Pedido Fact.
        col2 = ctk.CTkFrame(row1, fg_color="transparent")
        col2.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkLabel(
            col2, text="1er Pedido Facturado *",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color=Theme.TEXT
        ).pack(anchor="w", pady=(0, 2))
        
        pf_wrapper = ctk.CTkFrame(
            col2, fg_color=Theme.INPUT_BG, corner_radius=8,
            height=Theme.INPUT_H, border_width=2, border_color=Theme.INPUT_BORDER
        )
        pf_wrapper.pack(fill="x")
        pf_wrapper.pack_propagate(False)
        self.combo_pedidofacturado = ttk.Combobox(pf_wrapper, font=(Theme.FONT_REGULAR, 11), state="readonly", style="Rounded.TCombobox")
        self.combo_pedidofacturado.pack(fill="both", expand=True, padx=4, pady=4)

        # Campaña
        col3 = ctk.CTkFrame(row1, fg_color="transparent")
        col3.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            col3, text="Campaña (Ej. 202401) *",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color=Theme.TEXT
        ).pack(anchor="w", pady=(0, 2))
        
        vcmd = (self.register(self.validate_entry), '%P')
        self.entry_campana = ctk.CTkEntry(
            col3, font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=13),
            fg_color=Theme.WHITE, text_color=Theme.TEXT,
            border_color=Theme.INPUT_BORDER, border_width=2,
            corner_radius=8, height=Theme.INPUT_H,
            validate='key', validatecommand=vcmd
        )
        self.entry_campana.pack(fill="x")

        # Fila 2 - Botón
        self.process_button = ctk.CTkButton(
            filters_frame, text="Consultar Multipedido",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=40,
            command=self.procesar_consulta,
        )
        self.process_button.pack(fill="x", pady=(5, 10))

        # Treeview (Tabla)
        table_frame = ctk.CTkFrame(content, fg_color=Theme.WHITE, border_width=1, border_color=Theme.INPUT_BORDER, corner_radius=6)
        table_frame.pack(fill="both", expand=True, pady=(5, 5))

        self.tree = ttk.Treeview(table_frame, columns=("col1", "col2", "col3", "col4", "col5", "col6"), show="headings", style="Custom.Treeview")
        self.tree.pack(side="left", fill="both", expand=True, padx=(2, 0), pady=2)

        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.heading("col1", text="Usuario")
        self.tree.heading("col2", text="Codigo")
        self.tree.heading("col3", text="Zona")
        self.tree.heading("col4", text="Fech. Adelanto")
        self.tree.heading("col5", text="Fech. Facturación")
        self.tree.heading("col6", text="1er Pedido Fact.")

        for col in ("col1", "col2", "col3", "col4", "col5", "col6"):
            self.tree.column(col, width=120, anchor="center")

        self.tree.bind("<Button-3>", self.copy_cell_value)

        # ── FOOTER ──
        footer = ctk.CTkFrame(self, fg_color="transparent", height=40)
        footer.pack(fill="x", padx=20, pady=(0, 10), side="bottom")

        self.result_label = ctk.CTkLabel(
            footer, text="",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color=Theme.TEXT
        )
        self.result_label.pack(side="left")

    def _configure_combobox_style(self):
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure(
            "Rounded.TCombobox",
            fieldbackground=Theme.INPUT_BG, background=Theme.INPUT_BG,
            foreground=Theme.TEXT, arrowcolor="#6436AB", borderwidth=0, relief="flat", padding=(8, 5)
        )
        style.map(
            "Rounded.TCombobox",
            fieldbackground=[("readonly", Theme.INPUT_BG), ("disabled", "#D8D8D8")],
            foreground=[("readonly", Theme.TEXT), ("disabled", "#888888")],
            selectbackground=[("readonly", Theme.INPUT_BG)], selectforeground=[("readonly", Theme.TEXT)],
        )
        self.option_add("*TCombobox*Listbox.font", (Theme.FONT_MEDIUM, 11))
        self.option_add("*TCombobox*Listbox.background", Theme.INPUT_BG)
        self.option_add("*TCombobox*Listbox.foreground", Theme.TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", "#E0D4F0")
        self.option_add("*TCombobox*Listbox.selectForeground", Theme.TEXT)

        # Configure Theme for Treeview
        style.configure("Custom.Treeview", background="#FFFFFF", foreground=Theme.TEXT, rowheight=30, fieldbackground="#FFFFFF", borderwidth=0, font=(Theme.FONT_REGULAR, 10))
        style.configure("Custom.Treeview.Heading", background=Theme.INPUT_BG, foreground=Theme.PURPLE_HEADER, font=(Theme.FONT_SEMIBOLD, 11), padding=5)
        style.map("Custom.Treeview", background=[("selected", "#E0D4F0")], foreground=[("selected", Theme.TEXT)])
        style.map("Custom.Treeview.Heading", background=[("active", Theme.INPUT_BORDER)])


    def _show_result(self, message: str, color: str):
        self.result_label.configure(text=message, text_color=color)

    def _export_to_csv(self):
        if not self._results_data:
            self._show_result("✗ No hay datos para exportar", "#FF2B00")
            return
        
        headers = ["Usuario", "Codigo", "Zona", "FechaAdelanto", "FechaFacturacion", "PedidoFacturado"]
        success, result = ExcelExporter.export_rows_to_csv(headers, self._results_data, "multipedido.csv")
        
        if success:
            self._show_result(f"✔ Exportado: {result}", "#2B8000")
        else:
            self._show_result(f"✗ {result}", "#FF2B00")

    def listar_bases_datos(self):
        databases = self.controller.get_all_databases()
        if databases:
            self.combo_database['values'] = databases
            self.combo_pedidofacturado['values'] = ["No Facturado", "Facturado"]
        else:
            self._show_result("✗ No hay bases de datos disponibles", "#FF2B00")

    def procesar_consulta(self):
        if not self.validate_input():
            return
        
        self.process_button.configure(text="Buscando...", state="disabled")
        self._show_result("⏳ Buscando multipedidos...", Theme.PURPLE_HEADER)
        
        thread = threading.Thread(target=self._ejecutar_en_background, daemon=True)
        thread.start()

    def _ejecutar_en_background(self):
        pedidoFacturado = self.get_pedido_facturado_value(self.combo_pedidofacturado.get())
        results = self.controller.get_multi_pedidos_data(
            self.combo_database.get(), 
            self.entry_campana.get(), 
            pedidoFacturado
        )
        self.after(0, self._on_results_loaded, results)

    def _on_results_loaded(self, results):
        # Clear table
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        self._results_data = []

        if not results:
            self._show_result("✗ No se encontraron datos para los criterios seleccionados", "#FF6600")
            self.process_button.configure(text="Consultar Multipedido", state="normal")
            return

        for row in results:
            self.tree.insert("", tk.END, values=tuple(row))
            self._results_data.append(tuple(row))

        self.process_button.configure(text="Consultar Multipedido", state="normal")
        self._show_result(f"✔ {len(results)} registros encontrados", "#2B8000")

    def validate_input(self):
        errors = []
        if not self.combo_database.get():
            errors.append("Seleccione una base de datos")
        if not self.combo_pedidofacturado.get():
            errors.append("Seleccione estado del pedido")
        if not self.entry_campana.get():
            errors.append("Ingrese la campaña")
        
        if errors:
            self._show_result("❌ " + " | ".join(errors), "#FF2B00")
            return False
        
        if not self.validar_campana(self.entry_campana.get(), self.combo_database.get()):
            return False
        
        return True

    def validate_entry(self, new_value):
        return new_value.isdigit() and len(new_value) <= 6 or new_value == ""
    
    def validar_campana(self, campana, database):
        try:
            mes_objetivo_cs = int(campana[4:])
            Pais = database[7:].split('_')[0] if '_' in database[7:] else database[7:]
            total_campanas = 13 if Pais == "PuertoRico" else 18

            if mes_objetivo_cs > total_campanas:
                self._show_result(f"❌ Campaña inválida: máx {total_campanas} para {Pais}", "#FF2B00")
                return False
            return True
        except ValueError:
            self._show_result("❌ Formato de campaña incorrecto", "#FF2B00")
            return False

    def get_pedido_facturado_value(self, selected):
        return 1 if selected == "Facturado" else 0
        
    def copy_cell_value(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region == "cell":
            column = self.tree.identify_column(event.x)
            row_id = self.tree.identify_row(event.y)
            if column and row_id:
                cell_value = self.tree.item(row_id, "values")[int(column[1:]) - 1]
                self.clipboard_clear()
                self.clipboard_append(cell_value)
                self._show_result(f"📋 Copiado: {cell_value}", Theme.PURPLE_HEADER)
