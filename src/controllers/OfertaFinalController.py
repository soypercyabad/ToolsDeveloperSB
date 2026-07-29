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
                    SET NOCOUNT ON;
                    
                    DECLARE
                        @CodigoConsultora VARCHAR(25) = ?,
                        @Campania INT = ?,
                        @PedidoID INT = 0,

                        @OfertaFinalID INT,
                        @IdCmProcess VARCHAR(100),
                        @CodigoTipoOferta VARCHAR(15),
                        @OfertaFinalRangoID INT,
                        @OfertaFinalGrupoID INT,
                        @OfertaFinalGrupoConsultoraID INT,

                        @ImportePedido MONEY = 0,
                        @MetaEsperada MONEY = 0,
                        @MetaIncremental MONEY = 0,
                        @MetaFinal MONEY = 0,

                        @MetaLograda BIT = 0,
                        @MontoFaltante MONEY = 0,
                        @MontoFinal MONEY = 0,
                        @EntregaInmediata BIT = 0,
                        @MostrarPopupReserva BIT = 0,

                        @MensajePopupReserva VARCHAR(250) = '',
                        @MensajeError VARCHAR(250) = '',
                        @FlagReserva INT = 0,
                        @ExisteEleccion BIT = 0;


                    /* ============================================================
                    1. OBTENER PEDIDO
                    ============================================================ */

                    SELECT TOP 1
                        @PedidoID = PW.PedidoID
                    FROM PedidoWeb PW
                    INNER JOIN Ods.Consultora C
                        ON C.ConsultoraID = PW.ConsultoraID
                    WHERE PW.CampaniaID = @Campania
                    AND C.Codigo = @CodigoConsultora
                    ORDER BY PW.PedidoID DESC;


                    /* ============================================================
                    2. CONFIGURACIÓN DE OFERTA FINAL
                    ============================================================ */

                    SELECT TOP 1
                        @OfertaFinalID = OFI.OfertaFinalID,
                        @EntregaInmediata = ISNULL(OFI.EntregaInmediata, 0),
                        @CodigoTipoOferta = OFI.CodigoTipoOferta,
                        @IdCmProcess = OFI.IdCmProcess
                    FROM OfertaFinal OFI
                    WHERE OFI.CampaniaID = @Campania
                    AND OFI.Activo = 1
                    ORDER BY OFI.OfertaFinalID DESC;


                    /* Primer resultset: configuración de Upselling */

                    SELECT
                        ISNULL(Activo, 0) AS UpsellingActivo
                    FROM OfertaFinal
                    WHERE OfertaFinalID = @OfertaFinalID;


                    /* ============================================================
                    3. GRUPO Y META DE LA CONSULTORA
                    ============================================================ */

                    SELECT TOP 1
                        @OfertaFinalGrupoID = OFG.OfertaFinalGrupoID,
                        @OfertaFinalGrupoConsultoraID =
                            OFGC.OfertaFinalGrupoConsultoraID,
                        @MetaEsperada = ISNULL(OFGC.Meta, 0)
                    FROM OfertaFinalGrupo OFG
                    INNER JOIN OfertaFinalGrupoConsultora OFGC
                        ON OFGC.OfertaFinalGrupoID = OFG.OfertaFinalGrupoID
                    WHERE OFGC.CodigoConsultora = @CodigoConsultora
                    AND OFG.OfertaFinalID = @OfertaFinalID
                    ORDER BY OFGC.OfertaFinalGrupoConsultoraID DESC;


                    /* ============================================================
                    4. CALCULAR IMPORTE DEL PEDIDO
                    Esta función solamente debe realizar lectura.
                    ============================================================ */

                    IF ISNULL(@PedidoID, 0) > 0
                    AND @OfertaFinalID IS NOT NULL
                    AND @OfertaFinalGrupoID IS NOT NULL
                    BEGIN
                        SET @ImportePedido =
                            dbo.FN_ObtenerImportePedido(
                                @PedidoID,
                                @Campania,
                                @OfertaFinalID,
                                @OfertaFinalGrupoID,
                                @EntregaInmediata
                            );
                    END;

                    SET @ImportePedido = ISNULL(@ImportePedido, 0);


                    /* ============================================================
                    5. VALIDAR SI EL PEDIDO ESTÁ EN RESERVA
                    ============================================================ */

                    SELECT
                        @FlagReserva =
                            CASE
                                WHEN EstadoPedido = 202
                                AND ValidacionAbierta = 0
                                THEN 1
                                ELSE 0
                            END
                    FROM PedidoWeb
                    WHERE PedidoID = @PedidoID;

                    SET @FlagReserva = ISNULL(@FlagReserva, 0);


                    /* ============================================================
                    6. OBTENER RANGO E INCREMENTAL
                    ============================================================ */

                    SELECT TOP 1
                        @OfertaFinalRangoID = OFR.OfertaFinalRangoID,
                        @MetaIncremental = ISNULL(OFR.Incremental, 0)
                    FROM OfertaFinalRango OFR
                    WHERE OFR.OfertaFinalID = @OfertaFinalID
                    AND @ImportePedido BETWEEN OFR.RangoInicial AND OFR.RangoFinal
                    ORDER BY OFR.RangoInicial DESC;


                    /* ============================================================
                    7. VALIDAR SI EXISTE UNA ELECCIÓN
                    ============================================================ */

                    IF EXISTS
                    (
                        SELECT 1
                        FROM OfertaFinalEleccion
                        WHERE OfertaFinalGrupoConsultoraID =
                            @OfertaFinalGrupoConsultoraID
                    )
                    BEGIN
                        SET @ExisteEleccion = 1;
                    END;


                    /* ============================================================
                    8. CALCULAR POPUP SIN INSERTAR
                    ============================================================ */

                    IF @ExisteEleccion = 1
                    BEGIN
                        /*
                        Si existe una reserva, se utiliza la MetaFinal almacenada.
                        */

                        SELECT TOP 1
                            @MetaFinal = ISNULL(MetaFinal, 0)
                        FROM OfertaFinalEleccion
                        WHERE OfertaFinalGrupoConsultoraID =
                            @OfertaFinalGrupoConsultoraID
                        ORDER BY OfertaFinalEleccionID DESC;

                        SET @MostrarPopupReserva = 0;
                    END
                    ELSE
                    BEGIN
                        /*
                        Si no existe una reserva, se calcula temporalmente,
                        pero NO se ejecuta ningún INSERT.
                        */

                        SET @MetaFinal =
                            CASE
                                WHEN @ImportePedido + ISNULL(@MetaIncremental, 0)
                                    > ISNULL(@MetaEsperada, 0)
                                THEN @ImportePedido + ISNULL(@MetaIncremental, 0)
                                ELSE ISNULL(@MetaEsperada, 0)
                            END;

                        SET @MostrarPopupReserva =
                            CASE
                                WHEN @FlagReserva = 1
                                AND @ImportePedido > 0
                                AND @OfertaFinalGrupoConsultoraID IS NOT NULL
                                THEN 1
                                ELSE 0
                            END;
                    END;


                    /* ============================================================
                    9. RESULTADOS DEL CÁLCULO
                    ============================================================ */

                    SET @MetaFinal = ISNULL(@MetaFinal, 0);

                    SET @MetaLograda =
                        CASE
                            WHEN @ImportePedido >= @MetaFinal
                            AND @MetaFinal > 0
                            THEN 1
                            ELSE 0
                        END;

                    SET @MontoFaltante =
                        CASE
                            WHEN @MetaLograda = 1 THEN 0
                            WHEN @MetaFinal > @ImportePedido
                                THEN @MetaFinal - @ImportePedido
                            ELSE 0
                        END;

                    SET @MontoFinal = @MetaFinal;


                    /* ============================================================
                    10. MENSAJE DEL POPUP
                    ============================================================ */

                    SELECT TOP 1
                        @MensajePopupReserva =
                            CASE
                                WHEN @MetaLograda = 1
                                    THEN ISNULL(MensajePopupFelicitaciones, '')
                                ELSE ISNULL(MensajePopup, '')
                            END
                    FROM OfertaFinalRedaccion
                    WHERE OfertaFinalID = @OfertaFinalID;


                    /* ============================================================
                    11. PREMIOS
                    Segundo resultset
                    ============================================================ */

                    IF @OfertaFinalGrupoID IS NOT NULL
                    BEGIN
                        EXEC dbo.OfertaFinal_ListaPremios
                            @EntregaInmediata,
                            @Campania,
                            @OfertaFinalGrupoID,
                            @CodigoTipoOferta,
                            @IdCmProcess;
                    END
                    ELSE
                    BEGIN
                        /*
                        Devuelve la estructura esperada aunque no exista grupo.
                        Ajustar los tipos si las columnas reales son diferentes.
                        */
                        SELECT
                            CAST(NULL AS INT) AS OfertaFinalPremioID,
                            CAST(NULL AS VARCHAR(50)) AS CUV,
                            CAST(NULL AS VARCHAR(250)) AS Nombre,
                            CAST(NULL AS VARCHAR(500)) AS RutaImagen,
                            CAST(NULL AS BIT) AS Activo,
                            CAST(NULL AS MONEY) AS Precio
                        WHERE 1 = 0;
                    END;


                    /* ============================================================
                    12. INFORMACIÓN DEL POPUP
                    Tercer resultset
                    ============================================================ */

                    SELECT
                        @MetaLograda AS MetaLograda,
                        @MontoFinal AS MontoFinal,
                        @MontoFaltante AS MontoFaltante,
                        @EntregaInmediata AS EntregaInmediata,
                        @MostrarPopupReserva AS MostrarPopupReserva,
                        ISNULL(@MensajePopupReserva, '') AS MensajePopupReserva,
                        ISNULL(@MensajeError, '') AS MensajeError;


                    /* ============================================================
                    13. PARTICIPACIÓN DE LA CONSULTORA
                    Cuarto resultset
                    ============================================================ */

                    SELECT *
                    FROM OfertaFinalGrupoConsultora
                    WHERE OfertaFinalGrupoConsultoraID =
                        @OfertaFinalGrupoConsultoraID;


                    /* ============================================================
                    14. RESERVA EXISTENTE
                    Quinto resultset
                    ============================================================ */

                    SELECT *
                    FROM OfertaFinalEleccion
                    WHERE OfertaFinalGrupoConsultoraID =
                        @OfertaFinalGrupoConsultoraID
                    ORDER BY OfertaFinalEleccionID DESC;


                    /* ============================================================
                    15. RANGOS
                    Sexto resultset
                    ============================================================ */

                    SELECT *
                    FROM OfertaFinalRango
                    WHERE OfertaFinalID = @OfertaFinalID
                    ORDER BY RangoInicial;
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

                def fetch_next_dataset():
                    # Saltarse cualquier resultset vacío (ej: conteos de filas de inserts/updates intermedios)
                    while cursor.description is None:
                        try:
                            if not cursor.nextset():
                                return []
                        except Exception:
                            return []
                    columns = [column[0] for column in cursor.description]
                    try:
                        data = [dict(zip(columns, row)) for row in cursor.fetchall()]
                    except Exception:
                        data = []
                    try:
                        cursor.nextset()
                    except Exception:
                        pass
                    return data

                results["config_upselling"] = fetch_next_dataset()
                results["premios_oferta_final"] = fetch_next_dataset()
                results["info_popup"] = fetch_next_dataset()
                results["participa"] = fetch_next_dataset()
                results["reserva"] = fetch_next_dataset()
                print(f"[DEBUG_OFERTA] data: {results['reserva']}")
                results["rango"] = fetch_next_dataset()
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
            import traceback
            traceback.print_exc()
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

    def delete_reserva(self, database: str, eleccion_id: int) -> bool:
        """Elimina el registro de reserva en OfertaFinalEleccion por su clave primaria OfertaFinalEleccionID."""
        db = database or self.database
        try:
            print(f"[DEBUG_DELETE_CONN] Server={self.server} | Port={self.port} | DB={db} | User={self.username}")
            with DatabaseConnection(self.server, self.port, db, self.username, self.password) as connection:
                cursor = connection.cursor()
                
                # 1. Verificar si existe antes
                cursor.execute("SELECT COUNT(*) FROM dbo.OfertaFinalEleccion WHERE OfertaFinalEleccionID = ?", (eleccion_id,))
                exists_before = cursor.fetchone()[0] > 0
                
                if not exists_before:
                    print(f"[DEBUG_DELETE] El registro con OfertaFinalEleccionID={eleccion_id} no existe en la BD.")
                    return False
                    
                # 2. Ejecutar el DELETE
                cursor.execute("DELETE FROM dbo.OfertaFinalEleccion WHERE OfertaFinalEleccionID = ?", (eleccion_id,))
                connection.commit()
                
                # 3. Verificar si todavía existe después
                cursor.execute("SELECT COUNT(*) FROM dbo.OfertaFinalEleccion WHERE OfertaFinalEleccionID = ?", (eleccion_id,))
                exists_after = cursor.fetchone()[0] > 0
                
                success = not exists_after
                print(f"[DEBUG_DELETE] OfertaFinalEleccionID={eleccion_id} | ExistedBefore={exists_before} | ExistsAfter={exists_after} | Success={success}")
                return success
        except Exception as e:
            print(f"Error al eliminar reserva: {str(e)}")
            return False
