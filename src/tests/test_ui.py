import sys
import os
import customtkinter as ctk
import time
import threading

# Añadir 'src' al path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from views.components.CustomMessageBox import CustomMessageBox
from views.components.ToastNotification import ToastNotification
from views.components.DriverMissingAlert import DriverMissingAlert
from views.components.UpdateDownloadView import UpdateDownloadView
from utils.theme import Theme
from utils.helpers import Helpers


class UITestApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        Theme.load_custom_fonts()
        Helpers.set_window_icon(self)

        self.title("Test de UI Components")
        self.geometry("400x550")
        ctk.set_appearance_mode("light")

        ctk.CTkLabel(self, text="Panel de Pruebas UI", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)

        # --- CustomMessageBox ---
        ctk.CTkLabel(self, text="CustomMessageBox", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 5))
        ctk.CTkButton(self, text="Show Success", command=lambda: CustomMessageBox.show_success(self, "Éxito", "Operación completada")).pack(pady=5)
        ctk.CTkButton(self, text="Show Error", command=lambda: CustomMessageBox.show_error(self, "Error", "No se pudo conectar")).pack(pady=5)
        ctk.CTkButton(self, text="Show Ask (Yes/No)", command=self.test_ask).pack(pady=5)

        # --- ToastNotification ---
        ctk.CTkLabel(self, text="ToastNotification", font=ctk.CTkFont(weight="bold")).pack(pady=(20, 5))
        ctk.CTkButton(self, text="Toast Success", command=lambda: ToastNotification.show_success("¡Bien!", "Datos guardados con éxito y se ha generado el archivo ")).pack(pady=5)
        ctk.CTkButton(self, text="Toast Error", command=lambda: ToastNotification.show_error("Error", "VPN desconectada. No se pudo establecer la conexión con el servidor, por favor, activa la VPN y vuelve a intentar")).pack(pady=5)

        # --- Alertas especiales ---
        ctk.CTkLabel(self, text="Alertas Especiales", font=ctk.CTkFont(weight="bold")).pack(pady=(20, 5))
        ctk.CTkButton(self, text="Driver Missing Alert", fg_color="#FF2B00", command=lambda: DriverMissingAlert.show(self)).pack(pady=5)
        ctk.CTkButton(self, text="Update UI (3 Momentos)", command=self.test_update_alert).pack(pady=5)

    def test_ask(self):
        res = CustomMessageBox.ask_yes_no(self, "Confirmación", "¿Deseas borrar los datos?")
        print(f"Resultado Ask: {res}")

    def test_update_alert(self):
        res = CustomMessageBox.ask_yes_no(
            self,
            "Actualización disponible",
            "version v1.8.1 disponible. ¿Deseas actualizar ahora?"
        )
        if res:
            self._run_update_simulation()

    def _run_update_simulation(self):
        """Simula el flujo completo usando UpdateDownloadView."""

        def on_restart():
            ui.destroy()
            CustomMessageBox.show_success(self, "Simulación", "¡Se reiniciaría la app en producción!")

        ui = UpdateDownloadView(
            parent=self,
            tag_name="v1.8.1",
            on_restart_callback=on_restart
        )

        def simulate():
            # MOMENTO 1: puntos animados 3 seg
            for _ in range(3):
                for dots in [".", "..", "..."]:
                    if not ui.exists():
                        return
                    ui.set_status_text(f"Iniciando descarga {dots}")
                    ui.update_now()
                    time.sleep(0.33)

            # MOMENTO 2: progreso
            total_mb = 15.5
            for i in range(101):
                if not ui.exists():
                    return
                ui.set_progress(i / 100)
                ui.set_status_text(f"{total_mb * i / 100:.1f} MB / {total_mb} MB ({i}.0%)")
                ui.refresh()
                time.sleep(0.03)

            # MOMENTO 3: completado
            if ui.exists():
                ui.schedule(0, ui.show_complete)

        threading.Thread(target=simulate, daemon=True).start()


if __name__ == "__main__":
    app = UITestApp()
    app.mainloop()
