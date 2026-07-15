import tkinter as tk
from tkinter import ttk, filedialog
import customtkinter as ctk
import threading
import os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

from utils.theme import Theme
from utils.helpers import Helpers
from utils.validateVersion import ValidateVersion
from utils.path import PathHelper
from utils.formatValueTable import format_value
from utils.ExcelExporter import ExcelExporter
from views.components.DataTable import DataTable
from views.components.ToastNotification import ToastNotification


class RestoreView(ctk.CTkToplevel):
    """Vista de Restore de Base de datos – usa el componente DataTable reutilizable."""

    HEADERS = ["Destino", "Fecha Restauración", "Fech. Inicio", "Fech. Fin", "Origen"]

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Restore de Base de datos")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()
        self._results_data = []

        Theme.load_custom_fonts()

        self.geometry("920x490")
        self._build_ui()
        self.after(100, self._center_and_load)

    def _center_and_load(self):
        Helpers.center_window(self)
        self.ejecutar_script()

    def _build_ui(self):
        ambiente = Helpers.get_text_server(self.controller.server)

        # ── HEADER edge-to-edge ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"Restore BD - {ambiente}",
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

        # ── FOOTER (empacado primero para que el expand de la tabla no lo cubra) ──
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

        # ── FILA: HEADER DE RESULTADOS ──
        res_header_row = ctk.CTkFrame(content, fg_color="transparent")
        res_header_row.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            res_header_row,
            text="Resultados",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color=Theme.TEXT
        ).pack(side="left")

        # Botones de exportación (derecha)
        right_res = ctk.CTkFrame(res_header_row, fg_color="transparent")
        right_res.pack(side="right")

        # Botón exportar imagen
        try:
            pil_img_2 = Image.open(PathHelper.resource_path("images/icon/image.png"))
            png_img = ctk.CTkImage(light_image=pil_img_2, dark_image=pil_img_2, size=(18, 18))
        except Exception:
            png_img = None

        ctk.CTkButton(
            right_res, text="", image=png_img,
            fg_color=Theme.BLUE_BTN, hover_color=Theme.BLUE_BTN_HOVER,
            width=Theme.INPUT_H, height=Theme.INPUT_H, corner_radius=8,
            command=self._export_to_image
        ).pack(side="right", padx=(10, 0))

        # Botón exportar CSV
        try:
            pil_img_csv = Image.open(PathHelper.resource_path("images/icon/csv.png"))
            csv_img = ctk.CTkImage(light_image=pil_img_csv, dark_image=pil_img_csv, size=(18, 18))
        except Exception:
            csv_img = None

        ctk.CTkButton(
            right_res, text="", image=csv_img,
            fg_color=Theme.GREEN_BTN, hover_color=Theme.GREEN_BTN_HOVER,
            width=Theme.INPUT_H, height=Theme.INPUT_H, corner_radius=8,
            command=self._export_to_csv
        ).pack(side="right", padx=(10, 0))

        # ── TABLA (componente reutilizable DataTable) ──
        self.table = DataTable(content, h_scroll=False, show_checkboxes=True)
        self.table.pack(fill="both", expand=True, pady=(0, 8))

    # ════════════════════════════════════════════════════════
    #  BACKEND LOGIC
    # ════════════════════════════════════════════════════════
    def _show_result(self, message: str, color: str = None):
        if color:
            self.status_label.configure(text=message, text_color=color)
        else:
            self.status_label.configure(text=message)

    def ejecutar_script(self):
        self._show_result("⏳ Cargando datos...", "#397BB3")
        threading.Thread(target=self._load_data_background, daemon=True).start()

    def _load_data_background(self):
        results = self.controller.get_restore_data("master")
        self.after(0, self._on_data_loaded, results)

    def _on_data_loaded(self, results):
        if not results:
            self._show_result("No se encontraron datos", "#D50260")
            self.table.load_data([], [])
            return

        self._results_data = []
        for row in results:
            formatted_row = (
                row[0],
                row[1].strftime("%Y-%m-%d %H:%M:%S") if isinstance(row[1], datetime) else row[1],
                row[2].strftime("%Y-%m-%d %H:%M:%S") if isinstance(row[2], datetime) else row[2],
                row[3].strftime("%Y-%m-%d %H:%M:%S") if isinstance(row[3], datetime) else row[3],
                row[4]
            )
            self._results_data.append(formatted_row)

        self._show_result(f"✔ {len(results)} registros cargados", "#2E753A")
        self.table.load_data(self.HEADERS, self._results_data)

    # ════════════════════════════════════════════════════════
    #  EXPORTACIÓN
    # ════════════════════════════════════════════════════════
    def _export_to_csv(self):
        if not self._results_data:
            self._show_result("❌ No hay datos para exportar", "#D50260")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="restore_datos.csv",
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
            self._show_result("", "") # Limpiar etiqueta
            ToastNotification.show_success("Exportación Exitosa", "Archivo CSV exportado exitosamente")
        else:
            self._show_result("", "")
            ToastNotification.show_error("Error de Exportación", f"Error al exportar: {result}")

    def _export_to_image(self):
        selected_rows = self.table.get_selected_rows()
        if not selected_rows:
            self._show_result("❌ Seleccione al menos una fila", "#D50260")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png", initialfile="restore_datos.png",
            title="Guardar imagen de tabla",
            filetypes=[("PNG Image", "*.png"), ("Todos los archivos", "*.*")]
        )
        if not file_path:
            return

        self._show_result("⏳ Exportando imagen...", "#397BB3")

        try:
            col_widths  = [150, 150, 150, 150, 150]
            row_height  = 30
            padding     = 10
            title_height = 40
            total_width  = sum(col_widths) + padding * 2
            total_height = (len(selected_rows) + 1) * row_height + padding * 2 + title_height

            img  = Image.new("RGB", (total_width, total_height), color="white")
            draw = ImageDraw.Draw(img)

            try:
                font      = ImageFont.truetype("arial.ttf",   12)
                font_bold = ImageFont.truetype("arialbd.ttf", 12)
                font_title = ImageFont.truetype("arialbd.ttf", 16)
            except Exception:
                font = font_bold = font_title = ImageFont.load_default()

            header_bg    = (100, 54, 171)
            header_fg    = (255, 255, 255)
            row_bg_even  = (245, 245, 245)
            row_bg_odd   = (255, 255, 255)
            text_color   = (0, 0, 0)
            border_color = (200, 200, 200)

            ambiente = Helpers.get_text_server(self.controller.server)
            title_text = f"Restore BD - {ambiente}"
            bb_title = draw.textbbox((0, 0), title_text, font=font_title)
            draw.text(
                ((total_width - (bb_title[2] - bb_title[0])) // 2, padding),
                title_text, fill=(0, 0, 0), font=font_title
            )

            y, x = padding + title_height, padding
            for i, col_name in enumerate(self.HEADERS):
                draw.rectangle([x, y, x + col_widths[i], y + row_height], fill=header_bg)
                bb = draw.textbbox((0, 0), col_name, font=font_bold)
                draw.text(
                    (x + (col_widths[i] - (bb[2] - bb[0])) // 2, y + (row_height - 12) // 2),
                    col_name, fill=header_fg, font=font_bold
                )
                x += col_widths[i]
            y += row_height

            for row_idx, row_data in enumerate(selected_rows):
                x  = padding
                bg = row_bg_even if row_idx % 2 == 0 else row_bg_odd
                for i, cell in enumerate(row_data):
                    cell_text = str(cell) if cell else ""
                    draw.rectangle([x, y, x + col_widths[i], y + row_height], fill=bg, outline=border_color)
                    bb = draw.textbbox((0, 0), cell_text, font=font)
                    draw.text(
                        (x + (col_widths[i] - (bb[2] - bb[0])) // 2, y + (row_height - 12) // 2),
                        cell_text, fill=text_color, font=font
                    )
                    x += col_widths[i]
                y += row_height

            img.save(file_path, "PNG")
            self._show_result("", "") # Limpiar etiqueta
            ToastNotification.show_success("Exportación Exitosa", "Tabla exportada como imagen")
        except Exception as e:
            self._show_result("", "")
            ToastNotification.show_error("Error", f"Error al generar imagen: {str(e)}")

    def _copy_sql_to_clipboard(self):
        # Replicar exactamente la lógica de filtros de RestoreController.get_restore_data()
        server_config   = Helpers.get_server_config(self.controller.server) or {}
        allowed_suffixes = []
        for suf in server_config.get("ods_suffixes", []):
            if suf not in allowed_suffixes:
                allowed_suffixes.append(suf)
        for i, env in enumerate(server_config.get("environments", [])):
            if i > 0:
                suf = f"_{env}"
                if suf not in allowed_suffixes:
                    allowed_suffixes.append(suf)

        # ── WHERE clauses (mismo orden que el controller) ──
        where_clauses = [
            "rs.destination_database_name LIKE 'GEOBELCORP%'",
            "rs.destination_database_name LIKE 'SOPORTECONSULTORAS%'",
            "rs.destination_database_name LIKE 'APPCATALOGO%'",
            "(rs.destination_database_name LIKE 'Belcorp%' AND rs.destination_database_name NOT LIKE '%[_]%')",
            "(rs.destination_database_name LIKE 'PROL%' AND rs.destination_database_name NOT LIKE '%[_]%')",
            "(rs.destination_database_name LIKE 'ODS[_]%' AND LEN(rs.destination_database_name) = 6)",
            "rs.destination_database_name LIKE 'ODS[_]%[_]F%'",
        ]
        for suf in allowed_suffixes:
            where_clauses.append(f"rs.destination_database_name LIKE 'Belcorp%{suf}'")
            where_clauses.append(f"rs.destination_database_name LIKE 'PROL%{suf}'")
            where_clauses.append(f"rs.destination_database_name LIKE 'ODS%{suf}'")

        where_sql = "\n        OR ".join(where_clauses)

        # ── ORDER BY cases (mismo orden que el controller) ──
        order_cases = [
            "WHEN destination_database_name LIKE 'Belcorp%' AND destination_database_name NOT LIKE '%[_]%' THEN 1"
        ]
        idx = 2
        for suf in allowed_suffixes:
            order_cases.append(f"WHEN destination_database_name LIKE 'Belcorp%{suf}' THEN {idx}")
            idx += 1
        order_cases.append(f"WHEN destination_database_name LIKE 'ODS[_]%' AND LEN(destination_database_name) = 6 THEN {idx}")
        idx += 1
        for suf in allowed_suffixes:
            order_cases.append(f"WHEN destination_database_name LIKE 'ODS%{suf}' THEN {idx}")
            idx += 1
        order_cases.append(f"WHEN destination_database_name LIKE 'GEOBELCORP%' THEN {idx}"); idx += 1
        order_cases.append(f"WHEN destination_database_name LIKE 'SOPORTECONSULTORAS%' THEN {idx}"); idx += 1
        order_cases.append(f"WHEN destination_database_name LIKE 'APPCATALOGO%' THEN {idx}"); idx += 1
        order_cases.append(f"WHEN destination_database_name LIKE 'PROL%' AND destination_database_name NOT LIKE '%[_]%' THEN {idx}"); idx += 1
        for suf in allowed_suffixes:
            order_cases.append(f"WHEN destination_database_name LIKE 'PROL%{suf}' THEN {idx}")
            idx += 1

        order_sql = "\n        ".join(order_cases)

        sql = (
            f"-- Script generado por Restore DB\n"
            f"-- Servidor: {self.controller.server}\n\n"

            f"WITH LatestRestore AS (\n"
            f"    SELECT\n"
            f"        destination_database_name,\n"
            f"        MAX(restore_date) AS last_restore_date\n"
            f"    FROM msdb..restorehistory\n"
            f"    GROUP BY destination_database_name\n"
            f"),\n"
            f"FilteredRestore AS (\n"
            f"    SELECT\n"
            f"        rs.destination_database_name,\n"
            f"        rs.restore_date,\n"
            f"        bs.backup_start_date,\n"
            f"        bs.backup_finish_date,\n"
            f"        bs.database_name AS source_database_name\n"
            f"    FROM msdb..restorehistory rs\n"
            f"    INNER JOIN msdb..backupset bs\n"
            f"        ON rs.backup_set_id = bs.backup_set_id\n"
            f"    INNER JOIN msdb..backupmediafamily bmf\n"
            f"        ON bs.media_set_id = bmf.media_set_id\n"
            f"    INNER JOIN LatestRestore lr\n"
            f"        ON rs.destination_database_name = lr.destination_database_name\n"
            f"        AND rs.restore_date = lr.last_restore_date\n"
            f"    WHERE\n"
            f"        {where_sql}\n"
            f")\n"
            f"SELECT\n"
            f"    destination_database_name,\n"
            f"    restore_date,\n"
            f"    backup_start_date,\n"
            f"    backup_finish_date,\n"
            f"    source_database_name\n"
            f"FROM FilteredRestore\n"
            f"ORDER BY\n"
            f"    CASE\n"
            f"        {order_sql}\n"
            f"        ELSE 999\n"
            f"    END,\n"
            f"    restore_date DESC;\n"
        )

        try:
            self.clipboard_clear()
            self.clipboard_append(sql)
            self.update()
            ToastNotification.show_success(
                "Script copiado",
                "Se ha copiado el script de Restore DB al portapapeles."
            )
        except Exception as e:
            ToastNotification.show_error("Error", f"No se pudo copiar: {e}")

