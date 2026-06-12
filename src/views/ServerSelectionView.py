import threading
import customtkinter as ctk
from views.components.ToastNotification import ToastNotification

from config import Config
from controllers.ControllerFactory import ControllerFactory
from utils.theme import Theme
from utils.helpers import Helpers

class ServerSelectionView(ctk.CTkToplevel):


    def __init__(self, parent, controller, action_type):
        super().__init__(parent)
        self.controller = controller
        self.action_type = action_type
        self.is_processing = False

        self.server_var = ctk.StringVar(value="none")

        # Frames de animacion de puntos
        self._anim_dots = 0
        self._anim_id = None

        self.configure_ui()
        Helpers.set_window_icon(self)

    def configure_ui(self):
        self.title("Escoger el servidor")
        self.resizable(False, False)
        self.configure(fg_color="#FFFFFF")
        
        self.attributes("-topmost", True)

        # -- HEADER MORADO ALINEADO ARRIBA --
        header_frame = ctk.CTkFrame(self, fg_color="#6436AB", corner_radius=0, height=54)
        header_frame.pack(fill="x", side="top", padx=0, pady=(10, 0), anchor="n")
        header_frame.pack_propagate(False)

        ctk.CTkLabel(
            header_frame, 
            text="Selecciona el servidor",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF"
        ).pack(expand=True, pady=(10, 4))

        # -- CONTENEDOR DE OPCIONES --
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=40, pady=(15, 0))

        servers = []
        for key, s_data in Config.SERVERS.items():
            text = f"{key} ({s_data['server']})"
            server = s_data['server']
            user = s_data['user']
            
            if self.action_type == "Reserva":
                if key == "PROL":
                    servers.append((text, server, user))
            elif self.action_type in {"Search", "Nuevas", "Multi", "Upselling", "Contratos", "Clone", "InfoConsultans"}:
                if key != "PROL":
                    servers.append((text, server, user))
            else:
                servers.append((text, server, user))

        for text, server, user in servers:
            rb = ctk.CTkRadioButton(
                content_frame, 
                text=text, 
                variable=self.server_var, 
                value=f"{server}:{user}",
                radiobutton_width=18,
                radiobutton_height=18,
                font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16),
                text_color="#1E1E1E",
                fg_color="#6436AB",       
                hover_color="#5E2D80",
                border_color="#4B5563",   
                border_width_unchecked=3,
                border_width_checked=6
            )
            rb.pack(anchor="w", pady=(0, 2))

        # -- BOTON CONECTAR --
        self.connect_button = ctk.CTkButton(
            self, 
            text="Conectar", 
            command=self.validate_options,
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=18, weight="bold"),
            fg_color="#4A206A",
            hover_color="#33144A",
            text_color="#FFFFFF",
            corner_radius=10,
            width=160,
            height=44
        )
        self.connect_button.pack(side="bottom", pady=(0, 15))

        # Ajuste de ventana dinamico al contenido sumando las alturas de los componentes principales
        self.update_idletasks()
        scaling = self._get_window_scaling()
        widgets_h = (
            header_frame.winfo_reqheight() +
            content_frame.winfo_reqheight() +
            self.connect_button.winfo_reqheight()
        ) / scaling
        width = 450
        height = int(widgets_h + 50)
        self.geometry(f"{width}x{height}")

        # Centrar despues de calcular tamano final
        self.after(50, lambda: Helpers.center_window(self))

    # ════════════════════════════════════════════════════════
    #  VALIDACION Y CONEXION (en hilo secundario)
    # ════════════════════════════════════════════════════════

    def validate_options(self):
        """Valida que se haya seleccionado un servidor y lanza la conexion."""
        if self.is_processing:
            return

        if self.server_var.get() == "none":
            ToastNotification.show_warning("Sin selección", "Debe seleccionar un servidor.")
            self.focus_force()
            return

        self.is_processing = True

        # Cambiar boton a estado "conectando" con animacion de puntos
        self.connect_button.configure(state="disabled")
        self._start_connecting_animation()

        # Lanzar la conexion en un HILO SECUNDARIO
        # Esto evita que la UI se congele mientras se conecta
        try:
            server, user = self.server_var.get().split(':')
        except ValueError:
            ToastNotification.show_error("Error", "Formato inválido de servidor.")
            self._reset_button()
            return

        thread = threading.Thread(
            target=self._connect_in_background,
            args=(server, user),
            daemon=True  # El thread muere si se cierra la app
        )
        thread.start()

    def _connect_in_background(self, server, user):
        """
        Se ejecuta en un thread separado (NO en el hilo principal).
        Hace el probe de red + conexion pyodbc sin bloquear la UI.
        """
        success, error_msg = self.controller.validate_server(server, user)

        # self.after() agenda la funcion en el hilo principal de Tkinter
        # Esto es MUY IMPORTANTE: nunca modifiques la UI desde un thread secundario
        self.after(0, self._on_connection_result, success, error_msg)

    def _on_connection_result(self, success, error_msg):
        """
        Callback que se ejecuta en el hilo principal despues de que
        el thread de conexion termina. Aqui si podemos tocar la UI.
        """
        self._stop_connecting_animation()

        if success:
            try:
                view_cls = ControllerFactory.get_view(self.action_type)
                if view_cls:
                    try:
                        controller = ControllerFactory.create_controller(
                            self.action_type,
                            self.controller.server,
                            self.controller.username
                        )
                        controller.server = self.controller.server
                        
                        # Primero destruimos la ventana actual para evitar que sea tomada como 'master'
                        # implícito en CustomTkinter y se destruya la nueva vista al cerrar esta.
                        self.destroy()
                        
                        try:
                            new_view = view_cls(controller)
                            self.controller.active_child_view = new_view
                        except Exception as view_err:
                            import logging, traceback
                            logging.getLogger(__name__).error(
                                "Error al instanciar vista '%s': %s\n%s",
                                self.action_type, view_err, traceback.format_exc()
                            )
                            ToastNotification.show_error("Error", f"No se pudo abrir la vista: {view_err}")
                    except Exception as e:
                        import logging, traceback
                        logging.getLogger(__name__).error(
                            "Error al crear controlador '%s': %s\n%s",
                            self.action_type, e, traceback.format_exc()
                        )
                        ToastNotification.show_error("Error", f"No se pudo crear el controlador: {e}")
                        self._reset_button()
                else:
                    ToastNotification.show_error("Error", f"Vista no encontrada para la acción: {self.action_type}")
                    self._reset_button()
            except Exception as import_err:
                import logging, traceback
                logging.getLogger(__name__).error(
                    "Error al importar/obtener vista '%s': %s\n%s",
                    self.action_type, import_err, traceback.format_exc()
                )
                ToastNotification.show_error("Error de Importación", f"No se pudo cargar la vista: {import_err}")
                self._reset_button()
        else:
            ToastNotification.show_error("Error de conexión", error_msg)
            self._reset_button()

    # ════════════════════════════════════════════════════════
    #  ANIMACION DE "Conectando..." con puntos
    # ════════════════════════════════════════════════════════

    def _start_connecting_animation(self):
        """Inicia la animacion de puntos: Conectando. -> Conectando.. -> Conectando..."""
        self._anim_dots = 0
        self._animate_dots()

    def _animate_dots(self):
        """Cicla los puntos del texto del boton cada 500ms."""
        self._anim_dots = (self._anim_dots % 3) + 1
        dots = "." * self._anim_dots
        self.connect_button.configure(text=f"Conectando{dots}")
        self._anim_id = self.after(500, self._animate_dots)

    def _stop_connecting_animation(self):
        """Detiene la animacion de puntos."""
        if self._anim_id:
            self.after_cancel(self._anim_id)
            self._anim_id = None

    def _reset_button(self):
        """Restaura el boton al estado original."""
        self._stop_connecting_animation()
        self.is_processing = False
        self.connect_button.configure(text="Conectar", state="normal")
        self.focus_force()
