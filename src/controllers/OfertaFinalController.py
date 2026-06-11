from typing import Optional
from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class OfertaFinalController(BaseController):
    CAMPANIA_LENGTH = 6

    def __init__(self, server, username):
        super().__init__(server, username)

    def get_all_segmentos(self, database, campania):
        db = database or self.database
        try:
            with DatabaseConnection(self.server, self.port, db, self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute("SELECT CONCAT(OfertaFinalGrupoID, ' - ', Nombre) AS Segmento FROM OfertaFinalGrupo where OfertaFinalId IN (SELECT OfertaFinalId FROM OfertaFinal WHERE campaniaID = ?) AND Activo = 1", (campania,))
                return [row[0] for row in cursor.fetchall()]
        except DatabaseConnectionError as e: 
            print(f"Error de conexión: {str(e)}")
            return None
        except Exception as e:
            print(f"Error al obtener segmentos: {str(e)}")
            return None

    def get_all_consultoras(self, database, segmento, cantidad):
        db = database or self.database
        try:
            with DatabaseConnection(self.server, self.port, db, self.username, self.password) as connection:
                cursor = connection.cursor()
                sql_query = f"""
                SELECT TOP {int(cantidad)} 
                    U.CodigoUsuario, 
                    OFGC.CodigoConsultora, 
                    OFGC.OfertaFinalGrupoID, 
                    OFGC.Meta 
                FROM OfertaFinalGrupoConsultora OFGC
                JOIN USUARIO U 
                    ON U.CodigoConsultora = OFGC.CodigoConsultora
                WHERE OFGC.OfertaFinalGrupoID = ? 
                AND OFGC.Activo = 1
                ORDER BY NEWID();
                """
                cursor.execute(sql_query, (segmento,))
                return [row for row in cursor.fetchall()]
        except DatabaseConnectionError as e: 
            print(f"Error de conexión: {str(e)}")
            return None
        except Exception as e:
            print(f"Error al obtener consultoras: {str(e)}")
            return None

    def validate_oferta_final(self, dbname, campania, consultora):
        """Valida y obtiene la información de la oferta final."""

        print("Validando oferta final controller...")
        try:
            with DatabaseConnection(self.server, self.port, dbname, self.username, self.password) as connection:
                cursor = connection.cursor()

                # Definir la consulta SQL
                sql_query = """
                    DECLARE @CodigoConsultora NVARCHAR(50) = ?,  
                            @Campania INT = ?, 
                            @PedidoId INT = 0, 
                            @MetaLograda BIT,
                            @MontoFinal DECIMAL(18, 2),
                            @MontoFaltante DECIMAL(18, 2),
                            @EntregaInmediata BIT,
                            @MostrarPopupReserva BIT,
                            @MensajePopupReserva NVARCHAR(250),
                            @MensajeError NVARCHAR(250);

                    SELECT @PedidoId = ISNULL((SELECT PedidoId FROM PedidoWeb 
                                               WHERE CampaniaID = @Campania
                                               AND ConsultoraID = (SELECT TOP 1 ConsultoraID FROM Ods.Consultora WHERE Codigo = @CodigoConsultora)), 0);

                    -- Upselling Configutado
                    SELECT Activo AS UpsellingActivo FROM OfertaFinal WHERE CampaniaID = @Campania

                    -- Premios de oferta final
                    EXEC dbo.OfertaFinal_Calcular_Meta
                        @CodigoConsultora = @CodigoConsultora,
                        @Campania = @Campania,
                        @PedidoId = @PedidoId,
                        @MetaLograda = @MetaLograda OUTPUT,
                        @MontoFinal = @MontoFinal OUTPUT,
                        @MontoFaltante = @MontoFaltante OUTPUT,
                        @EntregaInmediata = @EntregaInmediata OUTPUT,
                        @MostrarPopupReserva = @MostrarPopupReserva OUTPUT,
                        @MensajePopupReserva = @MensajePopupReserva OUTPUT,
                        @MensajeError = @MensajeError OUTPUT;

                    -- Info del Popup
                    SELECT @MetaLograda AS MetaLograda,
                          @MontoFinal AS MontoFinal,
                          @MontoFaltante AS MontoFaltante,
                          @EntregaInmediata AS EntregaInmediata,
                          @MostrarPopupReserva AS MostrarPopupReserva,
                          @MensajePopupReserva AS MensajePopupReserva,
                          @MensajeError AS MensajeError;

                    -- Participa la consultora
                    SELECT * 
                    FROM OfertaFinalGrupoConsultora 
                    WHERE CodigoConsultora = @CodigoConsultora
                    AND OfertaFinalGrupoID IN (
                        SELECT OfertaFinalGrupoID 
                        FROM OfertaFinalGrupo 
                        WHERE OfertaFinalId IN (
                            SELECT OfertaFinalId  
                            FROM OfertaFinal 
                            WHERE campaniaID = @Campania
                        )
                    );

                    -- Reserva de la consultora
                    SELECT * 
                    FROM OfertaFinalEleccion 
                    WHERE OfertaFinalGrupoConsultoraID = (
                        SELECT OfertaFinalGrupoConsultoraID
                        FROM OfertaFinalGrupoConsultora 
                        WHERE CodigoConsultora = @CodigoConsultora
                        AND OfertaFinalGrupoID IN (
                            SELECT OfertaFinalGrupoID
                            FROM OfertaFinalGrupo 
                            WHERE OfertaFinalId = (
                                SELECT OfertaFinalId 
                                FROM OfertaFinal 
                                WHERE campaniaID = @Campania
                            )
                        )
                    );

                    -- Rango de montos incrementales
                    SELECT * 
                    FROM OfertaFinalRango 
                    WHERE OFERTAFINALID = (
                        SELECT OfertaFinalId 
                        FROM OfertaFinal 
                        WHERE campaniaID = @Campania
                    );
                """

                # Ejecutar consulta con parámetros
                cursor.execute(sql_query, (consultora, campania))

                # Capturar cada set de resultados
                results = {
                    "premios_oferta_final": [],
                    "info_popup": [],
                    "participa": [],
                    "config_upselling": [],
                    "reserva": [],
                    "rango": [],
                    "is_valid": True,
                    "error_message": ""
                }

                columns = [column[0] for column in cursor.description]
                results["config_upselling"] = [dict(zip(columns, row)) for row in cursor.fetchall()]
                cursor.nextset()
                # Imprimir config_upselling
                print("Config Upselling:", results["config_upselling"])

                # Primera tabla: Premios
                columns = [column[0] for column in cursor.description]
                results["premios_oferta_final"] = [dict(zip(columns, row)) for row in cursor.fetchall()]
                cursor.nextset()
                # Imprimir premios_oferta_final
                print("Premios Oferta Final:", results["premios_oferta_final"])

                # Segunda tabla: Info Popup
                columns = [column[0] for column in cursor.description]
                results["info_popup"] = [dict(zip(columns, row)) for row in cursor.fetchall()]
                cursor.nextset()
                # Imprimir info_popup
                print("Info Popup:", results["info_popup"])

                # Tercera tabla: Participa
                columns = [column[0] for column in cursor.description]
                results["participa"] = [dict(zip(columns, row)) for row in cursor.fetchall()]
                cursor.nextset()

                # Cuarta tabla: Reserva
                columns = [column[0] for column in cursor.description]
                results["reserva"] = [dict(zip(columns, row)) for row in cursor.fetchall()]
                cursor.nextset()
                # Imprimir reserva
                print("Reserva:", results["reserva"])

                # Quinta tabla: Rango
                columns = [column[0] for column in cursor.description]
                results["rango"] = [dict(zip(columns, row)) for row in cursor.fetchall()]
                # Imprimir rangos
                print("Rangos:", results["rango"])
                return results

        except DatabaseConnectionError as e:
            return {
                "premios_oferta_final": [],
                "info_popup": [],
                "participa": [],
                "config_upselling": [],
                "reserva": [],
                "rango": [],
                "is_valid": False,
                "error_message": f"Error de conexión: {str(e)}"
            }
        except Exception as e:
            return {
                "premios_oferta_final": [],
                "info_popup": [],
                "participa": [],
                "config_upselling": [],
                "reserva": [],
                "rango": [],
                "is_valid": False,
                "error_message": f"Error interno: {str(e)}"
            }
