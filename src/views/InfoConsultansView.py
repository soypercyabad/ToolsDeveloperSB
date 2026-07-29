from sys import maxsize
import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
import threading
import os
import tempfile
import webbrowser
from PIL import Image

from utils.theme import Theme
from utils.validateVersion import ValidateVersion
from utils.path import PathHelper
from utils.helpers import Helpers
from views.components.DataTable import DataTable
from views.components.ToastNotification import ToastNotification



class InfoConsultansView(ctk.CTkToplevel):
    """Vista de Detalle de Consultora, siguiendo fielmente el diseño de Figma."""

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.title("Datos de Consultora")
        self.resizable(False, False)
        self.configure(fg_color=Theme.BG_MAIN)
        Helpers.set_window_icon(self)
        self.current_version = ValidateVersion.get_app_version()

        self._tag_colors = {
            "success": "#2E753A",
            "error": "#D50260",
            "info": "#397BB3",
        }

        # Datos cargados actualmente
        self.consultant_data = None
        self.active_tab = "Datos"
        self._ctk_images = []

        Theme.load_custom_fonts()

        # Ajuste de tamaño premium para todos los elementos (ancho x alto)
        self.geometry("980x580")
        self._build_ui()
        self.after(100, self._center_and_load)

    def _center_and_load(self):
        Helpers.center_window(self)
        self.listar_bases_datos()

    def _create_inline_copy_button(self, parent, lbl_val):
        """Crea un botón pequeño de copiar discreto al lado del texto."""
        btn = ctk.CTkLabel(
            parent, text="" if self._copy_icon_img else "📋",
            image=self._copy_icon_img,
            fg_color="transparent", cursor="hand2",
            width=16, height=16, corner_radius=4
        )
        
        def _on_click(e):
            val = lbl_val.cget("text")
            if val and val != "-":
                clean_val = val.strip()
                if " - " in clean_val:
                    clean_val = clean_val.split(" - ")[-1].strip()
                
                try:
                    self.clipboard_clear()
                    self.clipboard_append(clean_val)
                    self.update()
                    ToastNotification.show_success("Copiado", f"Valor '{clean_val}' copiado al portapapeles.")
                except Exception as err:
                    ToastNotification.show_error("Error", f"No se pudo copiar: {err}")

        def _on_enter(e):
            btn.configure(fg_color="#D8D8D8")
        def _on_leave(e):
            btn.configure(fg_color="transparent")

        btn.bind("<Button-1>", _on_click)
        btn.bind("<Enter>", _on_enter)
        btn.bind("<Leave>", _on_leave)
        return btn

    def _set_copiable_value(self, lbl_val, copy_btn, value):
        """Asigna el valor a la etiqueta y muestra/oculta el botón de copiar según corresponda."""
        lbl_val.configure(text=value)
        if copy_btn:
            clean = str(value).strip()
            if clean and clean != "-" and clean.lower() != "none" and clean.lower() != "null":
                copy_btn.pack(side="left", padx=(5, 0))
            else:
                copy_btn.pack_forget()

    def _build_ui(self):
        self._configure_combobox_style()

        # Cargar icono de copiar pequeño
        try:
            icon_path = PathHelper.resource_path("images/icon/copy.png")
            pil_img = Image.open(icon_path)
            self._copy_icon_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(14, 14))
        except Exception:
            self._copy_icon_img = None

        server_label = Helpers.get_text_server(self.controller.server) or self.controller.server
        server_label = server_label.split("(")[0].strip().split()[-1]

        # ── HEADER PRINCIPAL ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", side="top", padx=0, pady=(10, 0), anchor="n")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"Datos de Consultora - {server_label}",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF",
        ).pack(side="left", padx=24, pady=(10, 4))

        # ── FOOTER DE LA VENTANA ──
        # Definir y empaquetar el footer antes del contenedor principal
        # para que reserve su espacio inferior y no sea empujado fuera.
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", side="bottom", padx=20, pady=(2, 8))

        self.lbl_status = ctk.CTkLabel(
            footer, text="", font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.TEXT
        )
        self.lbl_status.pack(side="left")

        ctk.CTkLabel(
            footer, text=f"Versión {self.current_version}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE,
        ).pack(side="right")

        # ── CONTENEDOR CENTRAL ──
        self.main_content = ctk.CTkFrame(self, fg_color="transparent")
        self.main_content.pack(fill="both", expand=True, padx=20, pady=(15, 5))

        # ── FILA DE BÚSQUEDA (CENTRADA HORIZONTALMENTE) ──
        search_row = ctk.CTkFrame(self.main_content, fg_color="transparent")
        search_row.pack(fill="x", pady=(5, 12))

        search_inner = ctk.CTkFrame(search_row, fg_color="transparent")
        search_inner.pack(anchor="center")

        # Base datos
        lbl_db = ctk.CTkLabel(
            search_inner, text="Base datos",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color=Theme.TEXT
        )
        lbl_db.pack(side="left", padx=(0, 10))

        db_wrapper = ctk.CTkFrame(
            search_inner, fg_color=Theme.INPUT_BG, corner_radius=8,
            width=220, height=36, border_width=2, border_color=Theme.INPUT_BORDER
        )
        db_wrapper.pack(side="left", padx=(0, 20))
        db_wrapper.pack_propagate(False)

        self.combo_database = ttk.Combobox(
            db_wrapper, font=(Theme.FONT_MEDIUM, 11),
            state="readonly", style="Rounded.TCombobox"
        )
        self.combo_database.pack(fill="both", expand=True, padx=4, pady=4)

        # Cod. Consultora
        lbl_cod = ctk.CTkLabel(
            search_inner, text="Cod. Consultora",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color=Theme.TEXT
        )
        lbl_cod.pack(side="left", padx=(0, 10))

        self.entry_consultora = ctk.CTkEntry(
            search_inner, width=220, height=36,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER,
            corner_radius=8, placeholder_text="01245805044",
            text_color=Theme.TEXT
        )
        self.entry_consultora.pack(side="left", padx=(0, 20))
        self.entry_consultora.bind("<Return>", lambda e: self.procesar_buscar())

        # Botón Buscar
        self.btn_buscar = ctk.CTkButton(
            search_inner, text="Consultar",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color=Theme.WHITE, corner_radius=8,
            width=220, height=36,
            command=self.procesar_buscar
        )
        self.btn_buscar.pack(side="left")

        # ── CONTENEDOR CON BORDE MORADO PARA TODO EL CONTENIDO INTERIOR ──
        # La caja contenedora que engloba las pestañas, la cabecera común y el contenido.
        self.tabs_border_frame = ctk.CTkFrame(
            self.main_content, fg_color="#FFFFFF",
            border_color="#6436AB", border_width=1.5, corner_radius=12
        )
        self.tabs_border_frame.pack(fill="both", expand=True, pady=(2, 0))

        # ── SECCIÓN DE PESTAÑAS (TABS) colocados DENTRO del frame bordeado en la parte superior ──
        self.tabs_nav = ctk.CTkFrame(self.tabs_border_frame, fg_color="transparent", height=40)
        self.tabs_nav.pack(fill="x", padx=12, pady=(12, 0))
        self.tabs_nav.pack_propagate(False)

        self.tab_buttons = {}
        tab_names = [
            "Datos", "Estado Consultora", "Estado Cuenta", 
            "Pedido Facturado", "Paq. Documentario", "Pedido"
        ]
        
        for name in tab_names:
            btn = ctk.CTkButton(
                self.tabs_nav, text=name,
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
                fg_color="transparent", text_color="#1E1E1E",
                hover_color="#F2F2F2", corner_radius=8,
                width=120, height=32,
                command=lambda n=name: self._select_tab(n)
            )
            btn.pack(side="left", padx=(0, 4))
            self.tab_buttons[name] = btn

        # ── 1. CABECERA COMÚN DE DATOS DE CONSULTORA (banda lila claro) ──
        self.common_panel = ctk.CTkFrame(self.tabs_border_frame, fg_color="#F5F0FB", corner_radius=8)
        self.common_panel.pack(fill="x", padx=12, pady=(8, 12))

        # Configurar Grid de la cabecera lila (50/50 exacto)
        self.common_panel.grid_rowconfigure(0, weight=1)
        self.common_panel.grid_columnconfigure(0, weight=1, uniform="common_col")
        self.common_panel.grid_columnconfigure(1, weight=1, uniform="common_col")

        left_common = ctk.CTkFrame(self.common_panel, fg_color="transparent")
        left_common.grid(row=0, column=0, sticky="nsew", padx=(5, 10))
        left_common.grid_columnconfigure(0, minsize=190)
        left_common.grid_columnconfigure(1, weight=1)

        right_common = ctk.CTkFrame(self.common_panel, fg_color="transparent")
        right_common.grid(row=0, column=1, sticky="nsew", padx=(10, 5))
        right_common.grid_columnconfigure(0, minsize=175)
        right_common.grid_columnconfigure(1, weight=1)

        self.lbl_head_nombre = self._create_header_label(left_common, "Nombre Completo:", "-", 0)[0]
        self.lbl_head_region = self._create_header_label(right_common, "Región:", "-", 0)[0]
        self.lbl_head_usuario, self.copy_btn_head_usuario = self._create_header_label(left_common, "Cod. Usuario:", "-", 1, is_copiable=True)
        self.lbl_head_zona = self._create_header_label(right_common, "Zona:", "-", 1)[0]
        self.lbl_head_id, self.copy_btn_head_id = self._create_header_label(left_common, "Consultora ID:", "-", 2, is_copiable=True)
        self.lbl_head_seccion = self._create_header_label(right_common, "Sección:", "-", 2)[0]

        # ── 2. ÁREA DE CONTENIDO ESPECÍFICO DE CADA TAB ──
        self.tab_content_area = ctk.CTkFrame(self.tabs_border_frame, fg_color="transparent")
        self.tab_content_area.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # Crear frames para cada pestaña
        self.frames = {}
        self._create_tab_datos()
        self._create_tab_estado_consultora()
        self._create_tab_estado_cuenta()
        self._create_tab_pedido_facturado()
        self._create_tab_paq_documentario()
        self._create_tab_pedido()

        # Inicializar geometrías de todas las pestañas empaquetándolas una vez
        for name in ["Datos", "Estado Consultora", "Estado Cuenta", "Pedido Facturado", "Paq. Documentario", "Pedido"]:
            self._select_tab(name)
        # Seleccionar por defecto la pestaña "Datos" al inicio
        self._select_tab("Datos")



    # ─────────────────────────────────────────────────────────
    #  Creación de Sub-Frames por Pestaña
    # ─────────────────────────────────────────────────────────

    def _create_header_label(self, parent, label_text, default_val, row, is_copiable=False):
        """Crea un par de etiquetas (Clave: Valor en morado) para la cabecera común."""
        # Margen interno: 12px arriba en fila 0, 12px abajo en fila 2, y 4px intermedio
        if row == 0:
            pady_val = (12, 1)
        elif row == 2:
            pady_val = (1, 12)
        else:
            pady_val = (1, 1)

        lbl_key = ctk.CTkLabel(
            parent, text=label_text,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            text_color="#1E1E1E", anchor="w"
        )
        lbl_key.grid(row=row, column=0, sticky="w", pady=pady_val, padx=(10, 10))

        # Contenedor para el valor y el botón de copiar si aplica
        val_frame = ctk.CTkFrame(parent, fg_color="transparent")
        val_frame.grid(row=row, column=1, sticky="w", pady=pady_val, padx=10)

        lbl_val = ctk.CTkLabel(
            val_frame, text=default_val,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            text_color="#5936AA", anchor="w"
        )
        lbl_val.pack(side="left")

        copy_btn = None
        if is_copiable:
            copy_btn = self._create_inline_copy_button(val_frame, lbl_val)
            copy_btn.pack(side="left", padx=(5, 0))
            copy_btn.pack_forget()

        return lbl_val, copy_btn

    def _create_tab_datos(self):
        """Pestaña 1: Datos de la Consultora en grid perfectamente alineado."""
        frame = ctk.CTkFrame(self.tab_content_area, fg_color="transparent")
        self.frames["Datos"] = frame

        # Layout en 2 columnas mediante grid de pesos uniformes (50/50 exacto)
        frame.grid_columnconfigure(0, weight=1, uniform="datos_col")
        frame.grid_columnconfigure(1, weight=1, uniform="datos_col")

        # ── SECCIÓN SUPERIOR: Direcciones a todo el ancho (Spanning both columns) ──
        top_frame = ctk.CTkFrame(frame, fg_color="transparent")
        top_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 0), padx=(0, 0))
        top_frame.grid_columnconfigure(0, minsize=195) # Mantiene la alineación perfecta del inicio de la clave
        top_frame.grid_columnconfigure(1, weight=1)

        # ── SECCIÓN INFERIOR: Columnasr Izquierda y Derecha para los demás datos ──
        left_col = ctk.CTkFrame(frame, fg_color="transparent")
        left_col.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        left_col.grid_columnconfigure(0, minsize=180) # Fija el ancho de la columna clave
        left_col.grid_columnconfigure(1, weight=1)

        right_col = ctk.CTkFrame(frame, fg_color="transparent")
        right_col.grid(row=1, column=1, sticky="nsew", padx=(10, 5))
        right_col.grid_columnconfigure(0, minsize=160)
        right_col.grid_columnconfigure(1, weight=1)

        lbl_doc, self.copy_btn_num_documento = self._create_field_grid_row(left_col, "Num. Documento:", 1, is_copiable=True)

        self.lbl_datos = {
            "DireccionDomicilio": self._create_field_grid_row(top_frame, "Dirección domicilio:", 0, wraplength=650)[0],
            "DireccionEntrega": self._create_field_grid_row(top_frame, "Dirección entrega:", 1, wraplength=650)[0],
            
            "CorreoElectronico": self._create_field_grid_row(left_col, "Correo electrónico:", 0)[0],
            "Num. Documento": lbl_doc,
            "FechaNacimiento": self._create_field_grid_row(left_col, "Fech. de Nacimiento:", 2)[0],
            "ComproOfertaWeb": self._create_field_grid_row(left_col, "¿Compró oferta web\núlt. campaña?:", 3, key_wraplength=220)[0],

            "CorreoValidado": self._create_field_grid_row(right_col, "¿Correo validado?:", 0)[0],
            "Telefono": self._create_field_grid_row(right_col, "Teléfono:", 1)[0],
            "EstadoCivil": self._create_field_grid_row(right_col, "Estado civil:", 2)[0],
            "EnvioCatalogos": self._create_field_grid_row(right_col, "¿Envió catálogos\núlt. campaña?:", 3, key_wraplength=220)[0],
        }

    def _create_tab_estado_consultora(self):
        """Pestaña 2: Estado de la Consultora."""
        frame = ctk.CTkFrame(self.tab_content_area, fg_color="transparent")
        self.frames["Estado Consultora"] = frame

        # Sólida alineación simétrica (50/50 exacto)
        frame.grid_columnconfigure(0, weight=1, uniform="estado_col")
        frame.grid_columnconfigure(1, weight=1, uniform="estado_col")
        frame.grid_rowconfigure(0, weight=1)

        left_col = ctk.CTkFrame(frame, fg_color="transparent")
        left_col.grid(row=0, column=0, sticky="nsew", padx=(5, 10))
        left_col.grid_columnconfigure(0, minsize=160)
        left_col.grid_columnconfigure(1, weight=1)

        right_col = ctk.CTkFrame(frame, fg_color="transparent")
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 5))
        right_col.grid_columnconfigure(0, minsize=160) # Ajustado a 240 para simetría premium con el Tab 1
        right_col.grid_columnconfigure(1, weight=1)

        self.lbl_estado = {
            "EstadoConsultora": self._create_field_grid_row(left_col, "Estado Consultora:", 0)[0],
            "PedidoAutorizado": self._create_field_grid_row(left_col, "Pedido Autorizado :", 1)[0],
            "MontoMaximo": self._create_field_grid_row(left_col, "Monto Máximo:", 2)[0],
            "UltimaCampaniaFacturada": self._create_field_grid_row(left_col, "Ultima Campaña\nFacturada:", 3, key_wraplength=220)[0],
            "SaldoActual": self._create_field_grid_row(left_col, "Monto Saldo Actual:", 4)[0],

            "Segmento": self._create_field_grid_row(right_col, "Segmento Cons.:", 0)[0],
            "CampaniaIngreso": self._create_field_grid_row(right_col, "Camp. Ingreso:", 1)[0],
            "MontoMinimo": self._create_field_grid_row(right_col, "Monto Mínimo:", 2)[0],
            "MontoUltimaCampania": self._create_field_grid_row(right_col, "Monto Ultima\nCamp. Facturada:", 3, key_wraplength=220)[0],
        }

    def _create_field_grid_row(self, parent, label_text, row, wraplength=0, key_wraplength=0, is_copiable=False):
        """Crea una clave y valor dentro de un grid con alineación perfecta."""
        lbl_key = ctk.CTkLabel(
            parent, text=label_text,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            text_color="#1E1E1E", anchor="w"
        )
        if key_wraplength > 0:
            lbl_key.configure(wraplength=key_wraplength, justify="left")
        lbl_key.grid(row=row, column=0, sticky="w", pady=1, padx=(10, 10))

        # Contenedor para el valor y el botón de copiar si aplica
        val_frame = ctk.CTkFrame(parent, fg_color="transparent")
        val_frame.grid(row=row, column=1, sticky="w", pady=1, padx=10)

        lbl_val = ctk.CTkLabel(
            val_frame, text="-",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color="#343434", anchor="w"
        )
        if wraplength > 0:
            lbl_val.configure(wraplength=wraplength, justify="left")
        lbl_val.pack(side="left")

        copy_btn = None
        if is_copiable:
            copy_btn = self._create_inline_copy_button(val_frame, lbl_val)
            copy_btn.pack(side="left", padx=(5, 0))
            copy_btn.pack_forget()

        return lbl_val, copy_btn

    def _create_tab_estado_cuenta(self):
        """Pestaña 3: Estado de Cuenta (Tabla)."""
        frame = ctk.CTkFrame(self.tab_content_area, fg_color="transparent")
        self.frames["Estado Cuenta"] = frame

        # ── Primero empacar la fila inferior (Monto a pagar) para reservar el espacio abajo ──
        bottom_row = ctk.CTkFrame(frame, fg_color="transparent")
        bottom_row.pack(fill="x", side="bottom", pady=(4, 0))

        self.lbl_total_cta_box = ctk.CTkFrame(
            bottom_row, fg_color="#FFFFFF", border_color="#6436AB", border_width=1.5, corner_radius=8
        )
        self.lbl_total_cta_box.pack(side="right", padx=(0, 2))

        ctk.CTkLabel(
            self.lbl_total_cta_box, text="Total Monto a Pagar: ",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=13),
            text_color="#4A206A"
        ).pack(side="left", padx=(12, 2), pady=6)

        self.lbl_total_cta = ctk.CTkLabel(
            self.lbl_total_cta_box, text="S/. 0.00",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=13),
            text_color="#4A206A"
        )
        self.lbl_total_cta.pack(side="left", padx=(2, 12), pady=6)
        table_wrapper = ctk.CTkFrame(frame, fg_color="transparent")
        table_wrapper.pack(fill="both", expand=True, pady=(5, 4))
        table_wrapper.pack_propagate(False)

        self.table_cuenta = DataTable(table_wrapper, h_scroll=False)
        self.table_cuenta.pack(fill="both", expand=True)

    def _create_tab_pedido_facturado(self):
        """Pestaña 4: Pedidos Facturados (Tabla)."""
        frame = ctk.CTkFrame(self.tab_content_area, fg_color="transparent")
        self.frames["Pedido Facturado"] = frame

        # Tabla
        table_wrapper = ctk.CTkFrame(frame, fg_color="transparent")
        table_wrapper.pack(fill="both", expand=True, pady=(5, 2))
        table_wrapper.pack_propagate(False)

        self.table_facturado = DataTable(table_wrapper, h_scroll=False)
        self.table_facturado.pack(fill="both", expand=True)

    def _create_tab_paq_documentario(self):
        """Pestaña 5: Paquete Documentario según diseño de Figma."""
        frame = ctk.CTkFrame(self.tab_content_area, fg_color="transparent")
        self.frames["Paq. Documentario"] = frame

        # Cargar icono de descarga desde assets
        try:
            icon_path = PathHelper.resource_path("images/icon/paqdoc.png")
            pil_img = Image.open(icon_path)
            self.paqdoc_icon_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(24, 24))
        except Exception as e:
            print(f"Error cargando paqdoc.png: {e}")
            self.paqdoc_icon_img = None
     
        # ── Control Bar (Seleccionar campaña) ──
        control_bar = ctk.CTkFrame(frame, fg_color="transparent")
        control_bar.pack(fill="x", padx=15, pady=(10, 15), anchor="w")

        ctk.CTkLabel(
            control_bar, text="Seleccionar campaña",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color=Theme.TEXT
        ).pack(anchor="w", side="left", padx=(0, 10))

        combo_wrapper = ctk.CTkFrame(
            control_bar, fg_color=Theme.INPUT_BG, corner_radius=8,
            width=160, height=36, border_width=2, border_color=Theme.INPUT_BORDER
        )
        combo_wrapper.pack(side="left", padx=(0, 15))
        combo_wrapper.pack_propagate(False)

        self.combo_campania_doc = ttk.Combobox(
            combo_wrapper, font=(Theme.FONT_MEDIUM, 11),
            state="readonly", style="Rounded.TCombobox"
        )
        self.combo_campania_doc.pack(fill="both", expand=True, padx=4, pady=4)
        
        # Botón Consultar
        self.btn_consultar_doc = ctk.CTkButton(
            control_bar, text="Consultar",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color=Theme.WHITE, corner_radius=8,
            width=100, height=36,
            command=self._consultar_paquete_documentario
        )
        self.btn_consultar_doc.pack(side="left")

        # ── TABLA NATIVA DE PAQUETE DOCUMENTARIO ──
        # Usamos el componente reutilizable y unificado DataTable
        self.table_doc = DataTable(
            frame,
            h_scroll=False,
            height=120,
            on_right_click=self._on_doc_row_click
        )
        self.table_doc.pack(fill="x", padx=15, pady=5)
        
        # Configurar mensaje de estado inicial en el empty state de la DataTable
        self.table_doc.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar")

    def _create_tab_pedido(self):
        """Pestaña 6: Pedidos."""
        frame = ctk.CTkFrame(self.tab_content_area, fg_color="transparent")
        self.frames["Pedido"] = frame

        # ── Control Bar (Seleccionar campaña) ──
        control_bar = ctk.CTkFrame(frame, fg_color="transparent")
        control_bar.pack(fill="x", padx=15, pady=(10, 5), anchor="w")

        ctk.CTkLabel(
            control_bar, text="Seleccionar campaña",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color=Theme.TEXT
        ).pack(anchor="w", side="left", padx=(0, 10))

        combo_wrapper = ctk.CTkFrame(
            control_bar, fg_color=Theme.INPUT_BG, corner_radius=8,
            width=160, height=36, border_width=2, border_color=Theme.INPUT_BORDER
        )
        combo_wrapper.pack(side="left", padx=(0, 15))
        combo_wrapper.pack_propagate(False)

        self.combo_campania_pedidos = ttk.Combobox(
            combo_wrapper, font=(Theme.FONT_MEDIUM, 11),
            state="readonly", style="Rounded.TCombobox"
        )
        self.combo_campania_pedidos.pack(fill="both", expand=True, padx=4, pady=4)
        
        # Botón para buscar informacion del pedido
        self.btn_consultar_pedido = ctk.CTkButton(
            control_bar, text="Consultar pedido",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            fg_color=Theme.PURPLE_BTN, hover_color=Theme.PURPLE_BTN_HOVER,
            text_color=Theme.WHITE, corner_radius=8,
            width=160, height=36,
            command=self._consultar_pedido_data
        )
        self.btn_consultar_pedido.pack(side="left")

        try:
            pil_img_del = Image.open(PathHelper.resource_path("images/icon/delete.png"))
            delete_img = ctk.CTkImage(light_image=pil_img_del, dark_image=pil_img_del, size=(24, 24))
            self._ctk_images.append(delete_img)
        except Exception:
            delete_img = None

        self.btn_delete_pedido = ctk.CTkButton(
            control_bar, text="", image=delete_img,
            fg_color=Theme.RED_BTN, hover_color=Theme.RED_BTN_HOVER,
            width=36, height=36, corner_radius=8,
            command=self._confirmar_eliminar_pedido
        )
        self.btn_delete_pedido.pack(side="left", padx=(10, 5))

        # ── CONTENEDOR SCROLLABLE PARA LAS TABLAS ──
        # Usamos CTkScrollableFrame para que se pueda hacer scroll vertical.
        scroll_container = ctk.CTkScrollableFrame(frame, fg_color="transparent")
        scroll_container.pack(fill="both", expand=True, padx=15, pady=(5, 5))

        # 1. Tabla Pedido Web
        self._create_section_title(scroll_container, "➤ Pedido Web")
        self.table_pedido_web = DataTable(scroll_container, h_scroll=True, height=120)
        self.table_pedido_web.pack(fill="x", pady=(0, 15))
        self.table_pedido_web.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")

        # 2. Tabla Pedido Web Detalle
        self._create_section_title(scroll_container, "➤ Pedido Web Detalle")
        self.table_pedido_web_detalle = DataTable(scroll_container, h_scroll=False, height=120)
        self.table_pedido_web_detalle.pack(fill="x", pady=(0, 15))
        self.table_pedido_web_detalle.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")

        # 3. Tabla Pedido Web Detalle Descompuesto
        self._create_section_title(scroll_container, "➤ Pedido Web Detalle Descompuesto")
        self.table_pedido_web_detalle_desc = DataTable(scroll_container, h_scroll=False, height=120)
        self.table_pedido_web_detalle_desc.pack(fill="x", pady=(0, 15))
        self.table_pedido_web_detalle_desc.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")

        # 4. Tabla Pedido Web Set
        self._create_section_title(scroll_container, "➤ Pedido Web Set")
        self.table_pedido_web_set = DataTable(scroll_container, h_scroll=False, height=120)
        self.table_pedido_web_set.pack(fill="x", pady=(0, 15))
        self.table_pedido_web_set.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")

        # 5. Tabla Pedido Web Set Detalle
        self._create_section_title(scroll_container, "➤ Pedido Web Set Detalle")
        self.table_pedido_web_set_detalle = DataTable(scroll_container, h_scroll=False, height=120)
        self.table_pedido_web_set_detalle.pack(fill="x", pady=(0, 15))
        self.table_pedido_web_set_detalle.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")

    def _create_section_title(self, parent, text):
        lbl = ctk.CTkLabel(
            parent, text=text,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14, weight="bold"),
            text_color="#1E1E1E", anchor="w"
        )
        lbl.pack(fill="x", pady=(5, 5))

    def _consultar_pedido_data(self):
        """Consulta toda la información de pedidos (las 5 tablas) para la campaña seleccionada en segundo plano."""
        if not self.consultant_data:
            ToastNotification.show_warning("Sin datos", "Realice una búsqueda de consultora primero.")
            return

        campania = self.combo_campania_pedidos.get()
        if not campania:
            ToastNotification.show_warning("Seleccionar campaña", "Debe elegir una campaña de la lista.")
            return

        # Desactivar botón y limpiar tablas mostrando animación
        self.btn_consultar_pedido.configure(state="disabled", text="Consultando...")
        self.table_pedido_web.clear()
        self.table_pedido_web_detalle.clear()
        self.table_pedido_web_detalle_desc.clear()
        self.table_pedido_web_set.clear()
        self.table_pedido_web_set_detalle.clear()

        self.table_pedido_web.empty_label.configure(text="⏳ Buscando datos de Pedido Web...")
        self.table_pedido_web_detalle.empty_label.configure(text="⏳ Buscando datos de Pedido Web Detalle...")
        self.table_pedido_web_detalle_desc.empty_label.configure(text="⏳ Buscando datos de Pedido Web Detalle Descompuesto...")
        self.table_pedido_web_set.empty_label.configure(text="⏳ Buscando datos de Pedido Web Set...")
        self.table_pedido_web_set_detalle.empty_label.configure(text="⏳ Buscando datos de Pedido Web Set Detalle...")

        db = self.combo_database.get()
        h = self.consultant_data["header"]
        consultora_id = h.get("ConsultoraID")

        # Iniciar consulta en un hilo
        threading.Thread(
            target=self._consultar_pedido_background,
            args=(db, consultora_id, campania),
            daemon=True
        ).start()

    def _consultar_pedido_background(self, db, consultora_id, campania):
        res = self.controller.get_pedido_web_data(db, consultora_id, campania)
        self.after(0, self._on_consultar_pedido_complete, res, campania)

    def _on_consultar_pedido_complete(self, res, campania):
        self.btn_consultar_pedido.configure(state="normal", text="Consultar pedido")

        # 1. Cargar Pedido Web
        headers_pw = ["Adelanto", "RPE", "Nro. Pedido", "Campaña", "Fecha Registro", "Fecha Reserva", "Estado", "TotalPROL", "Bloqueado", "Enviado", "GPRSB", "Val. Abierta"]
        self.table_pedido_web.load_data(headers_pw, res.get("pedido_web", []))

        # 2. Cargar Pedido Web Detalle
        headers_pwd = ["Cant.", "CUV", "Fecha Creación", "Nro. Pedido", "Detalle ID", "Precio Unit.", "Imp. Total", "Oferta Web", "Tipo Pedido", "Sugerido"]
        self.table_pedido_web_detalle.load_data(headers_pwd, res.get("pedido_web_detalle", []))

        # 3. Cargar Pedido Web Detalle Descompuesto
        headers_pwdd = ["Nro. Pedido", "CUV", "Cód. SAP", "Producto", "Cant. Sol.", "Precio", "Subtotal", "Ganancia", "Estrategia"]
        self.table_pedido_web_detalle_desc.load_data(headers_pwdd, res.get("pedido_web_detalle_desc", []))

        # 4. Cargar Pedido Web Set
        headers_pws = ["Cant.", "CUV Set", "Nro. Pedido", "Set ID", "Precio Unit.", "Imp. Total", "Campaña"]
        self.table_pedido_web_set.load_data(headers_pws, res.get("pedido_web_set", []))

        # 5. Cargar Pedido Web Set Detalle
        headers_pwsd = ["Cant.", "CUV Prod.", "Set ID", "Detalle ID", "Factor Rep.", "Precio Unit.", "Grupo"]
        self.table_pedido_web_set_detalle.load_data(headers_pwsd, res.get("pedido_web_set_detalle", []))

        # Configurar mensajes de vacío para cuando termine de buscar y no haya datos
        for t in [self.table_pedido_web, self.table_pedido_web_detalle, self.table_pedido_web_detalle_desc, self.table_pedido_web_set, self.table_pedido_web_set_detalle]:
            t.empty_label.configure(text="No hay registros")

        ToastNotification.show_success("Consulta exitosa", f"Datos de pedido de campaña {campania} cargados.")

    def _confirmar_eliminar_pedido(self):
        """Muestra cuadro de diálogo de confirmación antes de eliminar el pedido."""
        if not self.consultant_data:
            ToastNotification.show_warning("Sin datos", "Realice una búsqueda de consultora primero.")
            return

        campania = self.combo_campania_pedidos.get()
        if not campania:
            ToastNotification.show_warning("Seleccionar campaña", "Debe elegir una campaña de la lista.")
            return

        from views.components.CustomMessageBox import CustomMessageBox
        res = CustomMessageBox.ask_yes_no(
            self,
            "Confirmación",
            f"¿Está seguro de que desea eliminar permanentemente el pedido de la campaña {campania} de la base de datos?"
        )
        if res:
            self.btn_delete_pedido.configure(state="disabled")
            self._show_status("⏳ Eliminando pedido...", "#D50260")
            threading.Thread(target=self._eliminar_pedido_background, args=(campania,), daemon=True).start()

    def _eliminar_pedido_background(self, campania):
        db = self.combo_database.get()
        h = self.consultant_data["header"]
        consultora_id = h.get("ConsultoraID")
        
        success = self.controller.delete_pedido_web(db, consultora_id, campania)
        self.after(0, self._on_eliminar_pedido_complete, success, campania)

    def _on_eliminar_pedido_complete(self, success, campania):
        self.btn_delete_pedido.configure(state="normal")
        if success:
            ToastNotification.show_success("Pedido eliminado", f"El pedido de la campaña {campania} fue eliminado exitosamente.")
            self._show_status("✔ Pedido eliminado exitosamente", "#2E753A")
            # Recargar las tablas (deberían quedar vacías)
            self._consultar_pedido_data()
        else:
            ToastNotification.show_error("Error", f"No se pudo eliminar el pedido o no existe en la base de datos.")
            self._show_status("✗ Error al intentar eliminar el pedido", "#D50260")

    # ─────────────────────────────────────────────────────────
    #  Interacciones y Lógica de Pestañas
    # ─────────────────────────────────────────────────────────

    def _select_tab(self, name):
        """Cambia el estilo del botón activo y muestra su correspondiente frame."""
        self.active_tab = name

        # Actualizar colores de los botones de navegación
        for t_name, btn in self.tab_buttons.items():
            if t_name == name:
                btn.configure(
                    fg_color="#E2D3F5",
                    text_color="#5936AA",
                    hover_color="#D8C4F1"
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color="#1E1E1E",
                    hover_color="#F2F2F2"
                )

        # Ocultar todos los subframes y mostrar el seleccionado
        for f_name, frame in self.frames.items():
            if f_name == name:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        self.update_idletasks()

        # Refrescar DataTables después de que tkinter termine el layout
        # (las tablas cargadas en tabs ocultos usaron un ancho fallback de 750px)
        self.after(50, self._refresh_active_tab_tables)

    def _refresh_active_tab_tables(self):
        """Fuerza recálculo de anchos de columna en las tablas del tab activo."""
        tables_map = {
            "Estado Cuenta": ["table_cuenta"],
            "Pedido Facturado": ["table_facturado"],
            "Paq. Documentario": ["table_doc"],
            "Pedido": [
                "table_pedido_web", "table_pedido_web_detalle",
                "table_pedido_web_detalle_desc", "table_pedido_web_set",
                "table_pedido_web_set_detalle"
            ],
        }
        for attr_name in tables_map.get(self.active_tab, []):
            table = getattr(self, attr_name, None)
            if table:
                table.refresh_layout()

    # ─────────────────────────────────────────────────────────
    #  Búsqueda y Conectividad
    # ─────────────────────────────────────────────────────────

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

    def listar_bases_datos(self):
        databases = self.controller.get_all_databases()
        if databases:
            self.combo_database["values"] = databases
        else:
            self._show_status("No hay bases de datos disponibles.", "#D50260")

    def _show_status(self, message: str, color: str = None):
        if not color:
            color = Theme.TEXT
        self.lbl_status.configure(text=message, text_color=color)

    def procesar_buscar(self):
        code = self.entry_consultora.get().strip()
        if not code:
            ToastNotification.show_warning("Falta código", "Debe ingresar el código de consultora.")
            return

        db = self.combo_database.get()
        if not db:
            ToastNotification.show_warning("Falta DB", "Debe seleccionar una base de datos.")
            return

        self.btn_buscar.configure(text="Consultando...", state="disabled")
        self._show_status("⏳ Consultando información...", "#397BB3")

        # Lanzar búsqueda en hilo de fondo
        threading.Thread(target=self._buscar_background, args=(db, code), daemon=True).start()

    def _buscar_background(self, db, code):
        data = self.controller.get_consultant_full_info(db, code)
        self.after(0, self._on_buscar_complete, data)

    def _on_buscar_complete(self, data):
        self.btn_buscar.configure(text="Consultar", state="normal") 
        
        if not data:
            self._show_status("✗ Error: Consultora no encontrada en la base de datos.", "#D50260")
            ToastNotification.show_error("Búsqueda fallida", "No se pudo recuperar la información de la consultora.")
            return

        self.consultant_data = data
        self._populate_ui(data)

        if data.get("is_mock"):
            self._show_status("✔ Cargados datos de alta fidelidad (Figma/Mock Offline)", "#397BB3")
        else:
            self._show_status("✔ Información cargada exitosamente", "#2E753A")
        
        ToastNotification.show_success("Búsqueda exitosa", "Datos de consultora actualizados.")

    def _populate_ui(self, data):
        """Puebla todas las secciones y tablas con los datos retornados."""
        # 1. Cabecera común
        h = data["header"]
        self.lbl_head_nombre.configure(text=h["NombreCompleto"])
        self.lbl_head_region.configure(text=h["Region"])
        self._set_copiable_value(self.lbl_head_usuario, self.copy_btn_head_usuario, h["CodigoUsuario"])
        self.lbl_head_zona.configure(text=h["Zona"])
        self._set_copiable_value(self.lbl_head_id, self.copy_btn_head_id, h["ConsultoraID"])
        self.lbl_head_seccion.configure(text=h["Seccion"])

        # 2. Pestaña Datos
        d = data["datos"]
        for key, lbl in self.lbl_datos.items():
            if key in d:
                if key == "Num. Documento":
                    self._set_copiable_value(lbl, self.copy_btn_num_documento, d[key])
                else:
                    lbl.configure(text=d[key])

        # 3. Pestaña Estado
        e = data["estado"]
        for key, lbl in self.lbl_estado.items():
            if key in e:
                lbl.configure(text=e[key])

        # 4. Pestaña Estado Cuenta (Tabla)
        cta = data["estado_cuenta"]
        headers_cta = ["Fecha", "Últimos Movimiento", "Pedidos", "Abonos"]
        self.table_cuenta.load_data(headers_cta, cta["rows"], col_weights=[20, 40, 20, 20]) 
        self.lbl_total_cta.configure(text=cta["total_pagar"])

        # 5. Pestaña Pedido Facturado (Tabla)
        ped = data["pedido_facturado"]
        headers_ped = ["Campaña", "Origen", "Cant. Producto", "Fech. Facturación", "Imp. Total", "Flete", "Imp. Facturado"]
        self.table_facturado.load_data(headers_ped, ped, col_weights=[10, 10, 15, 15, 15, 10, 25])

        # 6. Pestaña Paq. Documentario
        # Obtener campañas desde la API a través del controller
        self.campanias_api_data = data.get("campanias_api", [])
        combo_values = [
            f"{item['campana']}"
            for item in self.campanias_api_data
        ]
        self.combo_campania_doc.configure(values=combo_values)
        self.combo_campania_doc.set("")
        if combo_values:
            self.combo_campania_doc.set(combo_values[0])

        # Pestaa de pedidos
        self.campaigns_pedidos = data.get("campanias_pedidos", [])
        combo_values = [
            f"{item['campana']}"
            for item in self.campaigns_pedidos
        ]
        self.combo_campania_pedidos.configure(values=combo_values)
        self.combo_campania_pedidos.set("")
        if combo_values:
            self.combo_campania_pedidos.set(combo_values[0])
            
        # Ocultar fila de datos al cambiar de consultora para obligar a Consultar
        self.table_doc.clear()
        self.table_doc.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar")

        # Limpiar las tablas de pedidos al cambiar de consultora
        self.table_pedido_web.clear()
        self.table_pedido_web.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")
        self.table_pedido_web_detalle.clear()
        self.table_pedido_web_detalle.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")
        self.table_pedido_web_detalle_desc.clear()
        self.table_pedido_web_detalle_desc.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")
        self.table_pedido_web_set.clear()
        self.table_pedido_web_set.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")
        self.table_pedido_web_set_detalle.clear()
        self.table_pedido_web_set_detalle.empty_label.configure(text="Seleccione una campaña y haga clic en Consultar pedido")

    def _consultar_paquete_documentario(self):
        """Muestra y actualiza la tabla de paquete documentario consultando el endpoint en segundo plano."""
        idx = self.combo_campania_doc.current()
        if idx < 0 or not hasattr(self, "campanias_api_data") or idx >= len(self.campanias_api_data):
            ToastNotification.show_warning("Seleccionar campaña", "Debe elegir una campaña de la lista.")
            return

        selected_item = self.campanias_api_data[idx]
        campania = selected_item["campana"]
        pedido = selected_item["pedido"]
        codigo_consultora = self.entry_consultora.get().strip()

        # Desactivar botón y limpiar tabla mostrando animación
        self.btn_consultar_doc.configure(state="disabled", text="Consultando...")
        self.table_doc.clear()
        self.table_doc.empty_label.configure(text="⏳ Consultando paquete documentario...")

        # Iniciar la consulta en un hilo secundario
        threading.Thread(
            target=self._consultar_doc_background,
            args=(codigo_consultora, campania, pedido),
            daemon=True
        ).start()

    def _consultar_doc_background(self, codigo_consultora, campania, pedido):
        res = self.controller.get_pdf_url_api(codigo_consultora, campania, pedido)
        self.after(0, self._on_consultar_doc_complete, res, campania)

    def _on_consultar_doc_complete(self, res, campania):
        self.btn_consultar_doc.configure(state="normal", text="Consultar")

        if not res or not res.get("url"):
            self.table_doc.empty_label.configure(text="No se encontró paquete documentario para esta campaña.")
            ToastNotification.show_error("Consulta fallida", f"No se pudo obtener el PDF para la campaña {campania}.")
            return

        fecha = res.get("fechaFacturacion", "-")
        url = res.get("url", "")
        self.current_doc_url = url

        # Cargar datos en la DataTable reutilizable
        headers = ["Nombre", "Fecha Facturación", "Acción"]
        rows = [("Paquete Documentario", fecha, self.paqdoc_icon_img)]
        self.table_doc.load_data(headers, rows, col_weights=[60, 20, 20])
        
        ToastNotification.show_success("Consulta exitosa", f"Paquete Documentario de campaña {campania} cargado.")

    def _on_doc_row_click(self, event, row_data):
        """Redirecciona a una página web cuando se hace clic específicamente en el icono de la tercera columna."""
        widths = self.table_doc.col_widths
        if not widths or len(widths) < 3:
            return

        col0_w = widths[0]
        col1_w = widths[1]
        col2_w = widths[2]
        
        col2_start = col0_w + col1_w
        center_x = col2_start + (col2_w / 2)
        
        # Verificamos si el clic está dentro del radio del icono (±20 píxeles a la redonda de su centro)
        if abs(event.x - center_x) <= 20:
            url = getattr(self, "current_doc_url", None)
            if not url:
                ToastNotification.show_warning("Sin URL", "No se ha cargado una URL válida para este paquete.")
                return
            try:
                import webbrowser
                webbrowser.open(url)
            except Exception as e:
                ToastNotification.show_error("Error", f"No se pudo abrir el enlace: {e}")

    # ─────────────────────────────────────────────────────────
    #  Copiar a Portapapeles y Reporte HTML
    # ─────────────────────────────────────────────────────────

    def _copy_info_to_clipboard(self):
        """Copia la información de la consultora en formato estructurado al portapapeles."""
        if not self.consultant_data:
            ToastNotification.show_warning("Sin datos", "Realice una búsqueda primero.")
            return

        h = self.consultant_data["header"]
        d = self.consultant_data["datos"]
        e = self.consultant_data["estado"]

        text = (
            f"=== DATOS DE CONSULTORA ===\n"
            f"Nombre Completo: {h['NombreCompleto']}\n"
            f"Cod. Usuario: {h['CodigoUsuario']}\n"
            f"Consultora ID: {h['ConsultoraID']}\n"
            f"Región: {h['Region']} | Zona: {h['Zona']} | Sección: {h['Seccion']}\n\n"
            f"--- DATOS PERSONALES ---\n"
            f"Dirección Domicilio: {d['DireccionDomicilio']}\n"
            f"Dirección Entrega: {d['DireccionEntrega']}\n"
            f"Correo Electrónico: {d['CorreoElectronico']} (Validado: {d['CorreoValidado']})\n"
            f"Teléfono 1: {d['Telefono1']} | Teléfono 2: {d['Telefono2']}\n"
            f"Fech. Nacimiento: {d['FechaNacimiento']} | Estado Civil: {d['EstadoCivil']}\n\n"
            f"--- ESTADO CONSULTORA ---\n"
            f"Estado: {e['EstadoConsultora']} | Segmento: {e['Segmento']}\n"
            f"Pedido Autorizado: {e['PedidoAutorizado']} | Camp. Ingreso: {e['CampaniaIngreso']}\n"
            f"Límites: Mín {e['MontoMinimo']} / Máx {e['MontoMaximo']}\n"
            f"Saldo Actual: {e['SaldoActual']}"
        )

        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.update()
            ToastNotification.show_success("Copiado exitoso", "Detalles de consultora copiados al portapapeles.")
        except Exception as err:
            ToastNotification.show_error("Error", f"No se pudo copiar: {err}")
