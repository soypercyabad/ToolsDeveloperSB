import tkinter as tk
from tkinter import ttk
import pytz
import customtkinter as ctk
from utils.helpers import Helpers
import os
import ctypes

from utils.theme import Theme
from utils.path import PathHelper
from utils.validateVersion import ValidateVersion

class OrigenPedidoView(ctk.CTkToplevel):

    _RED_BTN = "#BB4263"
    _RED_BTN_HOVER = "#9D314E"



    def __init__(self, controller):
        super().__init__()
        self.validator = controller
        self.title("Validador de Origen de Pedido")
        self.resizable(False, False)
        self.configure(fg_color=Theme.WHITE)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()

        Theme.load_custom_fonts()

        self.geometry("680x420")
        self._build_ui()
        self.after(100, self._center_window)

    def _center_window(self):
        Helpers.center_window(self)

    def _build_ui(self):
        # ── HEADER ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="Validador Origen PedidoWeb",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF",
        ).pack(side="left", padx=24, pady=(10, 4))

        # ── CONTENT ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=(24, 0))

        # ── FORM ROW ──
        form_frame = ctk.CTkFrame(content, fg_color="transparent")
        form_frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            form_frame, text="Origen de Pedido",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18), text_color=Theme.TEXT
        ).pack(side="left", padx=(0, 16))

        self.cuv_entry = ctk.CTkEntry(
            form_frame, width=Theme.INPUT_W, height=Theme.INPUT_H,
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER, border_width=2, corner_radius=8,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),
            text_color=Theme.TEXT, placeholder_text="10078452", placeholder_text_color="#999999"
        )
        self.cuv_entry.pack(side="left", padx=(0, 15))
        
        self.cuv_entry._entry.grid_configure(pady=(6, 2))
        if hasattr(self.cuv_entry, '_placeholder_label'):
            self.cuv_entry._placeholder_label.grid_configure(pady=(6, 2))

        vcmd = (self.register(self.validate_origen), '%P')
        self.cuv_entry._entry.configure(validate='key', validatecommand=vcmd)

        self.btn_validar = ctk.CTkButton(
            form_frame, text="Validar",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=Theme.INPUT_H, width=100,
            command=self._validate_and_show
        )
        self.btn_validar.pack(side="left", padx=(0, 10))
        if hasattr(self.btn_validar, '_text_label'):
            self.btn_validar._text_label.grid_configure(pady=(4, 0))

        self.btn_limpiar = ctk.CTkButton(
            form_frame, text="Limpiar",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
            fg_color=self._RED_BTN, hover_color=self._RED_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=Theme.INPUT_H, width=100,
            command=self._clear_form
        )
        self.btn_limpiar.pack(side="left")
        if hasattr(self.btn_limpiar, '_text_label'):
            self.btn_limpiar._text_label.grid_configure(pady=(4, 0))

        # ── LÍNEA SEPARADORA SUAVE ──
        ctk.CTkFrame(content, height=2, fg_color="#DFDFDF").pack(fill="x", pady=(0, 12))

        # ── RESULTADOS SECTION ──
        ctk.CTkLabel(
            content, text="Resultados",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18), text_color=Theme.TEXT
        ).pack(anchor="w", pady=(0, 8))

        self.result_box = ctk.CTkFrame(
            content, fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER,
            border_width=2, corner_radius=8
        )
        self.result_box.pack(fill="both", expand=True)
        # No ponemos pack_propagate(False) si queremos que se adapte o sí? 
        # La figura dice que hay un box predeterminado. Usaremos pack_propagate(False)
        self.result_box.pack_propagate(False)

        # ── FOOTER ──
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

        # Binding para la tecla Enter
        self.cuv_entry.bind('<Return>', lambda e: self._validate_and_show())

    def validate_origen(self, new_value):
        # Permite solo dígitos y hasta 7 dígitos
        return new_value == "" or (new_value.isdigit() and len(new_value) <= 7)

    def _clear_result_box(self):
        for widget in self.result_box.winfo_children():
            widget.destroy()

    def _show_result_message(self, msg, color="#1E1E1E", icon=""):
        self._clear_result_box()
        wrapper = ctk.CTkFrame(self.result_box, fg_color="transparent")
        wrapper.pack(expand=True)
        
        ctk.CTkLabel(
            wrapper, text=f"{icon} {msg}".strip(),
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),
            text_color=color, anchor="center"
        ).pack()

    def _set_status(self, msg, color="#1E1E1E"):
        self.status_label.configure(text=msg, text_color=color)

    def _clear_form(self):
        """Limpia el formulario"""
        self.cuv_entry.delete(0, tk.END)
        self._clear_result_box()
        self._set_status("")
        self.cuv_entry.focus()

    def _validate_and_show(self):
        cuv = self.cuv_entry.get().strip()

        if not cuv:
            self._clear_result_box()
            return self._set_status("❌ Por favor ingrese un origen de pedido.", "#D50260")

        self.btn_validar.configure(state="disabled")
        self._set_status("⏳ Validando...", "#397BB3")
        self.update_idletasks()

        try:
            result = self.validator.validate_cuv(cuv)

            if not result.is_valid:
                self._clear_result_box()
                self._set_status(f"❌ Error en el origen: {result.error_message}", "#D50260")
                return

            self._set_status("✔ Validación exitosa", "#2E753A")
            
            # Convertir timestamp
            lima_tz = pytz.timezone('America/Lima')
            timestamp_local = result.timestamp.astimezone(lima_tz).strftime('%Y-%m-%d %H:%M:%S')

            # Dict con los valores a mostrar
            values = {
                "Timestamp": timestamp_local,
                "Origen": result.cuv,
                "Dispositivo": result.dispositivo,
                "Pagina": result.pagina,
                "Palanca": result.palanca,
                "Seccion": result.seccion,
            }

            self._clear_result_box()
            
            # Margen interno mas compacto para evitar que el alto crezca y se corte abajo
            inner_content = ctk.CTkFrame(self.result_box, fg_color="transparent")
            inner_content.pack(anchor="w", padx=30, pady=12)

            for key, value in values.items():
                row = ctk.CTkFrame(inner_content, fg_color="transparent")
                row.pack(fill="x", pady=0)
                
                # Viñeta (size=14 en lugar de 18 para que la fila no tenga sobre-alto invisible)
                ctk.CTkLabel(
                    row, text="•  ", font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
                    text_color=Theme.TEXT
                ).pack(side="left")

                # Llave negrita con un solo espacio natural al final
                ctk.CTkLabel(
                    row, text=f"{key}: ", font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
                    text_color=Theme.TEXT
                ).pack(side="left")

                # Texto regular del valor consecutivo, empujado 1 pixel hacia arriba (pady=(0, 2))
                # para alinear su base con el texto SemiBold
                val_str = str(value).strip() if value is not None else ""
                ctk.CTkLabel(
                    row, text=val_str, font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=14),
                    text_color=Theme.TEXT
                ).pack(side="left", pady=(0, 2))

        except Exception as e:
            self._clear_result_box()
            self._set_status(f"❌ Error interno: {str(e)}", "#D50260")

        finally:
            self.btn_validar.configure(state="normal")


