import customtkinter as ctk
from utils.helpers import Helpers
import tkinter as tk
from pathlib import Path
from PIL import Image
import requests
import sys
import os

from utils.theme import Theme
from utils.path import PathHelper

class ChangelogView(ctk.CTkToplevel):
    """Vista modal exclusiva para mostrar el changelog (novedades y correcciones)."""
    
    # Constantes tipográficas estandarizadas como en las otras Vistas maestras

    
    def __init__(self, master=None):
        super().__init__(master)
        
        self.title("Novedades y Actualizaciones")
        self.geometry("600x400")
        self.resizable(False, False)
        Helpers.set_window_icon(self)
        
        # Comportamiento Modal
        self.transient(master)
        self.grab_set()

        self._build_ui()
        self._load_changelog()

        Helpers.center_window(self)

    def _build_ui(self):
        # Fondo general gris clarito
        main_frame = ctk.CTkFrame(self, fg_color="#F2F2F2", corner_radius=0)
        main_frame.pack(fill="both", expand=True)
        
        # Header morado estilo estandar (idéntico a RestoreView)
        header_frame = ctk.CTkFrame(main_frame, fg_color="#5936AA", height=48, corner_radius=0)
        header_frame.pack(fill="x", side="top", pady=(10, 0), anchor="n")
        header_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            header_frame,
            text="Novedades de la actualización",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=24),
            text_color="#FFFFFF"
        ).pack(side="left", padx=24, pady=(6, 4))
        
        # Frame de contenido con margenes
        content_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=30, pady=(24, 20))

        # Título superior dinámico con el ícono empaquetado
        title_row = ctk.CTkFrame(content_frame, fg_color="transparent")
        title_row.pack(fill="x", pady=(0, 10))
        
        try:
            icon_path = PathHelper.resource_path("images/icon/app-update.png")
            title_icon_img = ctk.CTkImage(light_image=Image.open(icon_path), dark_image=Image.open(icon_path), size=(28, 28))
            ctk.CTkLabel(title_row, image=title_icon_img, text="").pack(side="left", padx=(0, 12))
        except Exception:
            pass

        # Leer versión dinámica
        current_version = "Desconocida"
        try:
            version_path = PathHelper.resource_path("version.txt")
            if not version_path.exists() and not getattr(sys, 'frozen', False):
                version_path = Path("version.txt").resolve()
            if version_path.exists():
                current_version = version_path.read_text(encoding='utf-8').strip()
        except Exception:
            pass

        self.changelog_main_title = ctk.CTkLabel(
            title_row,
            text=f"Cambios incluidos en la versión {current_version}",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=18),
            text_color="#1E1E1E"
        )
        self.changelog_main_title.pack(side="left")
        
        # Área de texto scrollable
        self.text_widget = ctk.CTkTextbox(
            content_frame,
            wrap="word",
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=14),
            fg_color="transparent",
            text_color="#1E1E1E",
            border_width=0,
            spacing1=2,
            spacing2=2,
            spacing3=2,
            scrollbar_button_color="#C2C2C2",
            scrollbar_button_hover_color="#A0A0A0"
        )
        self.text_widget.pack(fill="both", expand=True) 
        
        # Configurar tags internos para simular formato Markdown
        # Se expone el widget interno de Tkinter para inyectarle parámetros tipográficos puros
        _txt = self.text_widget._textbox
        _txt.tag_configure("version", font=(Theme.FONT_EXTRABOLD, 15), foreground=Theme.FG_ACCENT, spacing1=24, spacing3=4)
        _txt.tag_configure("date", font=(Theme.FONT_REGULAR, 11), foreground="#777777", spacing1=2, spacing3=14)
        _txt.tag_configure("category", font=(Theme.FONT_SEMIBOLD, 12, "bold"), foreground=Theme.FG_BADGE, spacing1=16, spacing3=8)
        _txt.tag_configure("item_title", font=(Theme.FONT_SEMIBOLD, 11), foreground=Theme.TEXT, spacing1=10, spacing3=2)
        _txt.tag_configure("item_desc", font=(Theme.FONT_REGULAR, 11), foreground="#444444", spacing1=2, spacing3=10, lmargin1=10, lmargin2=10)
        _txt.tag_configure("bullet_symbol", font=(Theme.FONT_SEMIBOLD, 11), foreground=Theme.FG_ACCENT, lmargin1=20, lmargin2=32, spacing1=2, spacing3=2)
        _txt.tag_configure("bullet_desc", font=(Theme.FONT_REGULAR, 11), foreground="#444444", lmargin1=32, lmargin2=32, spacing1=2, spacing3=4)
        _txt.tag_configure("normal", font=(Theme.FONT_REGULAR, 11), foreground="#333333")

    def _load_changelog(self):
        """Intenta cargar el archivo CHANGELOG.md de forma local o remota"""
        try:
            try:
                changelog_path = PathHelper.resource_path("CHANGELOG.md")
                if not changelog_path.exists():
                    if getattr(sys, 'frozen', False):
                        changelog_path = Path(sys.executable).parent / "CHANGELOG.md"
                    else:
                        changelog_path = Path("CHANGELOG.md").resolve()
 
                if changelog_path.exists():
                    content = changelog_path.read_text(encoding='utf-8')
                    self._render_content(content)
                else:
                    # Fallback remoto GitHub
                    try:
                        urls = [
                            "https://raw.githubusercontent.com/soypercyabad/ToolsDeveloperSB/master/CHANGELOG.md",
                            "https://raw.githubusercontent.com/soypercyabad/ToolsDeveloperSB/main/CHANGELOG.md"
                        ]
                        content = None
                        for url in urls:
                            try:
                                response = requests.get(url, timeout=2)
                                if response.status_code == 200:
                                    content = response.text
                                    break
                            except:
                                continue
                        
                        if content:
                            self._render_content(content)
                        else:
                            self.text_widget.insert("1.0", f"No se encontró el changelog local ni remoto.\n\nRuta local: {changelog_path}")
                    except Exception as e_net:
                         self.text_widget.insert("1.0", f"No se pudo cargar el changelog.\nError remoto: {str(e_net)}")

            except Exception as e_path:
                self.text_widget.insert("1.0", f"Error crítico al buscar el archivo: {str(e_path)}")

        except Exception as e:
            self.text_widget.insert("1.0", f"Falló al renderizar componentes: {str(e)}")
        
        # Bloquear caja para que no sea editable
        self.text_widget.configure(state="disabled")

    def _render_content(self, content):
        """Itera el markdown y lo inyecta a los tags correspondientes del texto visual"""
        lines = content.split('\n')
        
        expecting_date = False
        
        for line in lines:
            line = line.rstrip()
            
            # Ignorar líneas vacías
            if not line.strip():
                continue
            
            if line.startswith('# '):
                version_text = line[2:].strip()
                self.text_widget.insert(tk.END, version_text + '\n', "version")
                expecting_date = True
                
            elif expecting_date:
                # La línea inmediatamente después del título de versión es la fecha
                self.text_widget.insert(tk.END, line.strip() + '\n', "date")
                expecting_date = False
                
            elif line.startswith('## '):
                category_text = line[3:].strip()
                self.text_widget.insert(tk.END, category_text + '\n', "category")
                
            elif line.startswith('### '):
                item_title = line[4:].strip()
                self.text_widget.insert(tk.END, item_title + '\n', "item_title")
                
            elif line.startswith('- ') or line.startswith('• '):
                bullet_text = line[2:].strip()
                self.text_widget.insert(tk.END, "•  ", "bullet_symbol")
                # Permitimos formato negrita simple dentro del bullet
                bullet_text = bullet_text.replace('**', '')
                self.text_widget.insert(tk.END, bullet_text + '\n', "bullet_desc")
                
            else:
                # Texto normal o párrafo descriptivo
                normal_text = line.replace('**', '')
                self.text_widget.insert(tk.END, normal_text + '\n', "item_desc")
