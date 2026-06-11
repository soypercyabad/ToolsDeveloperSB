from datetime import datetime
import tkinter as tk
from tkinter import ttk

class DynamicTable(ttk.Frame):
    def __init__(self, parent, context_menu_actions=None, max_visible_rows=None):
        super().__init__(parent)
        self.headers = []
        self.raw_data = []
        self.context_menu_actions = context_menu_actions or []
        self.max_visible_rows = max_visible_rows
        self._last_click = {"row": None, "col": None}
        self._create_container()
        self._bind_events()
        
    def _create_container(self):
        # Crear Style para personalizar la cabecera de la tabla
        style = ttk.Style()
        
        # Asegurar que está utilizando el estilo correcto para la cabecera
        style.configure("Treeview.Heading",
            foreground="black",  # Color del texto
            font=("Helvetica", 10, "bold"),  # Fuente y tamaño del texto
        )

        # Contenedor principal
        self.table_container = ttk.Frame(self)
        self.table_container.pack(fill="both", expand=True)

        # Treeview con scrollbars
        self.table = ttk.Treeview(
            self.table_container,
            columns=[],
            show="headings",
            selectmode="extended",
            height=self.max_visible_rows
        )

        # Aplicar el estilo SOLO a la cabecera
        self.table["style"] = "Treeview"  # Asegurar que use el estilo correcto

        # Scrollbars
        self.x_scroll = ttk.Scrollbar(self.table_container, orient="horizontal", command=self.table.xview)
        self.y_scroll = ttk.Scrollbar(self.table_container, orient="vertical", command=self.table.yview)
        self.table.configure(xscrollcommand=self.x_scroll.set, yscrollcommand=self.y_scroll.set)

        # Layout
        self.table.grid(row=0, column=0, sticky="nsew")
        self.y_scroll.grid(row=0, column=1, sticky="ns")
        self.x_scroll.grid(row=1, column=0, sticky="ew")

        self.table_container.grid_columnconfigure(0, weight=1)
        self.table_container.grid_rowconfigure(0, weight=1)

    def _bind_events(self):
        self.table.bind("<Button-3>", self._on_right_click)
        
    def _on_right_click(self, event):
        self._last_click["row"] = self.table.identify_row(event.y)
        self._last_click["col"] = self.table.identify_column(event.x)
        self._show_context_menu(event)

    def _show_context_menu(self, event):
        row_id = self._last_click["row"]
        col_id = self._last_click["col"]

        if not row_id or not self.context_menu_actions:
            return

        row_values = self.table.item(row_id, "values")
        menu = tk.Menu(self, tearoff=0)

        for action in self.context_menu_actions:
            action_type = action.get("type")
            handler = action["handler"]

            # 👉 Copiar fila
            if action_type == "row":
                menu.add_command(
                    label=action["label"],
                    command=lambda r=row_values, h=handler: h(r)
                )

            # 👉 Copiar celda
            elif action_type == "cell" and col_id and col_id != "#0":
                col_index = int(col_id.replace("#", "")) - 1
                cell_value = row_values[col_index]

                if isinstance(cell_value, (list, tuple)):
                    cell_value = "".join(cell_value)

                menu.add_command(
                    label=action["label"],
                    command=lambda v=cell_value, h=handler: h(v)
                )

        menu.tk_popup(event.x_root, event.y_root)
            
    def update_data(self, headers, raw_data, max_visible_rows=None):
        self.max_visible_rows = max_visible_rows
        self.headers = headers
        self.raw_data = raw_data
        self._rebuild_table()

    def _preprocess_data(self):
        processed = []
        for row in self.raw_data:
            processed_row = []
            for value in row:
                if isinstance(value, str) and '-' in value:
                    # Intentar parsear fechas
                    try:
                        dt = datetime.strptime(value.split('.')[0], "%Y-%m-%d %H:%M:%S")
                        processed_value = dt.strftime("%d/%m/%Y %H:%M")
                    except:
                        processed_value = value
                else:
                    processed_value = str(value)
                processed_row.append(processed_value)
            processed.append(processed_row)
        return processed
        
    def _rebuild_table(self):
        # Destruir y recrear el Treeview
        self.table.destroy()
        self.table = ttk.Treeview(
            self.table_container,
            columns=self.headers,
            show="headings",
            selectmode="extended",
            height=self.max_visible_rows
        )

        # Vincular eventos después de crear el Treeview
        self._bind_events()

        # Reconectar scrollbars
        self.x_scroll.config(command=self.table.xview)
        self.y_scroll.config(command=self.table.yview)
        self.table.config(
            xscrollcommand=self.x_scroll.set,
            yscrollcommand=self.y_scroll.set
        )
        self.table.grid(row=0, column=0, sticky="nsew")
        
        # Configurar headers
        for col in self.headers:
            self.table.heading(col, text=col)
            self.table.column(col, width=150, anchor="center", stretch=False)
            
        # Insertar datos procesados
        processed_data = self._preprocess_data()
        for row in processed_data:
            self.table.insert("", "end", values=row)
        
        # Autoajustar columnas
        self._auto_adjust_columns()
        
    def _auto_adjust_columns(self):
        for col in self.headers:
            max_width = max(
                tk.font.Font().measure(col),
                *[tk.font.Font().measure(str(row[self.headers.index(col)]))
                for row in self._preprocess_data()]
            ) + 20

            self.table.column(col, width=min(max_width, 300), anchor="center", stretch=False)