import time
import logging
from models.DatabaseModel import DatabaseModel, DatabaseConnection, DatabaseConnectionError
from utils.helpers import Helpers
from views.LaunchView import LaunchView
from views.ServerSelectionView import ServerSelectionView

logger = logging.getLogger(__name__)

MAX_RETRIES    = 3   # Número máximo de intentos
RETRY_DELAY_S  = 2   # Segundos entre cada intento

class ServerSelectionController:
    def __init__(self):
        self.server = ""
        self.username = ""
        self.conn = None
        self.parent = None  # Inicializar el atributo parent

    def set_parent(self, parent):
        self.parent = parent  # Establecer el parent

    def validate_server(self, server, user):
        """
        Valida la conexion al servidor en 2 pasos con reintentos automaticos:
        1. Socket probe rapido (4s) - detecta si la VPN esta desconectada
        2. Conexion pyodbc real (15s) - valida credenciales y permisos

        Si el programa estuvo inactivo mucho tiempo, la sesion TCP pudo haber
        sido cortada silenciosamente por el firewall o SQL Server.
        Los reintentos permiten que la ruta de red se reactive sin tener que
        cerrar y volver a abrir el programa.

        Retorna: (bool exito, str mensaje_error)
        """
        self.password = Helpers.get_password(server)
        self.port = Helpers.get_port(server)

        last_error = ""

        for attempt in range(1, MAX_RETRIES + 1):
            logger.info("Intento %d/%d — servidor %s", attempt, MAX_RETRIES, server)

            # Paso 1: Verificar que el servidor es alcanzable por red
            if not DatabaseModel.is_server_reachable(server, self.port):
                last_error = "Servidor inalcanzable.\n¿VPN o servidor desconectado?"
                logger.warning("Intento %d: socket probe fallido para %s", attempt, server)
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_DELAY_S)
                continue

            # Paso 2: Intentar conexion real con credenciales
            try:
                with DatabaseConnection(server, self.port, 'master', user, self.password) as conn:
                    logger.info("Conexión exitosa al servidor %s (intento %d)", server, attempt)
                    self.server = server
                    self.username = user
                    
                    # Pre-cargar el caché de bases de datos en segundo plano para evitar bloqueos en el hilo principal
                    try:
                        logger.info("Pre-cargando lista de bases de datos para el caché...")
                        from controllers.BaseController import BaseController
                        temp_ctrl = BaseController(server, user)
                        temp_ctrl.get_all_databases()
                        temp_ctrl.get_ods_databases()
                        logger.info("Caché de bases de datos pre-cargado exitosamente.")
                    except Exception as cache_err:
                        logger.warning("No se pudo pre-cargar el caché de bases de datos: %s", cache_err)

                    return True, ""
            except DatabaseConnectionError as e:
                last_error = "No se pudo conectar a la base de datos.\nVerifique las credenciales."
                logger.warning("Intento %d: fallo de conexión al servidor %s: %s", attempt, server, e)
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_DELAY_S)

        return False, last_error
    
    def open_InfoConsultans(self):
        print("Abriendo Detalle Consultora")
        self._active_view = ServerSelectionView(self.parent, self, "InfoConsultans")

    def open_campaign(self):
        print("Abriendo Bajar Campa\u00f1a")
        self._active_view = ServerSelectionView(self.parent, self, "Search")

    def open_restore(self):
        print("Abriendo Restore de Paises")
        self._active_view = ServerSelectionView(self.parent, self, "Restore")

    def open_new_consultants(self):
        print("Abriendo Programa Nuevas")
        self._active_view = ServerSelectionView(self.parent, self, "Nuevas")

    def open_multi_order(self):
        print("Abriendo Multi Pedido")
        self._active_view = ServerSelectionView(self.parent, self, "Multi")

    def open_origen_pedido(self):
        print("Abriendo Origen Pedido")
        self._active_view = LaunchView("Origen")

    def open_devops(self):
        print("Abriendo DevOps")
        self._active_view = ServerSelectionView(self.parent, self, "DevOps")

    def open_aws_secrets(self):
        print("Abriendo AWS Secrets")
        self._active_view = LaunchView("AWSSecrets")

    def open_log_reserva(self):
        print("Abriendo Log Reserva")
        self._active_view = ServerSelectionView(self.parent, self, "Reserva")
        
    def oferta_final(self):
        print("Abriendo Upselling - Oft. Final")
        self._active_view = ServerSelectionView(self.parent, self, "Upselling")

    def open_contratos(self):
        print("Abriendo Gesti\u00f3n de Contratos Pendientes")
        self._active_view = ServerSelectionView(self.parent, self, "Contratos")

    def open_clone_user(self):
        print("Abriendo Clonar Usuario")
        self._active_view = ServerSelectionView(self.parent, self, "Clone")

    def open_admin_permisos(self):
        print("Abriendo Admin Permisos")
        self._active_view = ServerSelectionView(self.parent, self, "AdminPermisos")
