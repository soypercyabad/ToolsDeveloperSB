from datetime import datetime
from pathlib import Path
import re
import threading
import time
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog
import customtkinter as ctk
import ctypes
import os
from PIL import Image

from utils.theme import Theme
from utils.helpers import Helpers
from utils.ScriptHistory import ScriptHistory
from utils.validateVersion import ValidateVersion
from utils.path import PathHelper


class DevopsView(ctk.CTkToplevel):
    # ── Tipografía Poppins ──


    # ── Paleta Figma ──

    _TEAL_BTN         = "#1A505F"
    _TEAL_BTN_HOVER   = "#15434F"

    _INPUT_BG_SQL     = "#E7E4EA"
    _INPUT_BORDER_SQL = "#6436AB"


    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Portal DevOps - Ejecución de Scripts")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()

        self.script_path = None
        self.script_history = ScriptHistory()
        self.select_all_var = tk.BooleanVar(value=False)
        self.include_ods_var = tk.BooleanVar(value=False)
        self.env_var = tk.StringVar()
        self.db_vars = {}

        Theme.load_custom_fonts()

        self.geometry("960x610")
        self._build_ui()
        self.after(100, self._center_window)

    def _center_window(self):
        Helpers.center_window(self)

    # ════════════════════════════════════════════════════════
    #  FUENTES
    # ════════════════════════════════════════════════════════# ════════════════════════════════════════════════════════
    #  UI
    # ════════════════════════════════════════════════════════
    def _build_ui(self):
        self._configure_combobox_style()

        # ── Datos del servidor ──
        self._databases = self.controller.get_all_databases()
        self._ods_databases = self.controller.get_ods_databases()
        self._is_prol_server = self.controller.server == Helpers.get_server("PROL")

        server_label = Helpers.get_text_server(self.controller.server) or self.controller.server
        
        # ── HEADER ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"DevOps SQL – {server_label}",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF",
        ).pack(side="left", padx=24, pady=(10, 4))

        # ── CONTENT ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=(18, 0))

        # ── SELECCIONAR AMBIENTE ──
        ctk.CTkLabel(
            content, text="Seleccionar ambiente",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18), text_color=Theme.TEXT
        ).pack(anchor="w")

        env_row = ctk.CTkFrame(content, fg_color="transparent")
        env_row.pack(fill="x", pady=(4, 8))

        # Radio buttons
        radio_frame = ctk.CTkFrame(env_row, fg_color="transparent")
        radio_frame.pack(side="left")

        # Obtener ambientes dinámicamente del server config
        server_config = Helpers.get_server_config(self.controller.server)
        environments = server_config.get("environments", []) if server_config else []
        self._server_config = server_config # guardarlo para usarlo en _update_database_selector

        for env in environments:
            rb = ctk.CTkRadioButton(
                radio_frame,
                text=env,
                variable=self.env_var,
                value=env,
                width=0,
                radiobutton_width=16,
                radiobutton_height=16,
                font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),
                text_color=Theme.TEXT,
                fg_color=Theme.PURPLE_BTN,
                hover_color=Theme.PURPLE_BTN_HOVER,
                border_color=Theme.INPUT_BORDER,
                command=self._on_environment_changed,
            )
            rb.pack(side="left", padx=(0, 16))

        # Separator + Incluir ODS
        if not self._is_prol_server:
            sep = ctk.CTkFrame(radio_frame, width=2, height=24, fg_color=Theme.INPUT_BORDER)
            sep.pack(side="left", padx=(4, 28))

            self.include_ods_cb = ctk.CTkCheckBox(
                radio_frame,
                text="Incluir ODS",
                variable=self.include_ods_var,
                checkbox_width=16,
                checkbox_height=16,
                font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),
                text_color=Theme.TEXT,
                fg_color=Theme.PURPLE_BTN,
                hover_color=Theme.PURPLE_BTN_HOVER,
                border_color=Theme.INPUT_BORDER,
                corner_radius=4,
                command=self._on_environment_changed,
            )
            self.include_ods_cb.pack(side="left")

        # Botón Ejecutar Script
        self.execute_button = ctk.CTkButton(
            env_row, text="Ejecutar Script",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=Theme.INPUT_H, width=160,
            command=self._trigger_execution,
        )
        self.execute_button.pack(side="right")
        if hasattr(self.execute_button, '_text_label'):
            self.execute_button._text_label.grid_configure(pady=(4, 0))

        # ── LÍNEA SEPARADORA ──
        ctk.CTkFrame(content, height=2, fg_color="#DFDFDF").pack(fill="x", pady=(0, 12))

        # ── PANELS: LEFT + RIGHT ──
        panels = ctk.CTkFrame(content, fg_color="transparent")
        panels.pack(fill="both", expand=True)

        # ── LEFT PANEL: Seleccionar Base de datos ──
        left_panel = ctk.CTkFrame(panels, fg_color="transparent", width=260)
        left_panel.pack(side="left", fill="y", padx=(0, 14))
        left_panel.pack_propagate(False)

        ctk.CTkLabel(
            left_panel, text="Seleccionar Base de datos",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14), text_color=Theme.TEXT
        ).pack(anchor="w", pady=(0, 0))

        db_box = ctk.CTkFrame(
            left_panel, fg_color=Theme.INPUT_BG,
            border_color=Theme.INPUT_BORDER, border_width=2, corner_radius=8
        )
        db_box.pack(fill="both", expand=True)

        # Checkbox "Seleccionar todo"
        select_all_frame = ctk.CTkFrame(db_box, fg_color="transparent")
        select_all_frame.pack(fill="x", padx=10, pady=(10, 4))

        self.select_all_cb = ctk.CTkCheckBox(
            select_all_frame,
            text="✓ Seleccionar todo",
            variable=self.select_all_var,
            checkbox_width=16,
            checkbox_height=16,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color=Theme.TEXT,
            fg_color=Theme.PURPLE_BTN,
            hover_color=Theme.PURPLE_BTN_HOVER,
            border_color=Theme.INPUT_BORDER,
            corner_radius=4,
            command=self._toggle_all_databases,
        )
        self.select_all_cb.pack(anchor="w")

        # Separador
        ctk.CTkFrame(db_box, height=2, fg_color="#CAC4CF").pack(fill="x", padx=10, pady=(4, 2))

        # Scrollable frame para las DBs
        self.db_scroll_frame = ctk.CTkScrollableFrame(
            db_box, fg_color="transparent", corner_radius=0,
        )
        self.db_scroll_frame.pack(fill="both", expand=True, padx=6, pady=(2, 6))

        # ── RIGHT PANEL ──
        right_panel = ctk.CTkFrame(panels, fg_color="transparent")
        right_panel.pack(side="right", fill="both", expand=True)

        # -- Script SQL cargado --
        ctk.CTkLabel(
            right_panel, text="Script SQL cargado",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14), text_color=Theme.TEXT
        ).pack(anchor="w", pady=(0, 0))

        script_box = ctk.CTkFrame(
            right_panel, fg_color=Theme.INPUT_BG_SQL,
            border_color=Theme.INPUT_BORDER_SQL, border_width=2, corner_radius=8,
        )
        script_box.pack(fill="x", pady=(0, 12))

        # Row 1: Cargar archivo + Historial + Combo
        script_row1 = ctk.CTkFrame(script_box, fg_color="transparent")
        script_row1.pack(fill="x", padx=10, pady=(10, 4))

        self.btn_cargar = ctk.CTkButton(
            script_row1, text="Cargar archivo",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
            fg_color=self._TEAL_BTN, hover_color=self._TEAL_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=36, width=140,
            command=self._load_script,
        )
        self.btn_cargar.pack(side="left", padx=(0, 12))
        if hasattr(self.btn_cargar, '_text_label'):
            self.btn_cargar._text_label.grid_configure(pady=(3, 0))

        ctk.CTkLabel(
            script_row1, text="Historial",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13), text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 8))

        # Combobox historial (ttk wrapper)
        wrapper_hist = ctk.CTkFrame(
            script_row1, fg_color=Theme.INPUT_BG, corner_radius=8,
            width=250, height=36,
            border_width=2, border_color=Theme.INPUT_BORDER,
        )
        wrapper_hist.pack(side="left", fill="x", expand=True)
        wrapper_hist.pack_propagate(False)

        self.history_combo = ttk.Combobox(
            wrapper_hist, font=(Theme.FONT_MEDIUM, 11),
            state="readonly", style="Rounded.TCombobox",
        )
        self.history_combo.pack(fill="both", expand=True, padx=4, pady=4)
        self.history_combo.bind("<<ComboboxSelected>>", self._on_history_selected)
        self._update_history_combo()

        # Row 2: Archivo seleccionado (con ícono SQL)
        try:
            sql_icon_path = PathHelper.resource_path("images/icon/sql.png")
            pil_img = Image.open(sql_icon_path)
            self._sql_icon = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(16, 16))
        except Exception:
            self._sql_icon = None

        self.file_label = ctk.CTkLabel(
            script_box, text="Ningún archivo seleccionado",
            image=None,
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=12),
            text_color="#000000", anchor="w", compound="left",
        )
        self.file_label.pack(fill="x", padx=14, pady=(0, 2))

        # -- Preview del Script --
        ctk.CTkLabel(
            right_panel, text="Preview del Script",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14), text_color=Theme.TEXT
        ).pack(anchor="w", pady=(0, 0))

        self.preview_text = ctk.CTkTextbox(
            right_panel, height=120,
            font=ctk.CTkFont(family="Consolas", size=12),
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER,
            border_width=2, corner_radius=8,
            text_color=Theme.TEXT, wrap="word",
            activate_scrollbars=True,
        )
        self.preview_text.pack(fill="both", expand=True, pady=(0, 12))
        self.preview_text.configure(state="disabled")

        # Configurar tags para syntax highlighting SQL
        tw = self.preview_text._textbox
        tw.tag_configure("sql_header", font=(Theme.FONT_SEMIBOLD, 10), foreground=Theme.PURPLE_HEADER)
        tw.tag_configure("sql_separator", foreground="#CAC4CF")
        tw.tag_configure("sql_keyword", foreground="#0000FF")
        tw.tag_configure("sql_function", foreground="#FF00FF")
        tw.tag_configure("sql_comment", foreground="#008000")
        tw.tag_configure("sql_string", foreground="#CB3333")
        tw.tag_configure("sql_number", foreground="#FF6600")

        # -- Resultados de ejecución --
        ctk.CTkLabel(
            right_panel, text="Resultados de ejecución",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14), text_color=Theme.TEXT
        ).pack(anchor="w", pady=(0, 0))

        self.results_text = ctk.CTkTextbox(
            right_panel, height=100,
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=12),
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER,
            border_width=2, corner_radius=8,
            text_color=Theme.TEXT, wrap="word",
            activate_scrollbars=True,
        )
        self.results_text.pack(fill="both", expand=True, pady=(0, 4))
        self.results_text.configure(state="disabled")

        # ── FOOTER ──
        footer_row = ctk.CTkFrame(content, fg_color="transparent")
        footer_row.pack(side="bottom", fill="x", pady=(4, 8))

        # Lado izquierdo: status + progress
        footer_left = ctk.CTkFrame(footer_row, fg_color="transparent")
        footer_left.pack(side="left", fill="x", expand=True)

        self.status_label = ctk.CTkLabel(
            footer_left, text="",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12), text_color=Theme.TEXT
        )
        self.status_label.pack(side="left")

        self.progress_bar = ctk.CTkProgressBar(
            footer_left,
            fg_color=Theme.INPUT_BORDER,
            progress_color=Theme.PURPLE_BTN,
            width=150,
            height=8,
            corner_radius=4,
        )
        self.progress_bar.set(0)
        # Oculto por defecto, se muestra al ejecutar con pack(side="left")

        # Lado derecho: versión (siempre fija)
        ctk.CTkLabel(
            footer_row, text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE,
        ).pack(side="right")

    # ────────────────────────────────────────────────────────
    #  Combobox style
    # ────────────────────────────────────────────────────────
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
        self.option_add("*TCombobox*Listbox.font", (Theme.FONT_MEDIUM, 11))
        self.option_add("*TCombobox*Listbox.background", Theme.INPUT_BG)
        self.option_add("*TCombobox*Listbox.foreground", Theme.TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", "#E0D4F0")
        self.option_add("*TCombobox*Listbox.selectForeground", Theme.TEXT)

    # ════════════════════════════════════════════════════════
    #  LOGIC (preserved from original)
    # ════════════════════════════════════════════════════════

    def _on_environment_changed(self):
        """Called when environment radio button or ODS checkbox is changed."""
        self._update_database_selector(
            self._databases, 
            self.env_var.get(), 
            self._ods_databases if self.include_ods_var.get() else []
        )

    def _toggle_all_databases(self):
        """Toggle all database checkboxes."""
        select_all = self.select_all_var.get()
        for var in self.db_vars.values():
            var.set(select_all)

    def _update_database_selector(self, databases: list[str], environment: str, ods_databases: list[str] = None):
        # Clear the database list
        for widget in self.db_scroll_frame.winfo_children():
            widget.destroy()

        # Bugfix: Resetear manualmente el scroll hacia "arriba" (posición 0) 
        # para que si pasamos de una lista de 100 000 píxeles a una de 100 px, no se quede atascado mirando un vacío.
        if hasattr(self.db_scroll_frame, "_parent_canvas"):
            self.db_scroll_frame._parent_canvas.yview_moveto(0)

        self.db_vars = {}
        self.select_all_var.set(False)
        
        if ods_databases is None:
            ods_databases = []

        # Obtener sufijos ODS para este servidor
        ods_suffixes = self._server_config.get("ods_suffixes", []) if self._server_config else []
        
        # Identificamos si es el ambiente "Puro / Principal" (por defecto, el primer ambiente de la lista)
        main_env = self._server_config.get("environments", [])[0] if self._server_config and self._server_config.get("environments") else None
        
        # Lógica de filtrado de DBs base (no ODS)
        filtered_dbs = []
        for db in databases:
            if environment == main_env:
                # La base no debe terminar en ninguno de los sufijos configurados para este servidor
                if not any(db.endswith(suf) for suf in ods_suffixes):
                    filtered_dbs.append(db)
            else:
                # El ambiente específico suele ser el sufijo (ej: ambiente "TS" -> sufijo "_TS")
                suf_expected = f"_{environment}"
                if db.endswith(suf_expected):
                    filtered_dbs.append(db)


        # Filtrar bases ODS
        filtered_ods = []
        for db in ods_databases:
            if environment == main_env:
                # ODS general puro
                if not any(db.endswith(suf) for suf in ods_suffixes):
                    filtered_ods.append(db)
            else:
                suf_expected = f"_{environment}"
                if db.endswith(suf_expected):
                    filtered_ods.append(db)

        filtered_dbs.sort()
        filtered_ods.sort()

        # Render bases Belcorp
        for db in filtered_dbs:
            var = tk.BooleanVar()
            self.db_vars[db] = var

            cb = ctk.CTkCheckBox(
                self.db_scroll_frame,
                text=db,
                variable=var,
                checkbox_width=16,
                checkbox_height=16,
                font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=12),
                text_color=Theme.TEXT,
                fg_color=Theme.PURPLE_BTN,
                hover_color=Theme.PURPLE_BTN_HOVER,
                border_color=Theme.INPUT_BORDER,
                corner_radius=4,
                onvalue=True,
                offvalue=False,
            )
            cb.pack(anchor="w", padx=4, pady=(0,1))

        # Separador y bases ODS
        if filtered_ods:
            ctk.CTkFrame(self.db_scroll_frame, height=1, fg_color="#DFDFDF").pack(fill="x", padx=4, pady=6)
            ctk.CTkLabel(
                self.db_scroll_frame, text="── BD ODS ──",
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=11),
                text_color=Theme.TEXT
            ).pack(anchor="w", padx=4)

            for db in filtered_ods:
                var = tk.BooleanVar()
                self.db_vars[db] = var

                cb = ctk.CTkCheckBox(
                    self.db_scroll_frame,
                    text=db,
                    variable=var,
                    checkbox_width=16,
                    checkbox_height=16,
                    font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=12),
                    text_color=Theme.TEXT,
                    fg_color=Theme.PURPLE_BTN,
                    hover_color=Theme.PURPLE_BTN_HOVER,
                    border_color=Theme.INPUT_BORDER,
                    corner_radius=4,
                    onvalue=True,
                    offvalue=False,
                )
                cb.pack(anchor="w", padx=4, pady=(0,1))

    def _update_history_combo(self):
        """Update the history combobox with recent scripts."""
        history = self.script_history.get_history()
        self._history_paths = history if history else []
        if history:
            display_names = [Path(p).name for p in history]
            self.history_combo['values'] = display_names
        else:
            self.history_combo['values'] = ["(Sin historial)"]

    def _on_history_selected(self, event):
        """Handle history selection."""
        idx = self.history_combo.current()
        if idx >= 0 and idx < len(self._history_paths):
            path = Path(self._history_paths[idx])
            if path.exists():
                self.script_path = path
                self.file_label.configure(
                    text=f"  {path.name}",
                    image=self._sql_icon,
                    font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=12),
                    text_color=Theme.PURPLE_HEADER,
                )
                self._update_preview()
            else:
                self._show_status("❌ El archivo ya no existe en esa ubicación", "#FF2B00")
        self.focus_force()

    def _load_script(self):
        file_path = filedialog.askopenfilename(filetypes=[("SQL files", "*.sql")])
        if file_path:
            self.script_path = Path(file_path)
            self.file_label.configure(
                text=f"  {self.script_path.name}",
                image=self._sql_icon,
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=12),
                text_color=Theme.PURPLE_HEADER,
            )
            self._update_preview()
        self.focus_force()

    def _update_preview(self):
        """Update the preview text with first lines of the script."""
        if not self.script_path or not self.script_path.exists():
            return
            
        try:
            content = self.script_path.read_text(encoding='utf-8-sig')
            lines = content.split('\n')
            
            file_size = self.script_path.stat().st_size
            size_str = f"{file_size / 1024:.1f} KB" if file_size > 1024 else f"{file_size} bytes"
            
            preview_lines = lines[:20]
            preview_text = '\n'.join(preview_lines)
            if len(lines) > 20:
                preview_text += f"\n\n... ({len(lines) - 20} líneas más)"
            
            header_line = f"📄 {self.script_path.name}  |  {len(lines)} líneas  |  {size_str}"
            separator = "─" * 50
            
            self.preview_text.configure(state="normal")
            self.preview_text.delete("1.0", "end")
            
            tw = self.preview_text._textbox
            
            # Header con estilo diferenciado
            tw.insert("end", header_line + "\n", "sql_header")
            tw.insert("end", separator + "\n", "sql_separator")
            
            # Código SQL
            tw.insert("end", preview_text)
            
            # Aplicar syntax highlighting
            self._apply_sql_highlighting()
            
            self.preview_text.configure(state="disabled")
            
        except Exception as e:
            self.preview_text.configure(state="normal")
            self.preview_text.delete("1.0", "end")
            self.preview_text.insert("1.0", f"Error al leer archivo: {str(e)}")
            self.preview_text.configure(state="disabled")

    def _apply_sql_highlighting(self):
        """Aplica colores al contenido SQL del preview (estilo SQL Server)."""
        tw = self.preview_text._textbox
        code_start = "3.0"  # El código empieza en la línea 3 (después del header + separator)
        code_end = tw.index("end")

        code_content = tw.get(code_start, code_end)

        # SQL keywords (azul)
        sql_keywords = (
            r'\b(?:SELECT|FROM|WHERE|INSERT|INTO|UPDATE|DELETE|SET|'
            r'CREATE|ALTER|DROP|TABLE|INDEX|VIEW|PROCEDURE|FUNCTION|TRIGGER|'
            r'BEGIN|END|IF|ELSE|THEN|CASE|WHEN|AND|OR|NOT|IN|EXISTS|'
            r'JOIN|LEFT|RIGHT|INNER|OUTER|CROSS|ON|AS|'
            r'ORDER|BY|GROUP|HAVING|UNION|ALL|DISTINCT|TOP|'
            r'DECLARE|EXEC|EXECUTE|GO|USE|PRINT|RETURN|'
            r'NULL|IS|LIKE|BETWEEN|VALUES|WITH|NOLOCK|'
            r'VARCHAR|INT|BIGINT|NVARCHAR|DATETIME|BIT|DECIMAL|FLOAT|'
            r'PRIMARY|KEY|IDENTITY|NOT|DEFAULT|CONSTRAINT|FOREIGN|REFERENCES|'
            r'COMMIT|ROLLBACK|TRANSACTION|TRY|CATCH|THROW|RAISERROR|'
            r'ASC|DESC|COUNT|SUM|AVG|MAX|MIN|ISNULL|COALESCE|CONVERT|CAST)\b'
        )

        # Aplicar keywords
        for match in re.finditer(sql_keywords, code_content, re.IGNORECASE):
            start_idx = f"{code_start}+{match.start()}c"
            end_idx = f"{code_start}+{match.end()}c"
            tw.tag_add("sql_keyword", start_idx, end_idx)

        # Strings entre comillas simples (rojo)
        for match in re.finditer(r"'[^']*'", code_content):
            start_idx = f"{code_start}+{match.start()}c"
            end_idx = f"{code_start}+{match.end()}c"
            tw.tag_add("sql_string", start_idx, end_idx)

        # Comentarios de línea -- (verde)
        for match in re.finditer(r'--[^\n]*', code_content):
            start_idx = f"{code_start}+{match.start()}c"
            end_idx = f"{code_start}+{match.end()}c"
            tw.tag_add("sql_comment", start_idx, end_idx)

        # Comentarios de bloque /* ... */ (verde)
        for match in re.finditer(r'/\*.*?\*/', code_content, re.DOTALL):
            start_idx = f"{code_start}+{match.start()}c"
            end_idx = f"{code_start}+{match.end()}c"
            tw.tag_add("sql_comment", start_idx, end_idx)

        # Los comments y strings tienen prioridad sobre keywords
        tw.tag_raise("sql_string")
        tw.tag_raise("sql_comment")

    def _trigger_execution(self):
        self.execute_button.configure(text="Ejecutando... ⌛", state="disabled")
        self.update_idletasks()

        if not self._validate_inputs():
            self.execute_button.configure(text="Ejecutar Script", state="normal")
            return

        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self.results_text.configure(state="disabled")

        # Show progress bar in footer
        selected_count = len(self.get_selected_databases())
        self._progress_total = selected_count
        self.progress_bar.set(0)
        self.status_label.configure(text=f"Procesando 0/{selected_count} bases de datos...")
        self.progress_bar.pack(side="left", padx=(8, 0))

        thread = threading.Thread(target=self._execute_in_background, daemon=True)
        thread.start()

    def _execute_in_background(self):
        start_total = time.perf_counter()
        selected_dbs = self.get_selected_databases()
        total_dbs = len(selected_dbs)

        for idx, db_name in enumerate(selected_dbs, 1):
            self.after(0, self._update_progress, idx, total_dbs)
            
            success, mensaje = self.controller.execute_script(db_name, self.script_path)

            color = "#2B8000" if success else "#FF2B00"
            text = f"⋆  {db_name}: {mensaje}"

            self.after(0, self._append_result, text, color)

        total_time = round(time.perf_counter() - start_total, 2)
        self.after(0, self._append_result, f"\n✔ Proceso finalizado en {total_time}s", "#0000FF")
        self.after(0, self._execution_finished)
        
        self.script_history.add_script(str(self.script_path))
        self.after(0, self._update_history_combo)

    def _update_progress(self, current: int, total: int):
        """Update progress bar and label."""
        self.progress_bar.set(current / total if total > 0 else 0)
        self.status_label.configure(text=f"Procesando {current}/{total} bases de datos...")

    def _execution_finished(self):
        """Called when execution is complete."""
        self.execute_button.configure(text="Ejecutar Script", state="normal")
        self.status_label.configure(text="✔ Completado")
        self.progress_bar.pack_forget()

    def _validate_inputs(self) -> bool:
        errors = []

        if not self.env_var.get():
            errors.append("❌ Seleccione un ambiente primero!")

        if not self.script_path or not self.script_path.exists():
            errors.append("❌ Seleccione un archivo SQL válido!")

        if not self.get_selected_databases():
            errors.append("❌ Seleccione al menos una base de datos!")

        if errors:
            self._show_message([(msg, "#FF2B00") for msg in errors])
            return False

        return True

    def _append_result(self, text: str, color: str):
        self._render_message(text, color, clear=False)

    def _show_message(self, formated_results: list[tuple[str, str]]):
        for i, (text, color) in enumerate(formated_results):
            self._render_message(text, color, clear=(i == 0))

    def _render_message(self, text: str, color: str, clear: bool = False):
        self.results_text.configure(state="normal")
        tw = self.results_text._textbox

        if clear:
            self.results_text.delete("1.0", "end")

        # Tags
        tw.tag_configure("bold", font=("Consolas", 10, "bold"), foreground=Theme.TEXT)
        tag_italic = f"italic_{color.replace('#', '')}"
        tw.tag_configure(tag_italic, foreground=color, font=("Consolas", 10, "bold", "italic"))
        tag_color_bold = f"cbold_{color.replace('#', '')}"
        tw.tag_configure(tag_color_bold, foreground=color, font=("Consolas", 10, "bold"))

        if ": " in text:
            db, msg = text.split(": ", 1)
            tw.insert("end", f"{db}: ", ("bold",))
            tw.insert("end", f"{msg}\n", (tag_italic,))
        else:
            tw.insert("end", text + "\n", (tag_color_bold,))

        self.results_text.see("end")
        self.results_text.configure(state="disabled")

    def _show_status(self, message: str, color: str = "#1E1E1E"):
        """Show a message in the footer status label."""
        self.status_label.configure(text=message, text_color=color)

    def get_selected_databases(self) -> list[str]:
        return [db for db, var in self.db_vars.items() if var.get()]