from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class ContratosController(BaseController):

    def __init__(self, server, username):
        super().__init__(server, username)

    def listar_consultoras_contratos(self, dbname: str) -> dict:
        """Obtiene la lista de consultoras con contratos pendientes."""
        try:
            with DatabaseConnection(self.server, self.port, dbname, self.username, self.password) as connection:
                cursor = connection.cursor()

                # Nombre del SP
                sp_name = "dbo.ObtenerConsultorasConContratosPendientes"

                # Verificar si existe el SP
                cursor.execute("""
                    SELECT 1
                    FROM sys.procedures
                    WHERE name = 'ObtenerConsultorasConContratosPendientes'
                      AND schema_id = SCHEMA_ID('dbo')
                """)
                sp_exists = cursor.fetchone() is not None

                # Crear SP si NO existe
                if not sp_exists:
                    cursor.execute("""
                    CREATE PROCEDURE dbo.ObtenerConsultorasConContratosPendientes
                    AS
                    BEGIN
                        SET NOCOUNT ON;

                        IF NOT EXISTS (
                            SELECT 1
                            FROM TablaLogicaDatos
                            WHERE TablaLogicaID = 307
                              AND Codigo = 'FlagPopupLegal'
                              AND Valor = '1'
                        )
                            RETURN;

                        ;WITH ContratosPendientes AS (
                            SELECT
                                CLV.ContratoLegalVersionID,
                                CL.Codigo
                            FROM ContratoLegal CL
                            JOIN ContratoLegalVersion CLV
                                ON CL.ContratoLegalID = CLV.ContratoLegalID
                            WHERE CL.Activo = 1
                              AND CLV.Activo = 1
                        )
                        SELECT DISTINCT TOP (50)
                            U.CodigoUsuario AS 'Cod. Usuario',
                            C.ConsultoraID,
                            C.Codigo AS 'Cod. Consultora',
                            C.PagoContado  AS 'Pago Contado'
                        FROM ods.Consultora C
                        INNER JOIN Usuario U 
                            ON U.CodigoConsultora = C.Codigo
                        LEFT JOIN ConsultoraCCI CCI 
                            ON C.Codigo = CCI.CodigoConsultora
                        JOIN ContratosPendientes CP
                            ON 1 = 1
                        LEFT JOIN ContratoLegalConsultora CLC
                            ON CLC.ContratoLegalVersionID = CP.ContratoLegalVersionID
                           AND CLC.ConsultoraID = C.ConsultoraID
                        WHERE
                            C.AutorizaPedido = 1
                            AND U.Bloqueado = 0
                            AND CLC.ConsultoraID IS NULL
                            AND NOT (
                                (ISNULL(CCI.codigoConsultora,'') = '' AND CP.Codigo = 'Contrato_MTO')
                                OR (C.PagoContado = 1 AND CP.Codigo = 'ContratoSB_CV')
                                OR (C.PagoContado = 0 AND CP.Codigo = 'ContratoSB_PC')
                            )
                            AND (
                                EXISTS (SELECT 1 FROM ContratoLegalConsultora WHERE ConsultoraID = C.ConsultoraID)
                                OR EXISTS (SELECT 1 FROM Contrato WHERE ConsultoraID = C.ConsultoraID)
                                OR EXISTS (SELECT 1 FROM ConsultoraCCI_Contrato WHERE ConsultoraID = C.ConsultoraID)
                            )
                        ORDER BY U.CodigoUsuario;
                    END
                    """)
                    connection.commit()

                # Ejecutar SP
                cursor.execute(f"EXEC {sp_name}")

                # Leer resultados como tuplas (formato unificado)
                data = cursor.fetchall()

                return {
                    "consultoras": data,
                    "is_valid": True,
                    "error_message": ""
                }

        except DatabaseConnectionError as e:
            return {
                "consultoras": [],
                "is_valid": False,
                "error_message": f"Error de conexión: {str(e)}"
            }
        except Exception as e:
            return {
                "consultoras": [],
                "is_valid": False,
                "error_message": f"Error interno: {str(e)}"
            }
