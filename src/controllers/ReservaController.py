from datetime import datetime
from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class ReservaController(BaseController):
    def __init__(self, server, username):
        super().__init__(server, username)

    def get_logs_consultora(self, db_name, campania, consultora, cantidad, fecha, origen):
        origen_desc = "Actual" if origen == "A" else "Histórico"
        try:
            # Fecha: si es hoy, se manda NULL (sin filtro de fecha)
            fecha_param = fecha
            fecha_date = datetime.strptime(fecha, "%Y-%m-%d").date()
            if fecha_date == datetime.today().date():
                fecha_param = None

            print(f"[Reserva] Origen: {origen_desc} | BD: {db_name} | Campaña: {campania} | Consultora: {consultora} | Top: {cantidad} | Fecha: {fecha_param or 'Sin filtro'}")

            # ── Filtro de fecha: se construye en Python para evitar el bug de '? IS NULL'
            # con pyodbc que hace que la fecha sea ignorada por el motor.
            fecha_filter_sql = ""
            fecha_params = []
            if fecha_param is not None:
                fecha_filter_sql = "AND L.FEC_INICIO >= ? AND L.FEC_INICIO < DATEADD(DAY, 1, ?)"
                fecha_params = [fecha_param, fecha_param]

            # ──────────────────────────────────────────────────────────────────────────
            # QUERY ACTUAL: PRL_LOG + PRL_LOGVALIDACIONES
            # JOIN por timestamp ±1s (modelo de datos original sin FK directa).
            # WITH (NOLOCK) para evitar bloqueos de lectura en tablas activas.
            # Query estático (sin sp_executesql) para reducir overhead de compilación.
            # ──────────────────────────────────────────────────────────────────────────
            if origen == 'A':
                query = f"""
                SELECT TOP ({int(cantidad)})
                    'Principal'            AS Origen,
                    LV.FEC_INICIO          AS FEC_VALIDACION,
                    L.OID_LOG,
                    L.MENSAJE_ERROR,
                    L.LINEAS_VALIDADAS,
                    L.COD_ZONA,
                    L.COD_CONSULTORA,
                    L.COD_PERIODO,
                    L.TIPOVALIDACION,
                    L.FEC_INICIO           AS FEC_EJECUCION,
                    L.FEC_FIN,
                    LV.FECHAPROCESO,
                    LV.LISTA_CODVTA,
                    LV.LISTA_CANT,
                    LV.LISTA_INDRECUPERA,
                    LV.ESTADOCONSULTORA,
                    LV.MONTO_MINIMO,
                    LV.MONTO_MAXIMO
                FROM PRL_LOG             L  WITH (NOLOCK)
                JOIN PRL_LOGVALIDACIONES LV WITH (NOLOCK)
                  ON LV.COD_CONSULTORA = L.COD_CONSULTORA
                 AND LV.PERIODO        = L.COD_PERIODO
                 AND LV.FEC_INICIO BETWEEN
                        DATEADD(SECOND, -1, L.FEC_INICIO)
                    AND DATEADD(SECOND,  1, L.FEC_INICIO)
                WHERE
                    L.COD_PERIODO        = ?
                    AND L.COD_CONSULTORA = ?
                    AND L.LINEAS_VALIDADAS > 0
                    {fecha_filter_sql}
                ORDER BY L.FEC_INICIO DESC
                """
                params = tuple([int(campania), consultora] + fecha_params)

            # ──────────────────────────────────────────────────────────────────────────
            # QUERY HISTÓRICO: PRL_LOG_HISTORICO + PRL_LOGVALIDACIONES_HIS
            # Misma lógica de JOIN. WITH (NOLOCK) es crítico aquí porque las tablas
            # históricas son masivas y los locks de lectura bloquean mucho más tiempo.
            # ──────────────────────────────────────────────────────────────────────────
            else:
                query = f"""
                SELECT TOP ({int(cantidad)})
                    'Historica'               AS Origen,
                    LV.FEC_INICIOLOG          AS FEC_VALIDACION,
                    L.OID_LOG,
                    L.MENSAJE_ERROR,
                    L.LINEAS_VALIDADAS,
                    L.COD_ZONA,
                    L.COD_CONSULTORA,
                    L.COD_PERIODO,
                    L.TIPOVALIDACION,
                    L.FEC_INICIO              AS FEC_EJECUCION,
                    L.FEC_FIN,
                    LV.FECHAPROCESO,
                    LV.LISTA_CODVTA,
                    LV.LISTA_CANT,
                    LV.LISTA_INDRECUPERA,
                    LV.ESTADOCONSULTORA,
                    LV.MONTO_MINIMO,
                    LV.MONTO_MAXIMO
                FROM PRL_LOG_HISTORICO          L  WITH (NOLOCK)
                JOIN PRL_LOGVALIDACIONES_HIS    LV WITH (NOLOCK)
                  ON LV.COD_CONSULTORA = L.COD_CONSULTORA
                 AND LV.PERIODO        = L.COD_PERIODO
                 AND LV.FEC_INICIOLOG BETWEEN
                        DATEADD(SECOND, -1, L.FEC_INICIO)
                    AND DATEADD(SECOND,  1, L.FEC_INICIO)
                WHERE
                    L.COD_PERIODO              = ?
                    AND L.COD_CONSULTORA       = ?
                    AND L.LINEAS_VALIDADAS     > 0
                    {fecha_filter_sql}
                ORDER BY L.FEC_INICIO DESC
                """
                params = tuple([int(campania), consultora] + fecha_params)

            with DatabaseConnection(self.server, self.port, db_name, self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute(query, *params)

                headers = [col[0] for col in cursor.description]
                results = cursor.fetchall()
                print(f"[Reserva] Resultado: {len(results)} registros encontrados")
                return headers, results

        except DatabaseConnectionError as e:
            print(f"[Reserva] Error de conexión en {db_name}: {str(e)}")
            return [], []
        except Exception as e:
            print(f"[Reserva] Error al ejecutar consulta en {db_name}: {str(e)}")
            return [], []
