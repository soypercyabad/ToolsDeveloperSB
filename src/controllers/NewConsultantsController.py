from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class NewConsultantsController(BaseController):
    def __init__(self, server, username):
        super().__init__(server, username)
        
    def get_consultants_data(self, database, campania, consecutivo):
        try:
            with DatabaseConnection(self.server, self.port, database, self.username, self.password) as connection:
                cursor = connection.cursor()
                query = """
                    DECLARE @Campania INT = ?,
                    @ConsecutivoNueva INT = ?
                            
                    SELECT TOP 10 
                        U.CodigoUsuario, 
                        C.Codigo, 
                        CUPN.CodigoNivel, 
                        CPN.Participa, 
                        CPN.MontoVentaExigido, 
                        CPN.Campania,
                        C.ConsecutivoNueva,
                        CPN.CodigoPrograma
                    FROM ods.Consultora C
                    INNER JOIN ods.ConsultorasProgramaNuevas CPN ON CPN.CodigoConsultora = C.Codigo 
                    INNER JOIN Usuario U ON U.CodigoConsultora = C.Codigo
                    INNER JOIN ods.CuponesProgramaNuevas CUPN ON CUPN.CodigoPrograma = CPN.CodigoPrograma
                    WHERE C.ConsecutivoNueva = @ConsecutivoNueva
                    AND CPN.Campania = @Campania
                    AND CUPN.Campana = @Campania
                    AND CUPN.CodigoNivel = RIGHT('0' + CAST(@ConsecutivoNueva + 1 AS VARCHAR(2)), 2)
                    AND CPN.Participa = 1
                    AND C.AutorizaPedido = 1
                    ORDER BY NEWID()
                """
                
                cursor.execute(query, campania, consecutivo)
                results = cursor.fetchall()
                return results
                
        except DatabaseConnectionError as e:
            print(f"Error de conexión: {str(e)}")
            return []
        except Exception as e:
            print(f"Error al obtener datos de New Consultants: {str(e)}")
            return []