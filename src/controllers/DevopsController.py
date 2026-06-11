from pathlib import Path
import re
import time
from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class DevopsController(BaseController):
    def __init__(self, server, username):
        super().__init__(server, username)
    
    def execute_script(self, db_name, script_path):
        start = time.perf_counter()
        try:
            print(f"Executing script on {db_name}")
            
            with DatabaseConnection(self.server, self.port, db_name, self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute("SET LOCK_TIMEOUT 300000")  # 5 minutos de timeout para locks
                connection.timeout = 300  # 5 minutos de timeout por comando

                script = script_path.read_text(encoding='utf-8-sig')
                batch_commands = re.split(r'^\s*GO\s*$', script, flags=re.MULTILINE | re.IGNORECASE)

                for command in batch_commands:
                    if command.strip():
                        cursor.execute(command)

                cursor.commit()
                
            elapsed = round(time.perf_counter() - start, 2)
            print(f"Script executed successfully on {db_name} in {elapsed}s")
            return True, f"Ejecución con éxito → {elapsed}s"
            
        except DatabaseConnectionError as e:
            elapsed = round(time.perf_counter() - start, 2)
            print(f"Error de conexión en {db_name}: {str(e)}")
            return False, f"Error de conexión ({elapsed}s): {str(e)}"
            
        except Exception as e:
            elapsed = round(time.perf_counter() - start, 2)
            error_message = str(e)
            match = re.search(r"\[SQL Server\](.+)", error_message)
            clean_error = match.group(1).strip() if match else error_message

            print(f"Error al ejecutar script en {db_name}: {clean_error}")
            return False, f"Error ({elapsed}s): {clean_error}"