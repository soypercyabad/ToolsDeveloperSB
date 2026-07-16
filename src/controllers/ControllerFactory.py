from controllers.DevopsController import DevopsController
from controllers.AwsSecretsController import AwsSecretsController
from controllers.OfertaFinalController import OfertaFinalController
from controllers.OrigenPedidoController import OrigenPedidoController
from controllers.ReservaController import ReservaController
from controllers.RestoreController import RestoreController
from controllers.CampaignController import CampaignController
from controllers.NewConsultantsController import NewConsultantsController
from controllers.MultiOrderController import MultiOrderController
from controllers.ContratosController import ContratosController
from controllers.CloneUserController import CloneUserController
from controllers.AdminPermisosController import AdminPermisosController
from controllers.InfoConsultansController import InfoConsultansController

# Import de views para el mapeo de rutas (lazy dentro del método para evitar
# importaciones circulares con tkinter en el contexto del hilo principal)
class ControllerFactory:
    """
    Fuente única de verdad para el mapeo accion → (Controller, View).
    Unifica lo que antes estaba dividido en ControllerFactory + Routes.
    """

    # Mapa: action_type → clase del controlador (None si no necesita servidor)
    _CONTROLLERS = {
        "Restore":   RestoreController,
        "Search":    CampaignController,
        "Nuevas":    NewConsultantsController,
        "Multi":     MultiOrderController,
        "Origen":    OrigenPedidoController,   # no necesita server/user
        "DevOps":    DevopsController,
        "AWSSecrets": AwsSecretsController,
        "Reserva":   ReservaController,
        "Upselling": OfertaFinalController,
        "Contratos": ContratosController,
        "Clone":     CloneUserController,
        "AdminPermisos": AdminPermisosController,
        "InfoConsultans": InfoConsultansController,
    }

    # action_type que no requieren server/username (aceptan 0 args)
    _NO_SERVER = {"Origen", "AWSSecrets"}

    @staticmethod
    def create_controller(action_type: str, server: str = "", username: str = ""):
        """Instancia el controlador correspondiente al action_type."""
        cls = ControllerFactory._CONTROLLERS.get(action_type)
        if cls is None:
            raise ValueError(f"Controlador no definido para la acción: {action_type}")
        if action_type in ControllerFactory._NO_SERVER:
            return cls()
        return cls(server, username)

    @staticmethod
    def get_view(action_type: str):
        """
        Retorna la CLASE de la vista correspondiente al action_type.
        Usa imports directos dentro del método para que PyInstaller
        los detecte correctamente al compilar el ejecutable.
        """
        from views.CampaignView import CampaignView
        from views.RestoreView import RestoreView
        from views.NewConsultantsView import NewConsultantsView
        from views.MultiOrderView import MultiOrderView
        from views.OrigenPedidoView import OrigenPedidoView
        from views.DevopsView import DevopsView
        from views.AwsSecretsView import AwsSecretsView
        from views.ReservaView import ReservaView
        from views.OfertaFinalView import OfertaFinalView
        from views.ContratosView import ContratosView
        from views.CloneUserView import CloneUserView
        from views.AdminPermisosView import AdminPermisosView
        from views.InfoConsultansView import InfoConsultansView

        view_map = {
            "Search":    CampaignView,
            "Restore":   RestoreView,
            "Nuevas":    NewConsultantsView,
            "Multi":     MultiOrderView,
            "Origen":    OrigenPedidoView,
            "DevOps":    DevopsView,
            "AWSSecrets": AwsSecretsView,
            "Reserva":   ReservaView,
            "Upselling": OfertaFinalView,
            "Contratos": ContratosView,
            "Clone":     CloneUserView,
            "AdminPermisos": AdminPermisosView,
            "InfoConsultans": InfoConsultansView,
        }
        return view_map.get(action_type)
