import tkinter as tk

from controllers.ControllerFactory import ControllerFactory
from utils.theme import Theme

class LaunchView():
    def __init__(self, action_type):
        self.action_type = action_type
        self.view = None
        self.launch()

    def launch(self):
        view_cls = ControllerFactory.get_view(self.action_type)
        if view_cls:
            controller = ControllerFactory.create_controller(self.action_type, None, None)
            self.view = view_cls(controller)