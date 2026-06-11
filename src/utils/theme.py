import os
import ctypes
import ctypes.wintypes
from utils.path import PathHelper

class Theme:
    """Sistema de Diseño centralizado para la aplicación (CustomTkinter)"""
    
    # ── Fuentes ──
    FONT_EXTRABOLD= "Poppins ExtraBold"
    FONT_SEMIBOLD = "Poppins SemiBold"
    FONT_MEDIUM   = "Poppins Medium"
    FONT_REGULAR  = "Poppins Regular"
    FONT_LIGHT    = "Poppins Light"
    
    # ── Paleta de Colores (Figma) ──
    PURPLE_HEADER      = "#6436AB"
    PURPLE_BTN         = "#4A206A"
    PURPLE_BTN_HOVER   = "#5E2D80"
    
    GREEN_BTN          = "#2E753A"
    GREEN_BTN_HOVER    = "#235D2D"
    
    BLUE_BTN           = "#0277BD"
    BLUE_BTN_HOVER     = "#015A8F"
    
    TEAL_BTN           = "#1A505F"
    TEAL_BTN_HOVER     = "#15434F"
    
    RED_BTN            = "#E74C3C"
    RED_BTN_HOVER      = "#C0392B"
    
    INPUT_BG           = "#FDFDFD"
    INPUT_BORDER       = "#CAC4CF"
    INPUT_BG_SQL       = "#F4F4F4"
    INPUT_BORDER_SQL   = "#DDDDDD"
    
    WHITE              = "#EDEDED"
    TEXT               = "#1E1E1E"
    TEXT_MUTED         = "#A0A0A0"
    ARROW_COLOR        = "#6436AB"
    
    BG_MAIN            = "#F2F2F2"
    BG_CARD            = "#FFFFFF"
    FG_TITLE           = "#1E1E1E"
    FG_ACCENT          = "#5936AA"
    FG_BADGE           = "#D50260"
    
    # ── Dimensiones (Inputs/Widgets) ──
    INPUT_W = 250
    INPUT_H = 42
    LABEL_W = 110

    _fonts_loaded = False

    @classmethod
    def load_custom_fonts(cls):
        """
        Registra las fuentes Poppins (.ttf) en Windows usando la API GDI.
        Usa AddFontResourceW para que las fuentes estén disponibles
        por su nombre de subfamilia (ej: "Poppins SemiBold").
        Compatible con PyInstaller vía PathHelper.

        Corrección de condición de carrera:
        - Se llama a PostMessageW(HWND_BROADCAST, WM_FONTCHANGE) después de
          registrar las fuentes para que Windows notifique a todos los procesos
          (incluido el propio) de forma síncrona antes de que los widgets se creen.
        """
        if cls._fonts_loaded:
            return

        font_files = [
            "Poppins-Light.ttf",
            "Poppins-Medium.ttf",
            "Poppins-SemiBold.ttf",
            "Poppins-ExtraBold.ttf",
        ]

        try:
            gdi32    = ctypes.windll.gdi32
            user32   = ctypes.windll.user32

            loaded_count = 0
            for font_file in font_files:
                font_path = str(PathHelper.resource_path(os.path.join("fonts", font_file)))
                if os.path.exists(font_path):
                    result = gdi32.AddFontResourceW(font_path)
                    if result > 0:
                        loaded_count += 1
                else:
                    print(f"[Theme] ⚠ Fuente no encontrada: {font_path}")

            if loaded_count > 0:
                # WM_FONTCHANGE = 0x001D
                # Notifica a todos los procesos (HWND_BROADCAST = 0xFFFF) de forma
                # síncrona, garantizando que las fuentes estén disponibles antes
                # de que cualquier widget de Tkinter/CTk las solicite.
                HWND_BROADCAST = ctypes.wintypes.HWND(0xFFFF)
                WM_FONTCHANGE  = 0x001D
                user32.PostMessageW(HWND_BROADCAST, WM_FONTCHANGE, 0, 0)
                cls._fonts_loaded = True
                print(f"[Theme] [OK] {loaded_count}/{len(font_files)} fuentes Poppins cargadas")
            else:
                print("[Theme] [ERROR] No se pudo cargar ninguna fuente Poppins")

        except Exception as e:
            print(f"[Theme] Error al cargar fuentes: {e}")
