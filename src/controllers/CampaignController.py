from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class CampaignController(BaseController):
    def __init__(self, server, username):
        super().__init__(server, username)

    def down_campaign_cs(self, database, campaign_id, consultora_id, periodo):
        try:
            with DatabaseConnection(self.server, self.port, database, self.username, self.password) as connection:
                cursor = connection.cursor()
                print(f"Campaign ID: {campaign_id}, Consultora ID: {consultora_id}, Periodo: {periodo}")
                
                query = """
                DECLARE @CODCONSULTORA VARCHAR(20) = ?;
                DECLARE @CAMPANA       VARCHAR(8)  = ?;
                DECLARE @PERIODO       INT         = ?;
                DECLARE @ZONAID        INT;
                DECLARE @DIASFALTANTES INT;
                DECLARE @DIASCRONOGRAMA INT;

                -- Cambiar campaña
                EXEC up_changecampaign @CODCONSULTORA, @CAMPANA;

                -- Lógica de periodo
                IF @PERIODO = 1
                BEGIN
                    SET @DIASFALTANTES = 4;
                    SET @DIASCRONOGRAMA = 5;
                END
                ELSE IF @PERIODO = 3
                BEGIN
                    SET @DIASFALTANTES = 0;
                    SET @DIASCRONOGRAMA = 1;
                END

                IF @PERIODO IN (1, 3)
                BEGIN
                    UPDATE ods.cronograma
                    SET fechainiciofacturacion   = CONVERT(VARCHAR(10), GETDATE() + @DIASFALTANTES, 121),
                        fechafinfacturacion      = CONVERT(VARCHAR(10), GETDATE() + @DIASFALTANTES, 121),
                        fechainiciorefacturacion = CONVERT(VARCHAR(10), GETDATE() + @DIASFALTANTES, 121),
                        fechafinrefacturacion    = CONVERT(VARCHAR(10), GETDATE() + @DIASFALTANTES, 121)
                    FROM ods.consultora c
                    INNER JOIN ods.zona z
                        ON z.zonaid = c.zonaid
                        AND z.regionid = c.regionid
                    INNER JOIN ods.cronograma cc
                        ON cc.zonaid = z.zonaid
                        AND cc.regionid = z.regionid
                    INNER JOIN ods.campania ccc
                        ON ccc.campaniaid = cc.campaniaid
                        AND ccc.codigo IN (@CAMPANA)
                    WHERE c.AutorizaPedido = 1
                        AND c.codigo IN (@CODCONSULTORA);

                    SET @ZONAID = (
                        SELECT TOP 1 c.zonaid
                        FROM ods.consultora c
                        INNER JOIN ods.zona z
                            ON z.zonaid = c.zonaid
                            AND z.regionid = c.regionid
                        INNER JOIN ods.cronograma cc
                            ON cc.zonaid = z.zonaid
                            AND cc.regionid = z.regionid
                        INNER JOIN ods.campania ccc
                            ON ccc.campaniaid = cc.campaniaid
                            AND ccc.codigo IN (@CAMPANA)
                        WHERE c.AutorizaPedido = 1
                            AND c.codigo IN (@CODCONSULTORA)
                    );

                    UPDATE dbo.ConfiguracionValidacionZona
                    SET diasduracioncronograma = @DIASCRONOGRAMA
                    WHERE zonaid = @ZONAID;
                END
                """

                cursor.execute(query, consultora_id, campaign_id, periodo)
                connection.commit()
                print(f"Descargando campaña {campaign_id} para consultora {consultora_id} en la base de datos {database}")
                return True, f"Campaña {campaign_id} modificada con éxito"
                
        except DatabaseConnectionError as e:
            print(f"Error de conexión: {str(e)}")
            return False, f"Error de conexión: {str(e)}"
        except Exception as e:
            print(f"Error al bajar campaña: {str(e)}")
            return False, f"Error: {str(e)}"