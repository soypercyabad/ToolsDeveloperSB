from customtkinter.windows.widgets import font
from utils.path import PathHelper
from PIL import Image, ImageDraw
import tkinter as tk
from views.components.CustomMessageBox import CustomMessageBox
from views.components.ToastNotification import ToastNotification
from controllers.BaseController import BaseController
import customtkinter as ctk
from utils.theme import Theme
from utils.helpers import Helpers
from utils.config_manager import ConfigManager
from utils.validateVersion import ValidateVersion
from config import Config

class ServerManagerView(ctk.CTkToplevel):
    """Vista de Administrador para gestionar la lista de servidores dinámicos."""

    # ── Paleta Figma ──

    _TEAL_BTN         = "#1A505F"
    _TEAL_BTN_HOVER   = "#15434F"

    _INPUT_BG_SQL     = "#E7E4EA"
    _INPUT_BORDER_SQL = "#6436AB"

    def __init__(self, master=None):
        super().__init__(master)
        
        self.title("Gestión de Servidores (Admin)")
        self.geometry("850x600")
        self.resizable(False, False)
        Helpers.set_window_icon(self)
        self.configure(fg_color="#EBEBEB") # Fondo gris claro estilo Figma
        
        # Comportamiento Modal
        self.transient(master)
        self.grab_set()

        self.config_manager = ConfigManager()
        self.servers_dict = self.config_manager.get_servers()
        self._ctk_images = []
        
        self._build_ui()
        Helpers.center_window(self)

    def _build_ui(self):
        # ── Header ──
        header = ctk.CTkFrame(self, fg_color=Theme.PURPLE_HEADER, corner_radius=0, height=48)
        header.pack(fill="x", side="top", anchor="n")
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header, text="Configuración de Servidores",
            font=ctk.CTkFont(family=Theme.FONT_EXTRABOLD, size=22), text_color="#FFFFFF"
        ).pack(side="left", padx=24, pady=(4, 0))
        
        # ==========================================
        # FOOTER (Versión y Status)
        # ==========================================
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", side="bottom", pady=(4, 4), padx=20)

        # Footer izquierdo limpio para que la version quede alineada a la derecha
        
        ver = ValidateVersion.get_app_version()
        ctk.CTkLabel(
            footer, text=f"Versión {ver}",
            font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=12),
            text_color=Theme.FG_TITLE,
        ).pack(side="right")

        # ── Contenedor principal ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="x", expand=False, padx=24, pady=(20, 0))
        
        # ==========================================
        # COLUMNA IZQUIERDA (Lista de Servidores)
        # ==========================================
        left_col = ctk.CTkFrame(content, fg_color="transparent", width=250)
        left_col.pack(side="left", fill="y", expand=False)
        left_col.pack_propagate(False)
        
        ctk.CTkLabel(
            left_col, text="Servidores Actuales",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.FG_TITLE
        ).pack(anchor="w", pady=(0, 22))
        
        # Contenedor blanco para la lista con borde sutil
        list_container = ctk.CTkFrame(
            left_col, fg_color=Theme.INPUT_BG,
            border_color=Theme.INPUT_BORDER, border_width=2, corner_radius=8
        )
        list_container.pack(fill="both", expand=True)
        
        self.servers_scroll = ctk.CTkScrollableFrame(
            list_container, fg_color="transparent", corner_radius=0
        )
        self.servers_scroll.pack(fill="both", expand=True, padx=6, pady=(2, 6))
        self.server_buttons = {}
        
        btn_add = ctk.CTkButton(
            left_col, text="Nuevo servidor",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14),
            fg_color=self._TEAL_BTN, hover_color=self._TEAL_BTN_HOVER,
            text_color="#FFFFFF", corner_radius=8, height=36, width=140,
            command=self._clear_form
        )
        btn_add.pack(fill="x", side="bottom", pady=(10, 0))
        
        # ==========================================
        # COLUMNA DERECHA (Formulario)
        # ==========================================
        right_col = ctk.CTkFrame(content, fg_color="transparent")
        right_col.pack(side="right", fill="both", expand=True, padx=(30, 0))
        
        # --- SECCIÓN 1: Información del servidor ---
        self.sec1_header = ctk.CTkFrame(right_col, fg_color="transparent")
        self.sec1_header.pack(fill="x", pady=(0, 10))
        
        ctk.CTkLabel(
            self.sec1_header, text="Información del servidor",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.FG_TITLE
        ).pack(side="left")
        
        self._update_buttons_header(is_saving=False)

        # Card 1
        card1 = ctk.CTkFrame(
            right_col, fg_color=Theme.INPUT_BG_SQL,
            border_color=Theme.INPUT_BORDER, border_width=2, corner_radius=8,
        )
        card1.pack(fill="x", pady=(0, 12))
        
        row1 = ctk.CTkFrame(card1, fg_color="transparent")
        row1.pack(fill="x", padx=16, pady=10)
        
        self.entry_id = self._create_field(row1, "ID Interno (Ej: QA, DEV)", {"side": "left", "fill": "x", "expand": True, "padx": (0, 15)})
        self.entry_label = self._create_field(row1, "Etiqueta (Ej: Servidor DEV)", {"side": "left", "fill": "x", "expand": True})

        # --- SECCIÓN 2: Datos del servidor ---
        sec2_header = ctk.CTkFrame(right_col, fg_color="transparent")
        sec2_header.pack(fill="x", pady=(0, 5))

        ctk.CTkLabel(
            sec2_header, text="Datos del servidor",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.FG_TITLE
        ).pack(side="left")

        # Icono de copiar datos de servidor
        try:
            icon_path = PathHelper.resource_path("images/icon/copy.png")
            pil_img = Image.open(icon_path)
            copy_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(18, 18))
        except Exception:
            copy_img = None

        # ── Círculo blanco
        CIRCLE_SIZE = 32
        copy_circle = ctk.CTkFrame(
            sec2_header,
            width=CIRCLE_SIZE,
            height=CIRCLE_SIZE,
            corner_radius=CIRCLE_SIZE // 2,
            fg_color=Theme.WHITE,
            cursor="hand2",
        )
        copy_circle.pack(side="left", padx=(10, 0))
        copy_circle.pack_propagate(False)

        copy_icon = ctk.CTkLabel(
            copy_circle,
            text="" if copy_img else "📋",
            image=copy_img,
            fg_color="transparent",
            cursor="hand2",
        )
        copy_icon.place(relx=0.5, rely=0.5, anchor="center")

        # Hover: oscurecer el círculo al pasar el mouse
        def _on_enter(e):
            copy_circle.configure(fg_color="#D8D8D8")
        def _on_leave(e):
            copy_circle.configure(fg_color=Theme.WHITE)

        for widget in (copy_circle, copy_icon):
            widget.bind("<Button-1>", lambda e: self._copy_server_data_to_clipboard())
            widget.bind("<Enter>", _on_enter)
            widget.bind("<Leave>", _on_leave)
        
        # Card 2
        card2 = ctk.CTkFrame(
            right_col, fg_color=Theme.INPUT_BG_SQL,
            border_color=Theme.INPUT_BORDER, border_width=2, corner_radius=8,
        )
        card2.pack(fill="x", pady=(0, 12))
        
        c2_row1 = ctk.CTkFrame(card2, fg_color="transparent")
        c2_row1.pack(fill="x", padx=16, pady=(10, 5))
        
        self.entry_host = self._create_field(c2_row1, "Host / IP", {"side": "left", "fill": "x", "expand": True, "padx": (0, 15)})
        self.entry_port = self._create_field(c2_row1, "Puerto", {"side": "left", "fill": "x", "expand": True})
        
        c2_row2 = ctk.CTkFrame(card2, fg_color="transparent")
        c2_row2.pack(fill="x", padx=16, pady=(0, 10))
        
        self.entry_user = self._create_field(c2_row2, "Usuario", {"side": "left", "fill": "x", "expand": True, "padx": (0, 15)})
        self.entry_pwd = self._create_field(c2_row2, "Contraseña", {"side": "left", "fill": "x", "expand": True}, show="*")

        # --- SECCIÓN 3: Parámetros del entorno ---
        ctk.CTkLabel(
            right_col, text="Parámetros del entorno (Separados por coma)",
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=16), text_color=Theme.FG_TITLE
        ).pack(anchor="w", pady=(0, 5))
        
        # Card 3
        card3 = ctk.CTkFrame(
            right_col, fg_color=Theme.INPUT_BG_SQL,
            border_color=Theme.INPUT_BORDER, border_width=2, corner_radius=8,
        )
        card3.pack(fill="x", pady=(0, 0))
        
        c3_row1 = ctk.CTkFrame(card3, fg_color="transparent")
        c3_row1.pack(fill="x", padx=16, pady=10)
        
        self.entry_envs = self._create_field(c3_row1, "Ambientes", {"side": "left", "fill": "x", "expand": True, "padx": (0, 15)})
        self.entry_ods = self._create_field(c3_row1, "Sufijos ODS", {"side": "left", "fill": "x", "expand": True})

        # El footer ya fue empaquetado al inicio
        self._refresh_listbox()
        self._clear_form()

    def _create_field(self, parent, label_text, pack_opts, show=""):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(**pack_opts)
        
        ctk.CTkLabel(
            frame, text=label_text,
            font=ctk.CTkFont(family=Theme.FONT_SEMIBOLD, size=14), text_color=Theme.FG_TITLE
        ).pack(anchor="w", pady=(0, 4))
        
        entry = ctk.CTkEntry(
            frame, font=ctk.CTkFont(family=Theme.FONT_REGULAR, size=14),
            fg_color=Theme.INPUT_BG, border_color=Theme.INPUT_BORDER, height=36, show=show, corner_radius=8, text_color=Theme.TEXT, border_width=2
        )
        entry.pack(fill="x", expand=True)
        return entry
            

    def _refresh_listbox(self):
        for widget in self.servers_scroll.winfo_children():
            widget.destroy()
            
        self.server_buttons.clear()
        for key in sorted(self.servers_dict.keys()):
            btn = ctk.CTkButton(
                self.servers_scroll, text=f"  {key}",
                font=ctk.CTkFont(family=Theme.FONT_MEDIUM, size=14),
                fg_color="transparent", text_color=Theme.FG_TITLE,
                anchor="w", height=36, corner_radius=0,
            )
            btn.configure(command=lambda k=key: self._on_server_select(k))
            
            # Hover manual total (fondo + letra) porque configure repinta el widget
            def on_enter(e, b=btn):
                if b.cget("fg_color") == "transparent":
                    b.configure(text_color="#FFFFFF", fg_color="#815CB9")
            def on_leave(e, b=btn):
                if b.cget("fg_color") == "#815CB9":
                    b.configure(text_color=Theme.FG_TITLE, fg_color="transparent")
                    
            btn.bind("<Enter>", on_enter)
            btn.bind("<Leave>", on_leave)
            
            btn.pack(fill="x", pady=0, padx=0)
            self.server_buttons[key] = btn

    def _on_server_select(self, key):
        # Quitar selección visual de todos
        for k, btn in self.server_buttons.items():
            btn.configure(fg_color="transparent", text_color=Theme.TEXT)
            
        # Resaltar el seleccionado
        if key in self.server_buttons:
            self.server_buttons[key].configure(fg_color=Theme.PURPLE_HEADER, text_color="#FFFFFF")
            
        s = self.servers_dict.get(key)
        if not s: return
        
        self.entry_id.configure(state="normal")
        self.entry_id.delete(0, tk.END)
        self.entry_id.insert(0, key)
        self.entry_id.configure(state="disabled") # No permitir cambiar el ID
        
        self.entry_label.delete(0, tk.END)
        self.entry_label.insert(0, s.get("label", ""))
        
        self.entry_host.delete(0, tk.END)
        self.entry_host.insert(0, s.get("server", ""))
        
        self.entry_port.delete(0, tk.END)
        self.entry_port.insert(0, s.get("port", "1433"))
        
        self.entry_user.delete(0, tk.END)
        self.entry_user.insert(0, s.get("user", ""))
        
        self.entry_pwd.delete(0, tk.END)
        self.entry_pwd.insert(0, s.get("pwd", ""))
        
        self.entry_envs.delete(0, tk.END)
        self.entry_envs.insert(0, ", ".join(s.get("environments", [])))
        
        self.entry_ods.delete(0, tk.END)
        self.entry_ods.insert(0, ", ".join(s.get("ods_suffixes", [])))

    def _clear_form(self):
        if hasattr(self, "server_buttons"):
            for k, btn in self.server_buttons.items():
                btn.configure(fg_color="transparent", text_color=Theme.TEXT)
                
        self.entry_id.configure(state="normal")
        self.entry_id.delete(0, tk.END)
        self.entry_label.delete(0, tk.END)
        self.entry_host.delete(0, tk.END)
        self.entry_port.delete(0, tk.END)
        self.entry_port.insert(0, "1433")
        self.entry_user.delete(0, tk.END)
        self.entry_pwd.delete(0, tk.END)
        self.entry_envs.delete(0, tk.END)
        self.entry_ods.delete(0, tk.END)
        self.entry_id.focus()

    def _save_server(self):
        key = self.entry_id.get().strip().upper()
        etiqueta = self.entry_label.get().strip()
        servidor = self.entry_host.get().strip()
        puerto = self.entry_port.get().strip()
        usuario = self.entry_user.get().strip()
        password = self.entry_pwd.get().strip()
        
        required_fields = {
            "El ID Interno": key,
            "La Etiqueta": etiqueta,
            "El Servidor": servidor,
            "El Puerto": puerto,
            "El Usuario": usuario,
            "La Contraseña": password,
        }

        for field, value in required_fields.items():
            if not value:
                ToastNotification.show_error("Error de Validación", f"{field} es requerido")
                return
            
        envs = [x.strip() for x in self.entry_envs.get().split(',') if x.strip()]
        ods = [x.strip() for x in self.entry_ods.get().split(',') if x.strip()]

        self.servers_dict[key] = {
            "server": self.entry_host.get().strip(),
            "port": self.entry_port.get().strip(),
            "user": self.entry_user.get().strip(),
            "pwd": self.entry_pwd.get().strip(),
            "label": self.entry_label.get().strip(),
            "environments": envs,
            "ods_suffixes": ods
        }
        
        self._update_buttons_header(is_saving=True)
        self.update()
        
        # Subir a la nube
        success = self.config_manager.save_servers(self.servers_dict)
        Config.SERVERS = self.servers_dict # Actualizar en memoria viva siempre
        BaseController._database_cache.clear() # Limpiar cache SQL para forzar recarga de Regex
        self._refresh_listbox()
        
        if success:
            ToastNotification.show_success("Sincronizado", f"Servidor '{key}' guardado en la Nube")
        else:
            ToastNotification.show_warning("Guardado Local", "No se pudo sincronizar con GitHub")
            
        self._update_buttons_header(is_saving=False)

    def _delete_server(self):
        key = self.entry_id.get().strip().upper()
        if not key or key not in self.servers_dict:
            ToastNotification.show_error("Selección Requerida", "Selecciona un servidor de la lista para eliminar")
            return
            
        if not CustomMessageBox.ask_yes_no(self, "Confirmar Eliminación", f"¿Estás seguro que deseas eliminar permanentemente el servidor '{key}'?"):
            return
            
        # Delete from dict
        del self.servers_dict[key]
        
        self.btn_delete.configure(state="disabled")
        self.update()
        
        # Subir a la nube
        success = self.config_manager.save_servers(self.servers_dict)
        Config.SERVERS = self.servers_dict # Actualizar siempre
        BaseController._database_cache.clear() # Limpiar cache SQL
        self._refresh_listbox()
        self._clear_form()
        
        if success:
            ToastNotification.show_success("Eliminado", f"Servidor '{key}' eliminado de la Nube")
        else:
            ToastNotification.show_warning("Eliminado Local", "No se pudo eliminar en GitHub")
            
        self.btn_delete.configure(state="normal")

    def _copy_server_data_to_clipboard(self):
        key = self.entry_id.get().strip().upper()
        etiqueta = self.entry_label.get().strip()
        servidor = self.entry_host.get().strip()
        puerto = self.entry_port.get().strip()
        usuario = self.entry_user.get().strip()
        password = self.entry_pwd.get().strip()
        envs = self.entry_envs.get().strip()
        ods = self.entry_ods.get().strip()

        if not key or not servidor:
            ToastNotification.show_error("Sin datos", "No hay datos de servidor seleccionados para copiar")
            return

        data_str = (
            f"=== Datos del Servidor [{key}] ===\n"
            f"Host / IP: {servidor}\n"
            f"Puerto: {puerto}\n"
            f"Usuario: {usuario}\n"
            f"Contraseña: {password}\n"
        )

        try:
            self.clipboard_clear()
            self.clipboard_append(data_str)
            self.update()
            ToastNotification.show_success("Copiado", "Datos del servidor copiados al portapapeles")
        except Exception as e:
            ToastNotification.show_error("Error", f"No se pudo copiar: {e}")

    def _update_buttons_header(self, is_saving=False):
        # Destruir botones existentes para limpiar el layout y sus columnas internas
        if hasattr(self, "btn_save") and self.btn_save:
            try:
                self.btn_save.destroy()
            except:
                pass
        if hasattr(self, "btn_delete") and self.btn_delete:
            try:
                self.btn_delete.destroy()
            except:
                pass

        # Cargar imágenes
        try:
            pil_img_save = Image.open(PathHelper.resource_path("images/icon/save.png"))
            save_img = ctk.CTkImage(light_image=pil_img_save, dark_image=pil_img_save, size=(24, 24))
            self._ctk_images.append(save_img)
        except Exception:
            save_img = None

        try:
            pil_img_del = Image.open(PathHelper.resource_path("images/icon/delete.png"))
            delete_img = ctk.CTkImage(light_image=pil_img_del, dark_image=pil_img_del, size=(24, 24))
            self._ctk_images.append(delete_img)
        except Exception:
            delete_img = None

        # Crear y empaquetar botones nuevos
        if is_saving:
            self.btn_save = ctk.CTkButton(
                self.sec1_header, text=" Sincronizando...", image=save_img,
                fg_color=Theme.BLUE_BTN, hover_color=Theme.BLUE_BTN_HOVER,
                width=150, height=Theme.INPUT_H, corner_radius=8,
                state="disabled", command=self._save_server
            )
        else:
            self.btn_save = ctk.CTkButton(
                self.sec1_header, text="", image=save_img,
                fg_color=Theme.BLUE_BTN, hover_color=Theme.BLUE_BTN_HOVER,
                width=Theme.INPUT_H, height=Theme.INPUT_H, corner_radius=8,
                command=self._save_server
            )
        self.btn_save.pack(side="right", padx=(5, 0))

        self.btn_delete = ctk.CTkButton(
            self.sec1_header, text="", image=delete_img,
            fg_color=Theme.RED_BTN, hover_color=Theme.RED_BTN_HOVER,
            width=Theme.INPUT_H, height=Theme.INPUT_H, corner_radius=8,
            state="disabled" if is_saving else "normal", command=self._delete_server
        )
        self.btn_delete.pack(side="right", padx=(0, 5))
