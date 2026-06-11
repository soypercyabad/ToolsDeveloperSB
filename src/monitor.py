import os
import time
import subprocess
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from utils.path import PathHelper


class MyHandler(FileSystemEventHandler):
    def __init__(self, process):
        self.process = process

    def on_modified(self, event):
        _process = PathHelper.resource_path(".venv/Scripts/python.exe")

        if event.src_path.endswith(".py"):  # Solo reacciona a cambios en archivos .py
            print("Cambios detectados. Reiniciando la aplicación...")
            self.process.terminate()  # Termina el proceso actual
            self.process = subprocess.Popen([_process, "src/app.py"])  # Reinicia la aplicación

if __name__ == "__main__":
    # Inicia la aplicación por primera vez
    _process = PathHelper.resource_path(".venv/Scripts/python.exe")
    process = subprocess.Popen([_process, "src/app.py"])

    # Configura el observador para monitorear cambios
    event_handler = MyHandler(process)
    observer = Observer()
    observer.schedule(event_handler, path=".", recursive=True)  # Monitorea el directorio actual y subdirectorios
    observer.start()

    try:
        while True:
            time.sleep(1)  # Mantén el script en ejecución
    except KeyboardInterrupt:
        observer.stop()  # Detén el observador si se interrumpe el script
    observer.join()