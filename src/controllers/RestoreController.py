from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


from utils.helpers import Helpers

class RestoreController(BaseController):
    def __init__(self, server, username):
        super().__init__(server, username)

    def get_restore_data(self, database):
        try:
            with DatabaseConnection(self.server, self.port, database, self.username, self.password) as connection:
                cursor = connection.cursor()

                # 1. Obtener la configuración dinámica del servidor
                server_config = Helpers.get_server_config(self.server)
                allowed_suffixes = []
                if server_config:
                    for suf in server_config.get("ods_suffixes", []):
                        if suf not in allowed_suffixes:
                            allowed_suffixes.append(suf)
                    envs = server_config.get("environments", [])
                    for i in range(1, len(envs)):
                        suf = f"_{envs[i]}"
                        if suf not in allowed_suffixes:
                            allowed_suffixes.append(suf)
                            
                # 2. Construir dinámicamente las cláusulas WHERE
                where_clauses = [
                    "rs.destination_database_name LIKE 'GEOBELCORP%'",
                    "rs.destination_database_name LIKE 'SOPORTECONSULTORAS%'",
                    "rs.destination_database_name LIKE 'APPCATALOGO%'"
                ]
                where_clauses.append("(rs.destination_database_name LIKE 'Belcorp%' AND rs.destination_database_name NOT LIKE '%[_]%')")
                where_clauses.append("(rs.destination_database_name LIKE 'PROL%' AND rs.destination_database_name NOT LIKE '%[_]%')")
                where_clauses.append("(rs.destination_database_name LIKE 'ODS[_]%' AND LEN(rs.destination_database_name) = 6)")
                where_clauses.append("rs.destination_database_name LIKE 'ODS[_]%[_]F%'")

                for suf in allowed_suffixes:
                    where_clauses.append(f"rs.destination_database_name LIKE 'Belcorp%{suf}'")
                    where_clauses.append(f"rs.destination_database_name LIKE 'PROL%{suf}'")
                    where_clauses.append(f"rs.destination_database_name LIKE 'ODS%{suf}'")

                where_sql = " \n                        OR ".join(where_clauses)

                # 3. Construir dinámicamente el orden (ORDER BY)
                order_cases = [
                    "WHEN destination_database_name LIKE 'Belcorp%' AND destination_database_name NOT LIKE '%[_]%' THEN 1"
                ]
                idx = 2
                for suf in allowed_suffixes:
                    order_cases.append(f"WHEN destination_database_name LIKE 'Belcorp%{suf}' THEN {idx}")
                    idx += 1
                
                order_cases.append(f"WHEN destination_database_name LIKE 'ODS[_]%' AND LEN(destination_database_name) = 6 THEN {idx}")
                idx += 1
                
                for suf in allowed_suffixes:
                    order_cases.append(f"WHEN destination_database_name LIKE 'ODS%{suf}' THEN {idx}")
                    idx += 1
                
                order_cases.append(f"WHEN destination_database_name LIKE 'GEOBELCORP%' THEN {idx}")
                idx += 1
                order_cases.append(f"WHEN destination_database_name LIKE 'SOPORTECONSULTORAS%' THEN {idx}")
                idx += 1
                order_cases.append(f"WHEN destination_database_name LIKE 'APPCATALOGO%' THEN {idx}")
                idx += 1
                
                order_cases.append(f"WHEN destination_database_name LIKE 'PROL%' AND destination_database_name NOT LIKE '%[_]%' THEN {idx}")
                idx += 1
                for suf in allowed_suffixes:
                    order_cases.append(f"WHEN destination_database_name LIKE 'PROL%{suf}' THEN {idx}")
                    idx += 1
                
                order_sql = "\n                        ".join(order_cases)

                query = f"""
                WITH LatestRestore AS (
                    SELECT
                        destination_database_name,
                        MAX(restore_date) AS last_restore_date
                    FROM
                        msdb..restorehistory
                    GROUP BY
                        destination_database_name
                ),
                FilteredRestore AS (
                    SELECT
                        rs.destination_database_name,
                        rs.restore_date,
                        bs.backup_start_date,
                        bs.backup_finish_date,
                        bs.database_name AS source_database_name                    
                    FROM
                        msdb..restorehistory rs
                    INNER JOIN
                        msdb..backupset bs ON rs.backup_set_id = bs.backup_set_id
                    INNER JOIN
                        msdb..backupmediafamily bmf ON bs.media_set_id = bmf.media_set_id
                    INNER JOIN
                        LatestRestore lr ON rs.destination_database_name = lr.destination_database_name
                                        AND rs.restore_date = lr.last_restore_date
                    WHERE
                        {where_sql}
                )
                SELECT
                    destination_database_name,
                    restore_date,
                    backup_start_date,
                    backup_finish_date,
                    source_database_name
                FROM
                    FilteredRestore
                ORDER BY
                    CASE
                        {order_sql}
                        ELSE 999
                    END,
                    restore_date DESC;
                """
                cursor.execute(query)
                results = cursor.fetchall()
                return results

        except DatabaseConnectionError as e:
            print(f"Error de conexión al obtener datos de restauración: {str(e)}")
            return []
        except Exception as e:
            print(f"Error al obtener datos de restauración: {str(e)}")
            return []