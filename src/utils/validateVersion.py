import os
import sys
import time
import threading
from packaging.version import parse as parse_version
import requests
from pathlib import Path
from queue import Queue
from views.components.CustomMessageBox import CustomMessageBox
from views.components.ToastNotification import ToastNotification
from config import Config
from utils.path import PathHelper
import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from views.components.UpdateDownloadView import UpdateDownloadView



class ValidateVersion:
    """
    Lógica de validación y descarga de actualizaciones.
    Responsabilidad única: verificar versiones, descargar y aplicar update.
    La UI se delega completamente a UpdateDownloadView.
    """
    REPO_API_URL = "https://api.github.com/repos/soypercyabad/ToolsDeveloperSB/releases/latest"
    CURRENT_EXE_NAME = "ToolsDeveloperSB.exe"
    TEMP_EXE_NAME = "new_ToolsDeveloperSB.exe"
    OLD_EXE_NAME = "Old_ToolsDeveloperSB.exe"

    def __init__(self, version, view=None):
        self.current_dir = PathHelper.resource_path("")
        self.current_version = version
        self.view = view
        self.update_queue = Queue()
        self._ui: "UpdateDownloadView | None" = None  # referencia a la vista

    def _make_request(self, url, headers=None):
        """Realiza una solicitud HTTP y maneja errores comunes."""
        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            print(f"Error en la solicitud HTTP: {e}")
            raise

    def check_for_update(self):
        """Verifica si hay actualizaciones disponibles."""
        try:
            headers = {
                "User-Agent": "ToolsDeveloperSB",
                "Authorization": f"Bearer {Config.GH_TOKEN}"
            }
            response = self._make_request(self.REPO_API_URL, headers=headers)
            latest_release = response.json()

            latest_version_str = latest_release.get('tag_name', '').lstrip("v")
            latest_version = parse_version(latest_version_str)
            current_version = parse_version(self.current_version)

            is_update_available = latest_version > current_version
            return is_update_available, latest_release if is_update_available else None
        except Exception as e:
            print(f"Error verificando actualizaciones: {e}")
            return False, None

    def check_updates_background(self):
        """Verifica actualizaciones en segundo plano."""
        def update_check():
            try:
                update_available, release_data = self.check_for_update()
                if update_available:
                    self.update_queue.put(release_data)
                    if self.view:
                        self.view.after(100, self.handle_update_notification)
            except Exception as e:
                print(f"Error en la verificación de actualizaciones: {e}")

        threading.Thread(target=update_check, daemon=True).start()

    def handle_update_notification(self):
        """Muestra una notificación de actualización disponible."""
        if not self.update_queue.empty():
            release_data = self.update_queue.get()
            response = CustomMessageBox.ask_yes_no(
                self.view,
                "Actualización disponible",
                f"version {release_data['tag_name']} disponible. ¿Deseas actualizar ahora?"
            )
            if response:
                self.download_and_apply_update(release_data)

    def download_and_apply_update(self, release_data):
        """Inicia el proceso de descarga y muestra la vista de progreso."""
        from views.components.UpdateDownloadView import UpdateDownloadView

        parent = self.view.master if self.view else None
        tag_name = release_data.get("tag_name", "")

        self._ui = UpdateDownloadView(
            parent=parent,
            tag_name=tag_name,
            on_restart_callback=None   # se asigna después de tener el script path
        )

        self.last_update_time = time.time()
        self.last_downloaded = 0
        self._is_download_complete = False

        def perform_update():
            try:
                if not release_data.get("assets"):
                    raise Exception("No hay archivos en la release")

                # MOMENTO 1: animación de puntos 3 segundos
                for _ in range(3):
                    for dots in [".", "..", "..."]:
                        if not self._ui or not self._ui.exists():
                            return
                        self._ui.set_status_text(f"Iniciando descarga {dots}")
                        self._ui.update_now()
                        time.sleep(0.33)

                asset = release_data["assets"][0]
                self._download_new_version(asset["url"])

            except Exception as e:
                print(f"Error durante la descarga: {e}")
                ToastNotification.show_error("Error", f"Fallo en la actualización: {e}")
                if self._ui:
                    self._ui.destroy()

        threading.Thread(target=perform_update, daemon=True).start()

    # ── Descarga ──────────────────────────────────────────────────────────────

    def _download_new_version(self, download_url):
        """Descarga la nueva versión y notifica a la UI."""
        headers = {
            "User-Agent": "ToolsDeveloperSB",
            "Authorization": f"Bearer {Config.GH_TOKEN}",
            "Accept": "application/octet-stream"
        }

        response = self._make_request(download_url, headers=headers)
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0

        ruta_actual_exe = Path(sys.executable).resolve()
        ruta_temporal_new_exe = ruta_actual_exe.with_name(self.TEMP_EXE_NAME)
        ruta_temporal_old_exe = ruta_actual_exe.with_name(self.OLD_EXE_NAME)
        update_script_path = ruta_actual_exe.with_name("update_script.bat")

        print(f"Guardando ejecutable en: {ruta_temporal_new_exe}")

        with open(ruta_temporal_new_exe, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    self._update_progress(downloaded, total_size)

        self._create_update_script(ruta_actual_exe, ruta_temporal_new_exe, ruta_temporal_old_exe, update_script_path)

        # Notificar fin a la UI (hilo principal)
        self._is_download_complete = True
        if self._ui and self._ui.exists():
            self._ui.schedule(0, lambda: self._on_download_finished(update_script_path))

    def _update_progress(self, downloaded, total_size):
        """MOMENTO 2: actualiza barra y label de progreso."""
        if not self._ui or not self._ui.exists() or self._is_download_complete:
            return
        try:
            progress_val = (downloaded / total_size) if total_size > 0 else 0
            downloaded_mb = downloaded / (1024 * 1024)
            total_mb = total_size / (1024 * 1024)
            progress_percent = progress_val * 100

            current_time = time.time()
            if current_time - self.last_update_time >= 0.3:
                self._ui.set_progress(progress_val)
                self._ui.set_status_text(
                    f"{downloaded_mb:.1f} MB / {total_mb:.1f} MB ({progress_percent:.1f}%)"
                )
                self._ui.refresh()
                self.last_update_time = current_time
                self.last_downloaded = downloaded
        except Exception as e:
            print(f"Error actualizando progreso: {e}")

    def _on_download_finished(self, update_script_path):
        """MOMENTO 3: descarga terminada, delega a la vista."""
        def proceed():
            if getattr(sys, 'frozen', False):
                print(f"Ejecutando script de actualización: {update_script_path}")
                subprocess.Popen([str(update_script_path)], shell=True, close_fds=True)
                os._exit(0)
            else:
                if self._ui:
                    self._ui.destroy()
                CustomMessageBox.show_info(
                    self.view if self.view else self._ui.window,
                    "Modo Desarrollo",
                    "Descarga finalizada. No se reinicia porque no es .exe."
                )

        if self._ui:
            self._ui._on_restart = proceed
            self._ui.show_complete()

    # ── Script de actualización ───────────────────────────────────────────────

    def _create_update_script(self, ruta_actual_exe, ruta_temporal_new_exe, ruta_temporal_old_exe, script_path):
        """Crea un script .bat que reemplaza el ejecutable cuando la app esté cerrada."""
        directorio_base = ruta_actual_exe.parent

        update_script_content = f"""@echo off
        echo Esperando a que el programa termine completamente...
        
        :LOOP
        tasklist | find /i "{ruta_actual_exe.name}" >nul
        if not errorlevel 1 (
            echo Esperando cierre de {ruta_actual_exe.name}...
            timeout /t 1 /nobreak >nul
            goto LOOP
        )

        echo Cambiando al directorio del ejecutable...
        cd /d "{directorio_base}"

        echo Eliminando ejecutable anterior si existe...
        del "Old_ToolsDeveloperSB.exe" 1>nul

        echo Renombrando ejecutable actual {ruta_actual_exe.name} como {ruta_temporal_old_exe.name}...
        rename "ToolsDeveloperSB.exe" "Old_ToolsDeveloperSB.exe"

        echo Renombrando nueva versión {ruta_temporal_new_exe.name} a {ruta_actual_exe.name}...
        rename "new_ToolsDeveloperSB.exe" "ToolsDeveloperSB.exe"

        echo Eliminando ejecutable antiguo...
        del "Old_ToolsDeveloperSB.exe" 1>nul

        echo Eliminando el script de actualización...
        del "%~f0"
        """

        with open(script_path, "w") as script_file:
            script_file.write(update_script_content)

        print(f"Script de actualización creado en: {script_path}")

    # ── Utilidad ─────────────────────────────────────────────────────────────

    @staticmethod
    def get_app_version():
        try:
            with open(PathHelper.resource_path("version.txt"), 'r') as f:
                return f.read().strip()
        except Exception as e:
            print(f"Error reading version: {e}")
            return "0.0.0"
