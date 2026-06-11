import tkinter as tk
import customtkinter as ctk
import ctypes
import logging
import logging.handlers
import os
import sys

def _setup_logging():
    """Configura el sistema de logging para la aplicación.
    
    - En producción (.exe): escribe en %APPDATA%/ToolsDeveloperSB/app.log con rotación.
    - En desarrollo: también muestra en consola con nivel DEBUG.
    """
    log_dir = os.path.join(os.getenv("APPDATA", ""), "ToolsDeveloperSB")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "app.log")

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Silenciar logs ruidosos de librerías de terceros en nivel DEBUG
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)

    # Handler de archivo con rotación (máx 1MB × 3 backups)
    file_handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))
    root_logger.addHandler(file_handler)

    # Handler de consola solo en desarrollo (no en el .exe empaquetado)
    is_frozen = getattr(sys, "frozen", False)
    if not is_frozen:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(logging.Formatter(
            "[%(levelname)s] %(name)s: %(message)s"
        ))
        root_logger.addHandler(console_handler)

_setup_logging()
logger = logging.getLogger(__name__)

# Activar DPI Awareness e Icono en Barra de Tareas
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    myappid = 'percy.tools.developer.sb' # Identificador único global sin versión
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except Exception:
    pass

try:
    from utils.helpers import Helpers

    # Modo visual de CustomTkinter (Light para respetar el sistema de colores de la app)
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    ctk.set_widget_scaling(1.0)  # Desactivar auto-escalado para mayor velocidad
    ctk.set_window_scaling(1.0)  # Evitar lag al restaurar ventana en High DPI
    from controllers.ServerSelectionController import ServerSelectionController
    from utils.validateVersion import ValidateVersion
    from utils.validateDriver import DriverValidator
    from views.MainView import MainView
    from views.components.DriverMissingAlert import DriverMissingAlert
    from utils.theme import Theme

    class App(ctk.CTk):
        def __init__(self):
            super().__init__()
            
            # ── Cargar sistema de fuentes para toda la App al inicio ──
            Theme.load_custom_fonts()
            self.title("Herramientas Developer")
            self.geometry("360x341")
            self.resizable(False, False)
            self.configure(bg="#F2F2F2")
            Helpers.center_window(self)
            Helpers.set_window_icon(self)
                    
            # Inicializar componentes principales
            self.controller = ServerSelectionController()
            self.view = MainView(self, self.controller)
            self.view.pack(side="top", fill="both", expand=True)
            
            # Iniciar chequeo de actualizaciones en segundo plano
            # TODO: Evaluar el acceso al repo mediante la peticion rest
            self.view.validator.check_updates_background()  

except Exception as e:
    import traceback
    error_msg = traceback.format_exc()
    logger.critical(f"Error crítico al importar módulos o definir clases:\n{error_msg}")
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            0,
            f"Error crítico al iniciar la aplicación (Fase de Importación):\n\n{error_msg}",
            "Error Fatal - ToolsDeveloperSB",
            0x10  # MB_ICONERROR
        )
    except Exception:
        pass
    sys.exit(1)

if __name__ == "__main__":
    try:
        # Validar que el driver ODBC requerido esté instalado
        if not DriverValidator.check_odbc_driver():
            # Mostrar alerta y cerrar la aplicación
            DriverMissingAlert.show()
            sys.exit(1)
        
        # Si el driver está instalado, iniciar la aplicación normalmente
        app = App()
        app.mainloop()
    except Exception as e:
        import traceback
        error_msg = traceback.format_exc()
        logger.critical(f"Excepción fatal en el ciclo principal de ejecución:\n{error_msg}")
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                0,
                f"Error al iniciar la aplicación (Fase de Ejecución):\n\n{error_msg}",
                "Error Fatal - ToolsDeveloperSB",
                0x10  # MB_ICONERROR
            )
        except Exception:
            pass
        sys.exit(1)