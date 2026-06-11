import customtkinter as ctk
from PIL import Image
from utils.theme import Theme
from utils.helpers import Helpers
from utils.path import PathHelper


class UpdateDownloadView:
    """
    Vista de la ventana de descarga de actualización.
    Responsabilidad única: construir y gestionar la UI de los 3 momentos.

    Momento 1 → Iniciando descarga (animación de puntos)
    Momento 2 → Progreso de descarga (MB / %)
    Momento 3 → Descarga completa + botón "Reiniciar ahora"
    """

    def __init__(self, parent, tag_name: str, on_restart_callback):
        """
        Args:
            parent: ventana padre (o None)
            tag_name: string de la versión, ej. "v1.8.1"
            on_restart_callback: función a llamar cuando el usuario presione "Reiniciar ahora"
        """
        self._on_restart = on_restart_callback

        # ── Ventana ──────────────────────────────────────────────────────────
        self.window = ctk.CTkToplevel()
        self.window.title("Actualizando ToolsDeveloperSB")
        self.window.geometry("560x250")
        self.window.resizable(False, False)
        if parent:
            self.window.transient(parent)
            self.window.grab_set()

        Helpers.center_window(self.window)
        Helpers.set_window_icon(self.window)

        # ── Layout ───────────────────────────────────────────────────────────
        main_frame = ctk.CTkFrame(self.window, fg_color="#EBEBEB", corner_radius=0)
        main_frame.pack(fill="both", expand=True)

        # Header
        header = ctk.CTkFrame(main_frame, fg_color="#5936AA", height=48, corner_radius=0)
        header.pack(fill="x", side="top", pady=(10, 0), anchor="n")
        header.pack_propagate(False)
        ctk.CTkLabel(
            header,
            text="Actualización de ToolsDeveloperSB",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF"
        ).pack(side="left", padx=24, pady=(10, 4))

        # Contenido
        self._content = ctk.CTkFrame(main_frame, fg_color="transparent")
        self._content.pack(fill="both", expand=True, padx=20, pady=(24, 0))

        # Título con icono
        title_row = ctk.CTkFrame(self._content, fg_color="transparent")
        title_row.pack(pady=(0, 25))

        try:
            icon_path = PathHelper.resource_path("images/icon/app-update.png")
            img = ctk.CTkImage(
                light_image=Image.open(icon_path),
                dark_image=Image.open(icon_path),
                size=(26, 26)
            )
            ctk.CTkLabel(title_row, image=img, text="").pack(side="left", padx=(0, 10))
        except Exception:
            pass

        ctk.CTkLabel(
            title_row,
            text=f"Descargando versión {tag_name}",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color="#1E1E1E"
        ).pack(side="left")

        # Barra de progreso
        self._progress_bar = ctk.CTkProgressBar(
            self._content,
            width=480, height=10,
            fg_color="#D1D5DB",
            progress_color="#32D74B",
            corner_radius=7
        )
        self._progress_bar.pack(pady=(0, 10))
        self._progress_bar.set(0)

        # Label de estado (Momento 1, 2 y 3)
        self._status_label = ctk.CTkLabel(
            self._content,
            text="Iniciando descarga...",
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=14),
            text_color="#4B5563"
        )
        self._status_label.pack(pady=(5, 0))

        # Ya no hay botón, usamos un contador automático

    # ── API pública ──────────────────────────────────────────────────────────

    def set_status_text(self, text: str):
        """Actualiza el texto del label de estado."""
        try:
            if self.window.winfo_exists():
                self._status_label.configure(text=text)
        except Exception:
            pass

    def set_progress(self, value: float):
        """Actualiza la barra de progreso. value: 0.0 a 1.0"""
        try:
            if self.window.winfo_exists():
                self._progress_bar.set(value)
        except Exception:
            pass

    def refresh(self):
        """Fuerza repintado de la ventana."""
        try:
            if self.window.winfo_exists():
                self.window.update_idletasks()
        except Exception:
            pass

    def update_now(self):
        """Llama a update() para procesar eventos pendientes (usar en hilos de animación)."""
        try:
            if self.window.winfo_exists():
                self.window.update()
        except Exception:
            pass

    def show_complete(self):
        """Momento 3: barra llena, mensaje de éxito y contador automático."""
        try:
            self._progress_bar.set(1.0)
            self._status_label.configure(
                text="Descarga completa con éxito!",
                text_color="#10A36E", # Verde éxito
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=15)
            )
            
            # Label para el contador regresivo
            self._countdown_label = ctk.CTkLabel(
                self._content,
                text="Reiniciando en 3...",
                font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=13),
                text_color="#4B5563"
            )
            self._countdown_label.pack(pady=(10, 0))

            # Iniciar contador
            self._run_countdown(3)
            
        except Exception as e:
            print(f"[UpdateDownloadView] Error en show_complete: {e}")

    def _run_countdown(self, seconds: int):
        try:
            if not self.window.winfo_exists(): return
            
            if seconds > 0:
                self._countdown_label.configure(text=f"Reiniciando en {seconds}...")
                self.window.after(1000, lambda: self._run_countdown(seconds - 1))
            else:
                self._countdown_label.configure(text="Iniciando nueva versión...")
                self.window.update()
                self._handle_restart()
        except Exception:
            pass

    def destroy(self):
        """Cierra y destruye la ventana."""
        try:
            if self.window.winfo_exists():
                self.window.destroy()
        except Exception:
            pass

    def exists(self) -> bool:
        """Retorna True si la ventana todavía existe."""
        try:
            return self.window.winfo_exists()
        except Exception:
            return False

    def schedule(self, ms: int, callback):
        """Ejecuta callback después de ms milisegundos en el hilo de UI."""
        try:
            if self.window.winfo_exists():
                self.window.after(ms, callback)
        except Exception:
            pass

    # ── Privado ──────────────────────────────────────────────────────────────

    def _handle_restart(self):
        if self._on_restart:
            self._on_restart()
