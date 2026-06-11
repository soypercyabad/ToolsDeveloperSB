"""
ToastNotification - Notificaciones tipo toast en la esquina inferior derecha.

En lugar de mostrar un dialogo modal que bloquea la interaccion,
estas notificaciones aparecen discretamente en la esquina de la pantalla,
se auto-cierran despues de unos segundos, y no requieren click para cerrar.

Uso:
    ToastNotification.show_error("No se puede conectar", "Verifique la VPN")
    ToastNotification.show_success("Conectado", "Servidor QA listo")
    ToastNotification.show_warning("Atencion", "Timeout al conectar")
    ToastNotification.show_info("Info", "3 bases de datos encontradas")
"""
import customtkinter as ctk
from utils.theme import Theme


class ToastNotification(ctk.CTkToplevel):
    """
    Notificacion estilo toast que aparece en la esquina inferior derecha.
    Diseño basado en Figma: fondo blanco, borde oscuro, icono circular
    con fondo pastel, y barra de progreso inferior con color del tipo.
    Se auto-cierra despues de `duration` milisegundos.
    """

    # Pila de toasts activos para apilarlos verticalmente si hay varios
    _active_toasts = []

    # Configuracion visual por tipo de notificacion
    # bg_icon: fondo suave del circulo del icono
    # accent: color de la barra de progreso y del icono
    # icon: caracter del icono
    _STYLES = {
        "success": {"bg_icon": "#D1FAE5", "accent": "#10B981", "icon": "\u2713"},
        "error":   {"bg_icon": "#FEE2E2", "accent": "#EF4444", "icon": "\u2715"},
        "warning": {"bg_icon": "#FEF3C7", "accent": "#F59E0B", "icon": "!"},
        "info":    {"bg_icon": "#DBEAFE", "accent": "#3B82F6", "icon": "i"},
    }

    def __init__(self, title, message, toast_type="info", duration=4000):
        super().__init__()

        style = self._STYLES.get(toast_type, self._STYLES["info"])
        self._duration = duration

        # -- Configurar ventana sin bordes --
        self.overrideredirect(True)           # Sin barra de titulo
        self.attributes("-topmost", True)     # Siempre encima
        self.configure(fg_color="#000001")
        self.attributes("-transparentcolor", "#000001")  # Fondo transparente

        # -- Construir UI segun Figma --
        self._build_ui(title, message, style)

        # -- Posicionar en esquina inferior derecha --
        self.update_idletasks()
        self._position_toast()

        # -- Registrar en la pila de toasts activos --
        ToastNotification._active_toasts.append(self)
        self._reposition_all()

        # -- Animacion de entrada (slide-in desde la derecha) --
        self._slide_in()

        # -- Auto-cerrar despues de `duration` ms --
        self._close_timer = self.after(self._duration, self._fade_out)

    def _build_ui(self, title, message, style):
        """
        Construye la notificacion siguiendo el diseno Figma:
        - Fondo blanco (#FFFFFF)
        - Borde oscuro sutil (#1E1E1E)
        - Icono dentro de circulo con fondo pastel
        - Titulo en negro, bold
        - Mensaje en gris
        - Barra de progreso inferior con color del tipo
        """

        # Card principal: fondo BLANCO con borde OSCURO (como en Figma)
        self.card = ctk.CTkFrame(
            self, fg_color="#FFFFFF",
            border_width=2, border_color="#1E1E1E",
            corner_radius=8, width=340
        )
        self.card.pack(fill="both", expand=True, padx=2, pady=2)

        # -- Fila superior: icono + titulo + boton cerrar --
        top_row = ctk.CTkFrame(self.card, fg_color="transparent")
        top_row.pack(fill="x", padx=16, pady=(14, 0))

        # Circulo con fondo pastel (NO el color solido del acento)
        icon_circle = ctk.CTkFrame(
            top_row, fg_color=style["bg_icon"],
            width=36, height=36, corner_radius=18
        )
        icon_circle.pack(side="left", padx=(0, 12))
        icon_circle.pack_propagate(False)

        # Icono en color acento sobre fondo pastel
        ctk.CTkLabel(
            icon_circle, text=style["icon"],
            font=ctk.CTkFont(family="Arial", size=16, weight="bold"),
            text_color=style["accent"]
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Titulo en negro bold
        ctk.CTkLabel(
            top_row, text=title,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15),
            text_color="#1E1E1E", anchor="w"
        ).pack(side="left", fill="x", expand=True)

        # Boton cerrar (X) discreto
        close_btn = ctk.CTkButton(
            top_row, text="\u00d7", width=16, height=26,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=16),
            fg_color="transparent", hover_color="#F3F4F6",
            text_color="#1E1E1E", corner_radius=6,
            command=self._close
        )
        close_btn.pack(side="right")

        # -- Mensaje en gris, alineado debajo del titulo --
        # Limitar a ~85 caracteres para asegurar que no pase de 2 lineas
        if len(message) > 85:
            message = message[:82] + "..."

        msg_label = ctk.CTkLabel(
            self.card, text=message,
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color="#1E1E1E", anchor="w",
            wraplength=260, justify="left",
            height=32  # Forzar altura de 2 lineas para evitar redimensiones extrañas
        )
        msg_label.pack(fill="x", padx=(64, 16), pady=(0, 14))
        msg_label.pack_propagate(False)

        # -- Barra de progreso inferior (linea fina con color del tipo) --
        self.progress = ctk.CTkProgressBar(
            self.card, width=300, height=3,
            fg_color="#F3F4F6", progress_color=style["accent"],
            corner_radius=0
        )
        self.progress.pack(side="bottom", fill="x", padx=16, pady=(0, 12))
        self.progress.set(1.0)

        # Animar la barra de progreso
        self._animate_progress(1.0)

    def _animate_progress(self, value):
        """Reduce la barra de progreso gradualmente durante la duracion del toast."""
        if value <= 0 or not self.winfo_exists():
            return
        self.progress.set(value)
        step = 1.0 / (self._duration / 50)  # Actualizar cada 50ms
        self.after(50, self._animate_progress, value - step)

    def _position_toast(self):
        """Calcula la posicion inicial en la esquina inferior derecha."""
        scaling = self._get_window_scaling()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        toast_w = 344
        toast_h = 124 + 4

        # Margen desde los bordes de la pantalla
        margin_right = 20
        margin_bottom = 50  # Espacio para la taskbar de Windows

        # Calcular dimensiones y márgenes físicos basados en la escala de pantalla (DPI)
        toast_w_phys = toast_w * scaling
        toast_h_phys = toast_h * scaling
        margin_right_phys = margin_right * scaling
        margin_bottom_phys = margin_bottom * scaling

        x = screen_w - toast_w_phys - margin_right_phys
        y = screen_h - toast_h_phys - margin_bottom_phys

        self._target_x = int(x)
        self._target_y = int(y)
        self._toast_h = toast_h

        # Empieza fuera de la pantalla (a la derecha) para el slide-in
        self.geometry(f"{toast_w}x{toast_h}+{screen_w}+{int(y)}")

    def _reposition_all(self):
        """Reposiciona todos los toasts activos para apilarlos verticalmente."""
        scaling = self._get_window_scaling()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        margin_right = 20
        margin_bottom = 50

        for i, toast in enumerate(reversed(ToastNotification._active_toasts)):
            if toast.winfo_exists():
                toast_w = 344
                toast_h = toast._toast_h if hasattr(toast, '_toast_h') else 100
                
                # Calcular dimensiones y márgenes físicos basados en la escala
                toast_w_phys = toast_w * scaling
                toast_h_phys = toast_h * scaling
                margin_right_phys = margin_right * scaling
                margin_bottom_phys = margin_bottom * scaling
                
                x = screen_w - toast_w_phys - margin_right_phys
                y = screen_h - margin_bottom_phys - (toast_h_phys + 8 * scaling) * (i + 1)
                
                toast._target_x = int(x)
                toast._target_y = int(y)
                
                # Si el toast ya se terminó de deslizar o está casi en su sitio, lo movemos dinámicamente
                if toast.winfo_x() <= toast._target_x + 2:
                    toast.geometry(f"+{toast._target_x}+{toast._target_y}")

    def _slide_in(self):
        """Animacion de entrada: desliza el toast desde la derecha."""
        if not self.winfo_exists():
            return

        current_x = self.winfo_x()
        target_x = self._target_x

        if current_x > target_x + 2:
            # Mover 20% de la distancia restante (ease-out suave)
            new_x = current_x - max(2, int((current_x - target_x) * 0.2))
            self.geometry(f"+{new_x}+{self._target_y}")
            self.after(10, self._slide_in)
        else:
            self.geometry(f"+{target_x}+{self._target_y}")

    def _fade_out(self):
        """Animacion de salida: desliza el toast hacia la derecha y cierra."""
        if not self.winfo_exists():
            return

        current_x = self.winfo_x()
        screen_w = self.winfo_screenwidth()

        if current_x < screen_w:
            new_x = current_x + max(3, int((screen_w - current_x) * 0.15))
            self.geometry(f"+{new_x}+{self._target_y}")
            self.after(10, self._fade_out)
        else:
            self._cleanup()

    def _close(self):
        """Cierre manual (boton X)."""
        if hasattr(self, '_close_timer'):
            self.after_cancel(self._close_timer)
        self._fade_out()

    def _cleanup(self):
        """Limpieza: remover de la pila y destruir."""
        if self in ToastNotification._active_toasts:
            ToastNotification._active_toasts.remove(self)
        if ToastNotification._active_toasts:
            # Reposicionar los restantes para que bajen ordenadamente
            ToastNotification._active_toasts[0]._reposition_all()
        if self.winfo_exists():
            self.destroy()

    # ════════════════════════════════════════════════════════
    #  API publica (class methods)
    # ════════════════════════════════════════════════════════

    @classmethod
    def show_success(cls, title, message, duration=5000):
        return cls(title, message, toast_type="success", duration=duration)

    @classmethod
    def show_error(cls, title, message, duration=6000):
        return cls(title, message, toast_type="error", duration=duration)

    @classmethod
    def show_warning(cls, title, message, duration=5000):
        return cls(title, message, toast_type="warning", duration=duration)

    @classmethod
    def show_info(cls, title, message, duration=4000):
        return cls(title, message, toast_type="info", duration=duration)
