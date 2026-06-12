import tkinter as tk

from controllers.ControllerFactory import ControllerFactory
from utils.theme import Theme

class LaunchView():
    def __init__(self, action_type):
        self.action_type = action_type
        self.view = None
        self.launch()

    def launch(self):
        try:
            view_cls = ControllerFactory.get_view(self.action_type)
            if view_cls:
                controller = ControllerFactory.create_controller(self.action_type, None, None)
                self.view = view_cls(controller)
        except Exception as e:
            import logging, traceback
            from views.components.ToastNotification import ToastNotification
            logging.getLogger(__name__).error(
                "Error al abrir vista '%s' en LaunchView: %s\n%s",
                self.action_type, e, traceback.format_exc()
            )
            ToastNotification.show_error("Error", f"No se pudo abrir la vista: {e}")