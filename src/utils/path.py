import os
from pathlib import Path
import sys

class PathHelper:
    @staticmethod    
    def resource_path(relative_path):
        """ Get absolute path to resource, works for dev and for PyInstaller """
        if getattr(sys, 'frozen', False):  # Si está empaquetado
            base_path = sys._MEIPASS
        else:
            # En desarrollo: anclar al directorio raíz del proyecto (2 niveles arriba de utils/)
            base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        return Path(base_path) / relative_path
