from config import Config

class Helpers:
    @staticmethod
    def get_server(entorno):
        config = Config.SERVERS.get(entorno)
        return config["server"] if config else None
    
    @staticmethod
    def get_user(entorno):
        config = Config.SERVERS.get(entorno)
        return config["user"] if config else None

    @staticmethod
    def get_server_config(server):
        for key, s in Config.SERVERS.items():
            if s["server"] == server:
                return s
        return None

    @staticmethod
    def get_port(server):
        config = Helpers.get_server_config(server)
        return config["port"] if config else None
    
    @staticmethod
    def get_password(server):
        config = Helpers.get_server_config(server)
        return config["pwd"] if config else None
        
    @staticmethod
    def get_text_server(server):
        config = Helpers.get_server_config(server)
        return config.get("label", server) if config else server

    @staticmethod
    def center_window(window):
        """Centra la ventana en el monitor donde se encuentra su padre (multi-monitor support),
        o en su defecto en la pantalla principal."""
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()

        x = 0
        y = 0
        centered_on_monitor = False

        parent = window.master
        if parent and parent.winfo_viewable():
            try:
                import sys
                if sys.platform == 'win32':
                    import ctypes
                    from ctypes import wintypes
                    
                    user32 = ctypes.windll.user32
                    
                    # Extraer HWND de Tkinter y buscar ventana top-level
                    hwnd = parent.winfo_id()
                    root_hwnd = user32.GetAncestor(hwnd, 2)  # GA_ROOT = 2
                    
                    # Obtener el monitor al que pertenece esa ventana
                    monitor_handle = user32.MonitorFromWindow(root_hwnd, 2) # MONITOR_DEFAULTTONEAREST = 2
                    
                    class RECT(ctypes.Structure):
                        _fields_ = [
                            ('left', ctypes.c_long),
                            ('top', ctypes.c_long),
                            ('right', ctypes.c_long),
                            ('bottom', ctypes.c_long)
                        ]
                        
                    class MONITORINFO(ctypes.Structure):
                        _fields_ = [
                            ('cbSize', wintypes.DWORD),
                            ('rcMonitor', RECT),
                            ('rcWork', RECT), # area descartando taskbar
                            ('dwFlags', wintypes.DWORD)
                        ]
                    
                    monitor_info = MONITORINFO()
                    monitor_info.cbSize = ctypes.sizeof(MONITORINFO)
                    
                    if user32.GetMonitorInfoW(monitor_handle, ctypes.byref(monitor_info)):
                        monitor_x = monitor_info.rcWork.left
                        monitor_y = monitor_info.rcWork.top
                        monitor_w = monitor_info.rcWork.right - monitor_info.rcWork.left
                        monitor_h = monitor_info.rcWork.bottom - monitor_info.rcWork.top
                        
                        # Centrar respecto a los límites de ESE monitor específicamente
                        x = monitor_x + (monitor_w // 2) - (width // 2)
                        y = monitor_y + (monitor_h // 2) - (height // 2)
                        centered_on_monitor = True
            except Exception as e:
                print(f"Error al intentar centrar multi-monitor: {e}")

        # Fallback si no hay window.master u ocurre algún error
        if not centered_on_monitor:
            screen_w = window.winfo_screenwidth()
            screen_h = window.winfo_screenheight()
            x = (screen_w // 2) - (width // 2)
            y = (screen_h // 2) - (height // 2) - 30 
            y = max(0, y)

        import tkinter as tk
        tk.Toplevel.geometry(window, f"{width}x{height}+{int(x)}+{int(y)}")
        window.update()
        window.deiconify()

    @staticmethod
    def set_window_icon(window):
        """Aplica el icono de la aplicación (fursona.ico) a la ventana."""
        from utils.path import PathHelper
        import os
        try:
            icon_path = PathHelper.resource_path("fursona.ico")
            if os.path.exists(icon_path):
                # Para ventanas CTk y Toplevel
                window.after(200, lambda: window.iconbitmap(icon_path))
        except Exception as e:
            print(f"No se pudo cargar el icono: {e}")
