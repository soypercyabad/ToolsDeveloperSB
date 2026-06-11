import webbrowser
import customtkinter as ctk
from utils.helpers import Helpers
from utils.theme import Theme
from utils.validateDriver import DriverValidator

class DriverMissingAlert:
    """
    Componente visual independiente para mostrar la alerta 
    de falta de Driver ODBC. Respeta el Principio de Responsabilidad Única.
    """
    
    @staticmethod
    def show(parent_window=None):
        # Iniciar modo visual por si se ejecuta antes de instanciar App
        ctk.set_appearance_mode("light")
        
        dialog = ctk.CTkToplevel(parent_window) if parent_window else ctk.CTk()
        dialog.title("Componente Requerido")
        dialog.geometry("450x300")
        dialog.resizable(False, False)
        dialog.configure(fg_color=Theme.WHITE)
        
        if parent_window:
            dialog.transient(parent_window)
            dialog.grab_set()
            
        Helpers.center_window(dialog)
        Helpers.set_window_icon(dialog)
        
        Theme.load_custom_fonts()
        
        content = ctk.CTkFrame(dialog, fg_color="transparent")
        content.pack(expand=True, fill="both", padx=30, pady=20)
        
        header_frame = ctk.CTkFrame(content, fg_color="transparent")
        header_frame.pack(fill="x", pady=(10, 15))
        
        ctk.CTkLabel(
            header_frame, text="⚠️",
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=38),
            text_color="#FF2B00"
        ).pack(side="top", pady=(0, 5))
        
        ctk.CTkLabel(
            header_frame, text="ODBC Driver No Encontrado",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=20),
            text_color=Theme.TEXT
        ).pack(side="top")
        
        ctk.CTkLabel(
            content,
            text=f"Esta aplicación requiere el {DriverValidator.REQUIRED_DRIVER} para conectarse a las bases de datos de SQL Server.",
            font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=13),
            text_color=Theme.TEXT,
            wraplength=380,
            justify="center"
        ).pack(pady=(0, 15))
        
        link_label = ctk.CTkLabel(
            content, 
            text="👉 Descargar ODBC Driver 17 aquí",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
            text_color=Theme.PURPLE_HEADER,
            cursor="hand2"
        )
        link_label.pack(pady=(0, 20))
        
        def open_download_link(*args):
            webbrowser.open(DriverValidator.DOWNLOAD_URL)
            
        link_label.bind("<Button-1>", open_download_link)
        link_label.bind("<Enter>", lambda e: link_label.configure(font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14, underline=True)))
        link_label.bind("<Leave>", lambda e: link_label.configure(font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14, underline=False)))
        
        def close_dialog():
            dialog.destroy()
            if not parent_window:
                dialog.quit()
                
        ctk.CTkButton(
            content, text="Cerrar",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
            fg_color="#FF2B00", hover_color="#CC2200",
            text_color=Theme.WHITE,
            width=140, height=36, corner_radius=8,
            command=close_dialog
        ).pack(side="bottom", pady=(0, 10))
        
        if not parent_window:
            dialog.mainloop()
        else:
            dialog.wait_window()
