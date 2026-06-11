# components/SQLScriptGenerator.py
import tkinter as tk
from views.components.ToastNotification import ToastNotification
import textwrap

class SQLScriptGenerator:
    def __init__(self, template: str, clipboard_root: tk.Tk):
        self.template = textwrap.dedent(template).strip()
        self.clipboard_root = clipboard_root
        
    def generate_script_prol(self, data: dict) -> str:
        try:
            # Convertir todos los valores a strings
            str_data = {k: str(v) for k, v in data.items()}
            
            # Formatear período (AAAAMM)
            periodo = f"{str_data.get('COD_PERIODO', '')[:4]}{str_data.get('COD_PERIODO', '')[4:6]}"
            
            # Manejar montos decimales
            monto_minimo = str_data.get('MONTO_MINIMO', '0').replace(',', '.')
            monto_maximo = str_data.get('MONTO_MAXIMO', '0').replace(',', '.')

            is_incorrect_zona = len(str_data.get('COD_ZONA', '')) == 3

            if is_incorrect_zona:
                str_data['COD_ZONA'] = '0' + str_data['COD_ZONA']
            
            return self.template.format(
                LISTA_CODVTA=str_data.get('LISTA_CODVTA', ''),
                LISTA_CANT=str_data.get('LISTA_CANT', ''),
                PERIODO=periodo,
                ZONA=str_data.get('COD_ZONA', ''),
                COD_CONSULTORA=str_data.get('COD_CONSULTORA', ''),
                MONTO_MINIMO=monto_minimo,
                TIPO=str_data.get('TIPOVALIDACION', ''),
                ESTADOCONSULTORA=str_data.get('ESTADOCONSULTORA', '0'),
                MONTO_MAXIMO=monto_maximo,
                LISTA_INDRECUPERA=str_data.get('LISTA_INDRECUPERA', '')
            )
            
        except Exception as e:
            ToastNotification.show_error("Error", f"Error generando script: {str(e)}")
            return ""

    def copy_to_clipboard(self, script: str):
        self.clipboard_root.clipboard_clear()
        self.clipboard_root.clipboard_append(script)
        ToastNotification.show_success("Exitoso", "Script copiado al portapapeles")