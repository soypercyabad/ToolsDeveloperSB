import customtkinter as ctk
import tkinter as tk
from utils.theme import Theme

class DataTable(ctk.CTkFrame):
    """
    Tabla nativa de CustomTkinter (Pure CTk).

    Parámetros clave:
    - on_right_click: función callback para clic derecho en una fila. Recibe (event, row_tuple).
    - h_scroll (bool, default=True): activa el scroll horizontal para tablas con muchas columnas.
      Pasa h_scroll=False para tablas con pocas columnas que caben en el contenedor; el scroll
      horizontal desaparece y las columnas se expanden para ocupar todo el ancho disponible.
    """

    def __init__(self, master, on_right_click=None, h_scroll=True, show_checkboxes=False, **kwargs):
        # ── CONFIGURACIÓN DEL CONTENEDOR EXTERIOR ──
        kwargs.setdefault("fg_color", Theme.INPUT_BG)
        kwargs.setdefault("border_color", Theme.INPUT_BORDER)
        kwargs.setdefault("border_width", 2)
        kwargs.setdefault("corner_radius", 8)
        
        has_height = "height" in kwargs
        super().__init__(master, **kwargs)
        if has_height:
            self.pack_propagate(False)
            self.grid_propagate(False)

        self.on_right_click = on_right_click
        self._h_scroll = h_scroll   # Flag: ¿usamos scroll horizontal o frame fijo?
        self.show_checkboxes = show_checkboxes
        self.headers   = []
        self.data      = []
        self.col_widths = []

        # ── CONTENEDOR PRINCIPAL INTERNO ──
        # Frame transparente que actúa como margen interno (evita chocar con el borde gris).
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=6, pady=(6, 4))
        self.main_container.bind("<Configure>", self._on_configure)

        # ── ESTADO VACÍO ──
        # Label simple centrada, sin scroll. Visible al nacer y cuando no hay datos.
        self.empty_label = ctk.CTkLabel(
            self.main_container,
            text="No hay registros disponibles",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),
            text_color="#999999"
        )
        self.empty_label.pack(expand=True, fill="both")

        # ── CONTENEDOR DE TABLA (diferente según h_scroll) ──
        if self._h_scroll:
            # Modo scroll horizontal: CTkScrollableFrame con orientación horizontal.
            # El contenido (cabecera + filas) se puede desplazar a izquierda/derecha.
            self.table_frame = ctk.CTkScrollableFrame(
                self.main_container, orientation="horizontal",
                fg_color="transparent", corner_radius=0
            )
        else:
            # Modo sin scroll horizontal: CTkFrame simple que se expande al ancho del contenedor.
            # No tiene canvas interno ni scrollbar, así que nunca desborda horizontalmente.
            self.table_frame = ctk.CTkFrame(
                self.main_container, fg_color="transparent", corner_radius=0
            )
        # Nace OCULTO. _show_table() lo empacará cuando haya datos.

        # ── CABECERA MORADA (dentro de table_frame, permanente) ──
        self.header_frame = ctk.CTkFrame(
            self.table_frame, fg_color=Theme.PURPLE_HEADER,
            bg_color=Theme.INPUT_BG, corner_radius=6
        )
        self.header_frame.pack(fill="x", pady=0)

        # Tapa la curva INFERIOR para lograr puntas redondeadas solo arriba.
        self.square_bottom = ctk.CTkFrame(
            self.header_frame, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=5
        )
        self.square_bottom.pack(side="bottom", fill="x")

        # Sub-marco interno con margen lateral (protege la curva superior del header).
        self.header_inner = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.header_inner.pack(fill="both", expand=True, padx=0)

        # ── SCROLL VERTICAL (CANVAS DE ALTO RENDIMIENTO) ──
        # Usamos un solo Canvas nativo para pintar todo. Esto elimina el lag de widgets.
        self.v_scrollbar = ctk.CTkScrollbar(self.table_frame, orientation="vertical", command=self._on_canvas_scroll)
        self.v_scrollbar.pack(side="right", fill="y")

        self.data_canvas = tk.Canvas(
            self.table_frame,
            bg=Theme.INPUT_BG,
            highlightthickness=0,
            bd=0
        )
        self.data_canvas.pack(side="left", fill="both", expand=True)
        self.data_canvas.configure(yscrollcommand=self.v_scrollbar.set)

        # Eventos globales del Canvas
        self.data_canvas.bind("<Motion>", self._on_mouse_move)
        self.data_canvas.bind("<Leave>", self._on_mouse_leave)
        self.data_canvas.bind("<Button-1>", self._on_canvas_click)
        self.data_canvas.bind("<Button-3>", self._on_right_click_event)
        self.data_canvas.bind("<Button-2>", self._on_right_click_event)
        self.data_canvas.bind("<MouseWheel>", self._on_mouse_wheel)

        self._hovered_row = -1
        self._row_height = int(35 * self._get_widget_scaling())

    # ─────────────────────────────────────────────────────────
    #  Helpers de visibilidad
    # ─────────────────────────────────────────────────────────
    def _show_empty_state(self):
        """Oculta la tabla y muestra el mensaje centrado."""
        self.table_frame.pack_forget()
        self.empty_label.pack(expand=True, fill="both")

    def _show_table(self):
        """Oculta el mensaje vacío y muestra la tabla."""
        self.empty_label.pack_forget()
        self.table_frame.pack(fill="both", expand=True)

    # ─────────────────────────────────────────────────────────
    #  API pública
    # ─────────────────────────────────────────────────────────
    def clear(self):
        """Limpia todos los widgets y el canvas, regresa al estado vacío."""
        for widget in self.header_inner.winfo_children():
            widget.destroy()
        
        self.data_canvas.delete("all")
        self.data_canvas.configure(scrollregion=(0, 0, 0, 0))

        self.headers    = []
        self.data       = []
        self.col_widths = []

        self._show_empty_state()

    def load_data(self, headers, data, col_weights=None):
        """Carga encabezados y filas, calcula anchos y renderiza la tabla."""
        self.clear()

        if not data or not headers:
            return

        if self.show_checkboxes:
            self.headers = [""] + list(headers)
            self.data    = [[False] + list(row) for row in data]
        else:
            self.headers = list(headers)
            self.data    = [list(row) for row in data]
        self.col_weights = col_weights

        # Refresca geometría antes de medir strings
        self.update_idletasks()

        canvas_w = self.main_container.winfo_width()
        if canvas_w <= 10:
            if self._h_scroll:
                # Con scroll horizontal: descontamos border + padx + scrollbar vertical (~40px)
                canvas_w = self.winfo_width() - 40
            else:
                # Sin scroll horizontal: solo border + padx (~20px). No hay scrollbar lateral.
                canvas_w = self.winfo_width() - 20
        if canvas_w <= 10:
            canvas_w = 750

        self._adjust_column_widths_to_width(canvas_w)
        self._render_table()
        self._show_table()

        # Resetea scroll horizontal
        if self._h_scroll:
            try:
                self.table_frame._parent_canvas.xview_moveto(0)
            except Exception: pass

        # Resetea scroll vertical
        self.data_canvas.yview_moveto(0)

    # ─────────────────────────────────────────────────────────
    #  Refrescar layout (API pública para tabs ocultos)
    # ─────────────────────────────────────────────────────────
    def refresh_layout(self):
        """Recalcula anchos de columna con el ancho real del contenedor.
        Llamar después de que el widget pase de oculto a visible (ej: cambio de tab)."""
        if not self.headers or not self.data:
            return
        self.update_idletasks()
        w = self.main_container.winfo_width()
        if w <= 10:
            return
        scrollbar_w = 0
        if self.v_scrollbar.winfo_manager() == "pack":
            scrollbar_w = self.v_scrollbar.winfo_width() or 16
        self._adjust_column_widths_to_width(w - scrollbar_w)
        self._render_table()
        self._last_width = w

    # ─────────────────────────────────────────────────────────
    #  Render interno
    # ─────────────────────────────────────────────────────────
    def _render_table(self):
        # 1. Limpiar el Canvas y destruir widgets de cabecera anteriores
        self.data_canvas.delete("all")
        for widget in self.header_inner.winfo_children():
            widget.destroy()
        
        scaling = self._get_widget_scaling()
        
        # 2. Renderizar Cabecera (Sigue siendo CTk para estética)
        for c_idx, header in enumerate(self.headers):
            if self.show_checkboxes and c_idx == 0:
                # Determinar si todos los elementos están seleccionados
                all_checked = len(self.data) > 0 and all(row[0] for row in self.data)
                
                # Usar un Canvas nativo para dibujar el checkbox de cabecera,
                # alineado exactamente igual que los de las filas de datos.
                chk_canvas_w = self.col_widths[c_idx]
                chk_canvas = tk.Canvas(
                    self.header_inner, width=int(chk_canvas_w / scaling), height=40,
                    bg=Theme.PURPLE_HEADER, highlightthickness=0, bd=0
                )
                chk_canvas.grid(row=0, column=c_idx, padx=(6, 0))
                
                # Usar el ancho real en píxeles del canvas para centrar
                box_size = 14
                cx = int(chk_canvas_w / scaling) / 2
                cy = 20  # Centro vertical (height=40 / 2)
                x1 = cx - box_size / 2
                y1 = cy - box_size / 2
                x2 = cx + box_size / 2
                y2 = cy + box_size / 2
                
                chk_canvas.create_rectangle(
                    x1, y1, x2, y2,
                    outline="#FFFFFF", width=1.5, fill=Theme.PURPLE_HEADER if not all_checked else "#FFFFFF",
                    tags="header_chk_bg"
                )
                if all_checked:
                    chk_canvas.create_line(
                        x1 + 3, cy, cx - 1, y2 - 3,
                        fill=Theme.PURPLE_HEADER, width=2, tags="header_chk_mark"
                    )
                    chk_canvas.create_line(
                        cx - 1, y2 - 3, x2 - 2, y1 + 3,
                        fill=Theme.PURPLE_HEADER, width=2, tags="header_chk_mark"
                    )
                
                chk_canvas.bind("<Button-1>", lambda e: self._on_header_checkbox_toggle())
                self._header_chk_canvas = chk_canvas
            else:
                lbl = ctk.CTkLabel(
                    self.header_inner, text=str(header),
                    text_color="#FFFFFF", fg_color="transparent",
                    width=int(self.col_widths[c_idx] / scaling), height=40,
                    font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=12)
                )
                lbl.grid(row=0, column=c_idx)
                lbl.grid_propagate(False)

        # 3. Calcular Región de Scroll y Ancho Físico del Canvas
        total_h = len(self.data) * self._row_height
        total_w = sum(self.col_widths)
        self.data_canvas.configure(scrollregion=(0, 0, total_w, total_h))
        
        # Asignar ancho físico para que no colapse y el scroll horizontal funcione
        canvas_w_phys = total_w if self._h_scroll else (self.main_container.winfo_width() or 750)
        self.data_canvas.configure(width=int(canvas_w_phys / scaling))

        # Determinar si el scrollbar vertical es necesario (auto-ocultar)
        container_h = self.main_container.winfo_height()
        if container_h <= 10:
            try:
                widget_h = int(self.cget("height"))
            except Exception:
                widget_h = 200
            canvas_h = widget_h - 50 # Cabecera (40px) + Márgenes (10px)
        else:
            canvas_h = container_h - 50 # Cabecera (40px) + Márgenes (10px)

        if total_h > canvas_h and canvas_h > 10:
            self.v_scrollbar.pack(side="right", fill="y")
        else:
            self.v_scrollbar.pack_forget()

        # 4. Dibujar Filas en el Canvas
        text_color = Theme.TEXT
        font_b = (Theme.FONT_REGULAR, -int(12 * scaling)) 

        for r_idx, row in enumerate(self.data):
            y_top = r_idx * self._row_height
            y_center = y_top + (self._row_height / 2)
            bg = "#FFFFFF" if r_idx % 2 == 0 else "#F4F4F4"

            # Rectángulo de fondo de la fila
            self.data_canvas.create_rectangle(
                0, y_top, total_w, y_top + self._row_height,
                fill=bg, outline="", tags=(f"row_{r_idx}", "row_bg")
            )

            x_curr = 0
            for c_idx, val in enumerate(row):
                w = self.col_widths[c_idx]
                
                if self.show_checkboxes and c_idx == 0:
                    # Dibujar casilla de verificación centrada en la celda
                    box_size = int(14 * scaling)
                    cx = x_curr + (w / 2)
                    cy = y_center
                    x1 = cx - box_size / 2
                    y1 = cy - box_size / 2
                    x2 = cx + box_size / 2
                    y2 = cy + box_size / 2
                    
                    self.data_canvas.create_rectangle(
                        x1, y1, x2, y2,
                        outline="#888888", width=1, fill="#FFFFFF",
                        tags=(f"row_{r_idx}", "row_chk", f"chk_bg_{r_idx}")
                    )
                    if val:  # Si está marcado (True)
                        # Dibujar el check
                        self.data_canvas.create_line(
                            x1 + 3, cy, cx - 1, y2 - 3,
                            fill=Theme.PURPLE_HEADER, width=2,
                            tags=(f"row_{r_idx}", "row_chk", f"chk_check_{r_idx}")
                        )
                        self.data_canvas.create_line(
                            cx - 1, y2 - 3, x2 - 2, y1 + 3,
                            fill=Theme.PURPLE_HEADER, width=2,
                            tags=(f"row_{r_idx}", "row_chk", f"chk_check_{r_idx}")
                        )
                elif isinstance(val, ctk.CTkImage):
                    # Convertir el PIL Image dentro de CTkImage a PhotoImage nativo
                    try:
                        from PIL import Image, ImageTk
                        # Obtener imagen clara o oscura según el modo actual
                        appearance = ctk.get_appearance_mode().lower()
                        pil_img = val._dark_image if appearance == "dark" else val._light_image
                        if not pil_img:
                            pil_img = val._light_image
                        
                        if pil_img:
                            size = val._size
                            scaled_size = (int(size[0] * scaling), int(size[1] * scaling))
                            resized_pil = pil_img.resize(scaled_size, Image.Resampling.LANCZOS)
                            img = ImageTk.PhotoImage(resized_pil)
                        else:
                            img = None
                    except Exception as e:
                        print(f"Error converting CTkImage to PhotoImage: {e}")
                        img = None

                    if img:
                        if not hasattr(self.data_canvas, "_image_refs"):
                            self.data_canvas._image_refs = []
                        self.data_canvas._image_refs.append(img)

                        self.data_canvas.create_image(
                            x_curr + (w / 2),
                            y_center,
                            image=img,
                            tags=(f"row_{r_idx}", "row_image")
                        )
                else:
                    str_val = str(val) if val is not None else ""
                    self.data_canvas.create_text(
                        x_curr + (w / 2), y_center,
                        text=str_val, fill=text_color, font=font_b,
                        tags=(f"row_{r_idx}", "row_text")
                    )
                x_curr += w

    # ─────────────────────────────────────────────────────────
    #  Eventos de Interacción (Canvas)
    # ─────────────────────────────────────────────────────────
    def _on_canvas_scroll(self, *args):
        self.data_canvas.yview(*args)

    def _on_mouse_wheel(self, event):
        # Windows handling. delta / 120 is the jump
        self.data_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def _on_mouse_move(self, event):
        # Detectar qué fila tiene el mouse encima
        canvas_y = self.data_canvas.canvasy(event.y)
        row_idx = int(canvas_y // self._row_height)

        if 0 <= row_idx < len(self.data):
            if row_idx != self._hovered_row:
                self._draw_hover(row_idx)
        else:
            self._on_mouse_leave(None)

    def _on_mouse_leave(self, event):
        if self._hovered_row != -1:
            self._draw_hover(-1)

    def _draw_hover(self, row_idx):
        # Restaurar color de la fila anterior
        if self._hovered_row != -1:
            old_bg = "#FFFFFF" if self._hovered_row % 2 == 0 else "#F4F4F4"
            self.data_canvas.itemconfigure(f"row_{self._hovered_row} && row_bg", fill=old_bg)

        # Aplicar nuevo hover
        self._hovered_row = row_idx
        if row_idx != -1:
            self.data_canvas.itemconfigure(f"row_{row_idx} && row_bg", fill="#E2D3F5")

    def _on_canvas_click(self, event):
        canvas_y = self.data_canvas.canvasy(event.y)
        row_idx = int(canvas_y // self._row_height)
        
        if 0 <= row_idx < len(self.data):
            if self.show_checkboxes:
                canvas_x = self.data_canvas.canvasx(event.x)
                if canvas_x <= self.col_widths[0]:
                    # Toggle selection
                    self.data[row_idx][0] = not self.data[row_idx][0]
                    self._render_table()
                    return
            
            row_data = self.data[row_idx]
            if self.show_checkboxes:
                row_data = row_data[1:]
                
            if self.on_right_click:
                self.on_right_click(event, row_data)

    def _on_header_checkbox_toggle(self):
        # Determinar estado actual: si todos están marcados, desmarcar; sino, marcar todos
        all_checked = len(self.data) > 0 and all(row[0] for row in self.data)
        new_state = not all_checked
        for row in self.data:
            row[0] = new_state
        self._render_table()

    def get_selected_rows(self):
        if not self.show_checkboxes:
            return self.data
        return [row[1:] for row in self.data if row[0]]

    def _get_cell_coords(self, event):
        canvas_y = self.data_canvas.canvasy(event.y)
        row_idx = int(canvas_y // self._row_height)
        
        if not (0 <= row_idx < len(self.data)):
            return -1, -1
            
        canvas_x = self.data_canvas.canvasx(event.x)
        col_idx = -1
        x_curr = 0
        for idx, w in enumerate(self.col_widths):
            if x_curr <= canvas_x < x_curr + w:
                col_idx = idx
                break
            x_curr += w
            
        return row_idx, col_idx

    def _on_right_click_event(self, event):
        row_idx, col_idx = self._get_cell_coords(event)
        if row_idx == -1:
            return
            
        row_data = self.data[row_idx]
        if self.show_checkboxes:
            row_data = row_data[1:]
            col_idx = max(0, col_idx - 1)
            
        if self.on_right_click:
            import inspect
            sig = inspect.signature(self.on_right_click)
            params_count = len(sig.parameters)
            
            # Si acepta 3 o más parámetros, o acepta *args / **kwargs
            if params_count >= 3 or any(p.kind == p.VAR_POSITIONAL for p in sig.parameters.values()):
                self.on_right_click(event, row_data, col_idx)
            else:
                self.on_right_click(event, row_data)

    def _adjust_column_widths_to_width(self, canvas_w):
        """Mide la anchura cruda basada en el contenido y la expande proporcionalmente si cabe en el canvas."""
        if not self.headers:
            return

        scaling = self._get_widget_scaling()
        chk_w = int(40 * scaling) if self.show_checkboxes else 0
        effective_canvas_w = max(10, canvas_w - chk_w)

        # Usar las cabeceras y datos reales (excluyendo el checkbox si está activo) para el cálculo
        calc_headers = self.headers[1:] if self.show_checkboxes else self.headers
        calc_data = [row[1:] for row in self.data] if self.show_checkboxes else self.data

        # Si se especificaron pesos para las columnas (estilo Figma), calcular proporcionalmente
        if hasattr(self, "col_weights") and self.col_weights:
            total_weight = sum(self.col_weights)
            normalized_weights = [w / total_weight for w in self.col_weights]
            
            if self._h_scroll:
                min_total_width = total_weight * 11
                effective_w = max(effective_canvas_w, min_total_width)
            else:
                effective_w = effective_canvas_w

            col_widths = [int(w * effective_w) for w in normalized_weights]
            
            diff = effective_w - sum(col_widths)
            if diff != 0 and len(col_widths) > 0:
                col_widths[-1] += diff
        else:
            import tkinter.font as tkfont
            # Usar fuentes nativas de tkinter para medición 100% confiable y compatible
            font_h = tkfont.Font(family="Arial", size=10, weight="bold")
            font_b = tkfont.Font(family="Arial", size=10)
            PADDING = 30
            raw_widths = []

            for c_idx, header in enumerate(calc_headers):
                w_head     = font_h.measure(str(header)) + PADDING
                w_max_data = 10

                for row in calc_data:
                    val = str(row[c_idx]) if row[c_idx] is not None else ""
                    w   = font_b.measure(val) + PADDING
                    if w > w_max_data:
                        w_max_data = w

                raw_widths.append(max(w_head, w_max_data))

            total_content   = sum(raw_widths)
            col_widths = raw_widths.copy()

            if total_content < effective_canvas_w:
                extra   = effective_canvas_w - total_content
                add_per = extra / len(calc_headers)
                for i in range(len(col_widths)):
                    col_widths[i] += add_per

        if self.show_checkboxes:
            self.col_widths = [chk_w] + [int(w) for w in col_widths]
        else:
            self.col_widths = [int(w) for w in col_widths]

    def _on_configure(self, event):
        """Se ejecuta automáticamente cuando la tabla cambia de tamaño o pasa de oculta a visible."""
        # Evitar procesar eventos de Configure que vengan de los widgets hijos (como los labels de la cabecera)
        if str(event.widget) != str(self.main_container):
            return

        new_w = event.width
        if new_w <= 10:
            return

        # Evitar recálculos infinitos si el tamaño cambió de manera insignificante
        if hasattr(self, "_last_width") and abs(self._last_width - new_w) < 5:
            return
        self._last_width = new_w

        if self.headers and self.data:
            # Calcular ancho disponible descontando el scrollbar vertical si está visible
            scrollbar_w = 0
            if self.v_scrollbar.winfo_manager() == "pack":
                scrollbar_w = self.v_scrollbar.winfo_width() or 16
            
            self._adjust_column_widths_to_width(new_w - scrollbar_w)
            self._render_table()
            self._render_table()
