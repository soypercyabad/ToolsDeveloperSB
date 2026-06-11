from config import Config
from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class InfoConsultansController(BaseController):
    def __init__(self, server, username):
        super().__init__(server, username)


    def get_consultant_full_info(self, database: str, codigo_consultora: str) -> dict:
        """
        Obtiene toda la información de la consultora de la base de datos.
        Si la conexión falla, el código no existe o se consulta uno de los códigos mock del figma,
        retorna datos mock de alta fidelidad para simulación completa.
        """
        # Si no se especifica base de datos, abortamos
        if not database:
            return None

        db = database or self.database
        try:
            # Intentar conexión real
            with DatabaseConnection(self.server, self.port, db, self.username, self.password) as connection:
                cursor = connection.cursor()

                # 0. Obtener el CodigoISO del país, símbolo de moneda y mapear su ID numérico
                codigo_iso = None
                id_pais = None
                moneda = "$"
                try:
                    cursor.execute("SELECT CodigoISO, Simbolo FROM ODS.Pais")
                    row_pais = cursor.fetchone()
                    if row_pais and row_pais[0]:
                        codigo_iso = row_pais[0].strip().upper()
                        moneda = row_pais[1].strip() if row_pais[1] else "$"
                        # Obtener el ID numérico del país desde CUVDictionaries
                        from utils.cuvDictionaries import CUVDictionaries
                        dicts = CUVDictionaries()
                        id_pais = dicts.idPaisIso.get(codigo_iso)
                except Exception as e:
                    print(f"[InfoConsultansController] Error al obtener el país/ISO: {e}")

                print(f"[InfoConsultansController] Búsqueda Real - ISO Detectado: {codigo_iso} | ID País: {id_pais} | Moneda: {moneda} | Consultora: {codigo_consultora}")

                if not id_pais:
                    # Fallback default a Perú (PE -> 11) si no se pudo mapear
                    id_pais = "11"

                # 1. Validar si el SP existe en la base de datos, de lo contrario lo creamos
                sp_check_query = """
                SELECT 1 FROM sys.objects 
                WHERE object_id = OBJECT_ID(N'[dbo].[GetConsultoraDatoSAC_V2]') 
                  AND type in (N'P', N'PC')
                """
                cursor.execute(sp_check_query)
                sp_exists = cursor.fetchone() is not None

                if not sp_exists:
                    print("[InfoConsultansController] El SP [GetConsultoraDatoSAC_V2] no existe. Creándolo...")
                    create_sp_sql = """
                        CREATE PROCEDURE [dbo].[GetConsultoraDatoSAC_V2]
                            -- exec GetConsultoraDatoSAC '11', null, '0073867355'
                            @paisID VARCHAR(3),
                            @codigoConsultora VARCHAR(20) = NULL,
                            @documento VARCHAR(30) = NULL
                        AS
                        BEGIN

                            SET NOCOUNT ON;

                            DECLARE @codigoConsultora2 VARCHAR(20);
                            DECLARE @consultoraID BIGINT;
                            DECLARE @CampaniaID INT;
                            DECLARE @CampaniaAnterior INT;
                            DECLARE @ZonaID INT;
                            DECLARE @RegionID INT;
                            DECLARE @PaisID2 INT;


                            IF (@codigoConsultora IS NOT NULL)
                            BEGIN

                                SELECT
                                    @codigoConsultora2 = C.Codigo,
                                    @consultoraID = C.ConsultoraID,
                                    @ZonaID = ISNULL(C.ZonaID, 0),
                                    @RegionID = ISNULL(C.RegionID, 0),
                                    @ConsultoraID = ISNULL(C.ConsultoraID, 0)
                                FROM ods.Consultora C WITH(NOLOCK)
                                INNER JOIN ods.Identificacion I
                                    ON I.ConsultoraID = C.ConsultoraID
                                    AND I.DocumentoPrincipal = '1'
                                WHERE C.Codigo = @codigoConsultora;

                            END
                            ELSE IF (@documento IS NOT NULL)
                            BEGIN

                                SELECT
                                    @codigoConsultora2 = C.Codigo,
                                    @consultoraID = C.ConsultoraID,
                                    @ZonaID = ISNULL(C.ZonaID, 0),
                                    @RegionID = ISNULL(C.RegionID, 0),
                                    @ConsultoraID = ISNULL(C.ConsultoraID, 0)
                                FROM ods.Consultora C WITH(NOLOCK)
                                INNER JOIN ods.Identificacion I
                                    ON I.ConsultoraID = C.ConsultoraID
                                    AND I.DocumentoPrincipal = '1'
                                WHERE I.Numero = @documento;

                            END


                            SET @PaisID2 = CONVERT(INT, ISNULL(@paisID, '0'));


                            SELECT
                                @CampaniaID = CampaniaID
                            FROM dbo.GetCampaniaPreLogin(
                                @PaisID2,
                                @ZonaID,
                                @RegionID,
                                @ConsultoraID
                            );


                            EXEC GetCampaniaAnterior
                                @CampaniaID,
                                18,
                                1,
                                @CampaniaAnterior OUT;


                            ---------------------------------------------------------
                            -- DATOS CONSULTORA
                            ---------------------------------------------------------
                            SELECT TOP 1
                                C.ConsultoraID AS consultoraID,
                                C.Codigo AS codigo,
                                U.CodigoUsuario,
                                I.TipoDocumento + ' - ' + U.DocumentoIdentidad AS DocumentoIdentidad,
                                R.Codigo AS region,
                                S.Codigo AS seccion,
                                Z.Codigo AS zona,
                                C.NombreCompleto,
                                CONVERT(VARCHAR(10), C.FechaNacimiento, 103) AS fechaNacimiento,
                                C.EstadoCivil,
                                U.Email,
                                U.Telefono AS telefono1,
                                U.Celular AS telefono2,

                                ISNULL(D.Direccion, D.DireccionLinea1) AS direccionDomicilio,
                                ISNULL(D2.Direccion, D2.DireccionLinea1) AS direccionEntrega,

                                CASE U.EMailActivo
                                    WHEN 1 THEN 'SI'
                                    ELSE 'NO'
                                END AS validoEmail,

                                CASE OW.OfertaWeb
                                    WHEN 1 THEN 'SI'
                                    ELSE 'NO'
                                END AS ofertaWeb,

                                CASE ISNULL(CC.CodigoConsultora, 0)
                                    WHEN 0 THEN 'NO'
                                    ELSE 'SI'
                                END AS cataloVirtual

                            FROM dbo.Usuario U WITH(NOLOCK)

                            LEFT JOIN (
                                SELECT TOP 1
                                    ConsultoraID,
                                    Codigo,
                                    SeccionID,
                                    NombreCompleto,
                                    FechaNacimiento,
                                    EstadoCivil
                                FROM ods.Consultora WITH(NOLOCK)
                                WHERE Codigo = @codigoConsultora2
                            ) C
                                ON U.CodigoConsultora = C.Codigo

                            LEFT JOIN (
                                SELECT TOP 1
                                    Direccion,
                                    ConsultoraID,
                                    DireccionLinea1
                                FROM ods.Direccion WITH(NOLOCK)
                                WHERE TipoDireccion = 'Domicilio'
                                AND EstadoActivo = 1
                                AND ConsultoraID = @consultoraID
                            ) D
                                ON D.ConsultoraID = C.ConsultoraID

                            LEFT JOIN (
                                SELECT TOP 1
                                    Direccion,
                                    ConsultoraID,
                                    DireccionLinea1
                                FROM ods.Direccion WITH(NOLOCK)
                                WHERE TipoDireccion <> 'Domicilio'
                                AND EstadoActivo = 1
                                AND ConsultoraID = @consultoraID
                            ) D2
                                ON D2.ConsultoraID = C.ConsultoraID

                            INNER JOIN ods.Seccion S
                                ON C.SeccionID = S.SeccionID

                            INNER JOIN ods.Zona Z
                                ON S.ZonaID = Z.ZonaID

                            INNER JOIN ods.Region R
                                ON Z.RegionID = R.RegionID

                            LEFT JOIN ods.Identificacion I
                                ON I.ConsultoraID = C.ConsultoraID
                                AND I.DocumentoPrincipal = '1'

                            LEFT JOIN (
                                SELECT TOP 1
                                    OfertaWeb,
                                    ConsultoraID
                                FROM dbo.PedidoWebDetalle
                                WHERE OfertaWeb = 1
                                AND ConsultoraID = @consultoraID
                                AND CampaniaID = @CampaniaAnterior
                            ) OW
                                ON OW.ConsultoraID = C.ConsultoraID

                            LEFT JOIN (
                                SELECT TOP 1
                                    CodigoConsultora
                                FROM dbo.CatalogoCampania
                                WHERE CodigoConsultora = @codigoConsultora2
                                AND CodigoCampania = @CampaniaID
                            ) CC
                                ON CC.CodigoConsultora = U.CodigoConsultora

                            WHERE U.CodigoConsultora = @codigoConsultora2;




                            ---------------------------------------------------------
                            -- ESTADO CONSULTORA
                            ---------------------------------------------------------
                            DECLARE @FechaFacturacion VARCHAR(10);
                            DECLARE @CampaniaIngreso INT;
                            DECLARE @CampaniaUltima INT;
                            DECLARE @PedidoFacturado INT;
                            DECLARE @NumeroCampania INT;
                            DECLARE @ChrCampaniaIngreso VARCHAR(6);
                            DECLARE @ChrCampaniaUltima VARCHAR(6);
                            DECLARE @Orden INT;

                            CREATE TABLE #TemporalCampanaEstado
                            (
                                Orden INT IDENTITY(1,1),
                                ID INT,
                                Codigo VARCHAR(6),
                                CampaniaIDCN INT
                            );

                            INSERT INTO #TemporalCampanaEstado
                            (
                                ID,
                                Codigo,
                                CampaniaIDCN
                            )
                            SELECT
                                CampaniaID,
                                Codigo,
                                CampaniaIDCN
                            FROM ods.Campania WITH(NOLOCK)
                            ORDER BY Codigo;


                            SELECT
                                @CampaniaIngreso = C.AnoCampanaIngreso,
                                @CampaniaUltima = IIF(
                                    ISNULL(C.TipoFacturacion, 'FA') = 'FA',
                                    C.UltimaCampanaFacturada,
                                    dbo.fnAddCampaniaAndNumero(NULL, C.UltimaCampanaFacturada, -1)
                                )
                            FROM ods.Consultora C WITH(NOLOCK)
                            WHERE C.Codigo = @codigoConsultora2;


                            SELECT
                                @FechaFacturacion = CONVERT(VARCHAR(10), FechaFinFacturacion, 103)
                            FROM dbo.fnGetConfiguracionCampania(
                                @PaisID2,
                                @ZonaID,
                                @RegionID,
                                @ConsultoraID
                            );


                            SET @ChrCampaniaIngreso = CONVERT(VARCHAR(6), @CampaniaIngreso);
                            SET @ChrCampaniaUltima = CONVERT(VARCHAR(6), @CampaniaUltima);


                            SELECT
                                @Orden = Orden
                            FROM #TemporalCampanaEstado
                            WHERE Codigo = @ChrCampaniaIngreso;


                            SELECT
                                @PedidoFacturado = ISNULL(Orden - @Orden, -1) + 1,
                                @NumeroCampania = ISNULL(Orden - @Orden, -1) + 2
                            FROM #TemporalCampanaEstado
                            WHERE Codigo = @ChrCampaniaUltima;


                            SELECT TOP 1
                                C.ConsultoraID AS consultoraID,
                                C.Codigo AS codigo,
                                E.Descripcion AS estadoConsultora,
                                CONVERT(VARCHAR(6), @CampaniaIngreso) AS campanaIngreso,
                                C.MontoMinimoPedido AS montoMinimo,
                                S.Descripcion AS segmento,
                                C.UltimaCampanaFacturada AS ultimaCampanaFacturada,
                                C.MontoMaximoPedido AS montoMaximoPedido,

                                CASE C.AutorizaPedido
                                    WHEN '1' THEN 'SI'
                                    WHEN 'S' THEN 'SI'
                                    ELSE 'NO'
                                END AS autorizaPasarPedido,

                                C.MontoUltimoPedido AS montoUltimoPedido,
                                C.MontoSaldoActual AS montoSaldoActual,
                                @CampaniaID AS campanaVigente,
                                @FechaFacturacion AS fechaFacturacion,
                                @PedidoFacturado AS pedidoFacturado,
                                @NumeroCampania AS numeroCampania

                            FROM ods.Consultora C WITH(NOLOCK)

                            LEFT JOIN ods.Segmento S WITH(NOLOCK)
                                ON S.SegmentoID = C.SegmentoID

                            LEFT JOIN ods.EstadoActividad E WITH(NOLOCK)
                                ON E.IdEstadoActividad = C.IdEstadoActividad

                            WHERE C.Codigo = @codigoConsultora2;


                            DROP TABLE #TemporalCampanaEstado;



                            ---------------------------------------------------------
                            -- ESTADO DE CUENTA
                            ---------------------------------------------------------
                            EXEC GetEstadoCuentaConsultora_SB2
                                @consultoraID;



                            ---------------------------------------------------------
                            -- DEUDA
                            ---------------------------------------------------------
                            DECLARE @Moneda VARCHAR(5);

                            DECLARE @Deuda TABLE
                            (
                                Monto DECIMAL(18,2)
                            );


                            SELECT TOP 1
                                @Moneda = Simbolo
                            FROM ODS.Pais WITH(NOLOCK);


                            INSERT INTO @Deuda
                            EXEC GetDeudaActualConsultora @consultoraID;


                            SELECT
                                CONCAT(
                                    @Moneda,
                                    ' ',
                                    CAST(Monto AS VARCHAR(20))
                                ) AS DeudaActual
                            FROM @Deuda;



                            ---------------------------------------------------------
                            -- PEDIDOS FACTURADOS
                            ---------------------------------------------------------
                            SELECT
                                P.PedidoID,

                                LEFT(CA.Codigo, 4)
                                    + '-C'
                                    + RIGHT(CA.Codigo, 2) AS Campania,

                                ISNULL(P.Origen, '') AS Origen,

                                SUM(PD.Cantidad) AS CantidadProducto,

                                CONVERT(
                                    VARCHAR(19),
                                    ISNULL(P.FechaFacturado, '19000101'),
                                    120
                                ) AS FechaFacturado,

                                CONCAT(
                                    @Moneda,
                                    ' ',
                                    CAST(P.MontoFacturado - ISNULL(P.Flete, 0) AS VARCHAR(20))
                                ) AS ImporteTotal,

                                CONCAT(
                                    @Moneda,
                                    ' ',
                                    CAST(ISNULL(P.Flete, 0) AS VARCHAR(20))
                                ) AS Flete,

                                CONCAT(
                                    @Moneda,
                                    ' ',
                                    CAST(P.MontoFacturado AS VARCHAR(20))
                                ) AS ImporteFacturado

                            FROM ods.Pedido P WITH(NOLOCK)

                            INNER JOIN ods.PedidoDetalle PD WITH(NOLOCK)
                                ON PD.PedidoID = P.PedidoID

                            INNER JOIN ods.Campania CA WITH(NOLOCK)
                                ON CA.CampaniaID = P.CampaniaID

                            WHERE P.ConsultoraID = @consultoraID

                            GROUP BY
                                P.PedidoID,
                                CA.Codigo,
                                P.Origen,
                                P.FechaFacturado,
                                P.MontoFacturado,
                                P.Flete

                            ORDER BY
                                CA.Codigo;


                        END
                    """
                    try:
                        cursor.execute(create_sp_sql)
                        connection.commit()
                        print("[InfoConsultansController] SP [GetConsultoraDatoSAC_V2] creado exitosamente.")
                    except Exception as ex:
                        print(f"[InfoConsultansController] Error al crear SP: {ex}")

                # 2. Ejecutar el SP con los parámetros calculados
                sp_exec_query = "EXEC [dbo].[GetConsultoraDatoSAC_V2] @paisID = ?, @codigoConsultora = ?"
                cursor.execute(sp_exec_query, (id_pais, codigo_consultora))

                # Helper local para dar formato uniforme de 2 decimales a cualquier monto monetario
                def format_money(val) -> str:
                    if val is None:
                        return f"{moneda} 0.00"
                    # Si es una cadena, limpiar símbolos existentes para volver a formatear limpiamente
                    if isinstance(val, str):
                        cleaned = val.replace(moneda, "").replace(",", "").strip()
                        try:
                            val = float(cleaned)
                        except ValueError:
                            # Si no se puede parsear como float, retornar como está
                            return val
                    try:
                        num = float(val)
                        return f"{moneda} {num:.2f}"
                    except (ValueError, TypeError):
                        return str(val)

                # Helper local para avanzar el cursor de forma segura al siguiente result set con datos reales
                def advance_to_next_query_set():
                    while True:
                        try:
                            if not cursor.nextset():
                                return False
                        except Exception as ex:
                            print(f"[InfoConsultansController] Error en cursor.nextset() al avanzar: {ex}")
                            raise ex
                        try:
                            if cursor.description is not None:
                                return True
                        except Exception:
                            pass

                # 3. Extraer y mapear el Primer Result Set: Datos Generales
                if cursor.description is None:
                    # Si es None inicialmente, avanzamos al primer conjunto que contenga filas
                    has_more = True
                    while cursor.description is None and has_more:
                        try:
                            has_more = cursor.nextset()
                        except Exception as ex:
                            print(f"[InfoConsultansController] Error en cursor.nextset() al buscar primer result set: {ex}")
                            raise ex

                if cursor.description is None:
                    raise ValueError("El procedimiento no retornó ningún conjunto de resultados de consulta (query) válido.")

                row_general = cursor.fetchone()
                if not row_general:
                    raise ValueError("Consultora no encontrada en la base de datos.")

                header_data = {
                    "NombreCompleto": row_general[7].strip() if row_general[7] else "",
                    "CodigoUsuario": row_general[2].strip() if row_general[2] else "",
                    "ConsultoraID": str(row_general[0]) if row_general[0] is not None else "",
                    "Region": row_general[4].strip() if row_general[4] else "",
                    "Zona": row_general[6].strip() if row_general[6] else "",
                    "Seccion": row_general[5].strip() if row_general[5] else ""
                }

                # Combinar teléfonos de forma inteligente para la UI
                t1 = row_general[11].strip() if row_general[11] else ""
                t2 = row_general[12].strip() if row_general[12] else ""
                telefono_str = t2 if t2 and not t1 else (f"{t1} / {t2}" if t1 and t2 else (t1 if t1 else "-"))

                datos_data = {
                    "DireccionDomicilio": row_general[13].strip() if row_general[13] else "-",
                    "DireccionEntrega": row_general[14].strip() if row_general[14] else "-",
                    "CorreoElectronico": row_general[10].strip() if row_general[10] else "-",
                    "Num. Documento": row_general[3].strip() if row_general[3] else "-",
                    "FechaNacimiento": row_general[8].strip() if row_general[8] else "-",
                    "ComproOfertaWeb": row_general[16].strip() if row_general[16] else "-",
                    "CorreoValidado": row_general[15].strip() if row_general[15] else "-",
                    "Telefono": telefono_str,
                    "EstadoCivil": row_general[9].strip() if row_general[9] else "-",
                    "EnvioCatalogos": row_general[17].strip() if row_general[17] else "-"
                }

                # 4. Extraer y mapear el Segundo Result Set: Estado Consultora
                estado_data = {}
                if advance_to_next_query_set():
                    row_estado = cursor.fetchone()
                    if row_estado:
                        estado_data = {
                            "EstadoConsultora": str(row_estado[2]).strip() if len(row_estado) > 2 and row_estado[2] is not None else "-",
                            "Segmento": str(row_estado[5]).strip() if len(row_estado) > 5 and row_estado[5] is not None else "-",
                            "PedidoAutorizado": str(row_estado[8]).strip() if len(row_estado) > 8 and row_estado[8] is not None else "-",
                            "CampaniaIngreso": str(row_estado[3]).strip() if len(row_estado) > 3 and row_estado[3] is not None else "-",
                            "MontoMaximo": format_money(row_estado[7]) if len(row_estado) > 7 else f"{moneda} 0.00",
                            "MontoMinimo": format_money(row_estado[4]) if len(row_estado) > 4 else f"{moneda} 0.00",
                            "UltimaCampaniaFacturada": str(row_estado[6]).strip() if len(row_estado) > 6 and row_estado[6] is not None else "-",
                            "MontoUltimaCampania": format_money(row_estado[9]) if len(row_estado) > 9 else f"{moneda} 0.00",
                            "SaldoActual": format_money(row_estado[10]) if len(row_estado) > 10 else f"{moneda} 0.00"
                        }

                if not estado_data:
                    estado_data = {
                        "EstadoConsultora": "-",
                        "Segmento": "-",
                        "PedidoAutorizado": "-",
                        "CampaniaIngreso": "-",
                        "MontoMaximo": "-",
                        "MontoMinimo": "-",
                        "UltimaCampaniaFacturada": "-",
                        "MontoUltimaCampania": "-",
                        "SaldoActual": "-"
                    }

                # 5. Extraer y mapear el Tercer Result Set: Estado Cuenta
                rows_cta = []
                if advance_to_next_query_set():
                    raw_cta = cursor.fetchall()
                    
                    # Ordenar de más reciente a más antiguo basándose en FechaRegistro (índice 0)
                    def get_sort_key(r):
                        v = r[0]
                        if v is None:
                            return ""
                        if isinstance(v, str):
                            return v
                        if hasattr(v, "isoformat"):
                            return v.isoformat()
                        return str(v)
                        
                    raw_cta = sorted(raw_cta, key=get_sort_key, reverse=True)

                    for row in raw_cta:
                        # 0: FechaRegistro, 1: DescripcionOperacion, 2: MontoOperacion, 3: Cargo, 4: Abono, 5: Orden
                        val = row[0]
                        if hasattr(val, "strftime"):
                            fecha_str = val.strftime("%d/%m/%Y")
                        elif isinstance(val, str) and len(val) >= 10:
                            try:
                                parts = val.split()[0].split("-")
                                if len(parts) == 3:
                                    fecha_str = f"{parts[2]}/{parts[1]}/{parts[0]}"
                                else:
                                    fecha_str = val
                            except Exception:
                                fecha_str = val
                        else:
                            fecha_str = str(val or "-")

                        # Redondear y formatear cargos/abonos a 2 decimales para pulcritud visual
                        cargo_val = format_money(row[3])
                        abono_val = format_money(row[4])
                        
                        rows_cta.append((
                            fecha_str,
                            str(row[1]).strip() if row[1] else "-",
                            cargo_val,
                            abono_val
                        ))

                if not rows_cta:
                    rows_cta = []

                # 6. Extraer y mapear el Cuarto Result Set: Deuda
                total_pagar = f"{moneda} 0.00"
                if advance_to_next_query_set():
                    row_deuda = cursor.fetchone()
                    if row_deuda and row_deuda[0] is not None:
                        total_pagar = format_money(row_deuda[0])

                # 7. Extraer y mapear el Quinto Result Set: Pedidos Facturados
                rows_pedidos = []
                if advance_to_next_query_set():
                    rows_pedidos = [tuple(row) for row in cursor.fetchall()]

                from utils.cuvDictionaries import CUVDictionaries
                dicts = CUVDictionaries()
                formatted_pedidos = []
                for row in rows_pedidos:
                    origen_code = str(row[2]).strip().upper()
                    origen_desc = dicts.origenepPedido.get(origen_code, origen_code)
                    
                    val = row[4]
                    if hasattr(val, "strftime"):
                        fech_fact_str = val.strftime("%d/%m/%Y")
                    elif isinstance(val, str) and len(val) >= 10:
                        try:
                            parts = val.split()[0].split("-")
                            if len(parts) == 3:
                                fech_fact_str = f"{parts[2]}/{parts[1]}/{parts[0]}"
                            else:
                                fech_fact_str = val
                        except Exception:
                            fech_fact_str = val
                    else:
                        fech_fact_str = str(val or "-")

                    formatted_row = (
                        row[1], # Campania
                        origen_desc, # Origen Pedido
                        row[3], # CantidadProducto
                        fech_fact_str, # FechaFacturado
                        format_money(row[5]), # ImporteTotal
                        format_money(row[6]), # Flete
                        format_money(row[7])  # ImporteFacturado
                    )
                    formatted_pedidos.append(formatted_row)

                if not formatted_pedidos:
                    formatted_pedidos = []

                # Consultar las últimas 50 campañas
                campanias_pedidos = []
                try:
                    cursor.execute("""
                        SELECT TOP 50 Codigo
                        FROM ODS.CAMPANIA WITH(NOLOCK)
                        WHERE Activo = 1
                        AND Anio >= YEAR(GETDATE()) - 1
                        ORDER BY Codigo DESC;
                    """)
                    for row in cursor.fetchall():
                        campanias_pedidos.append({"campana": row[0]})
                except Exception as e:
                    print(f"[InfoConsultansController] Error al obtener campañas: {e}")

                campanias_api = self.get_campaigns_api(codigo_consultora)
                return {
                    "header": header_data,
                    "datos": datos_data,
                    "estado": estado_data,
                    "estado_cuenta": {
                        "rows": rows_cta,
                        "total_pagar": total_pagar
                    },
                    "pedido_facturado": formatted_pedidos,
                    "campanias_api": campanias_api,
                    "campanias_pedidos": campanias_pedidos,
                    "is_mock": False
                }

        except Exception as e:
            print(f"[InfoConsultansController] Error en búsqueda real de consultora: {e}")
            return None

    def get_campaigns_api(self, codigo_consultora: str) -> list:
        """
        Llama al endpoint LIS_Campana para obtener campañas y números de pedido.
        """
        import requests
        url = Config.PAQ_LINK + "LIS_Campana"
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        data = {
            "Pais": "PE",
            "Tipo": "1",
            "CodigoConsultora": codigo_consultora
        }
        try:
            response = requests.post(url, json=data, timeout=8)
            if response.status_code == 200:
                res_json = response.json()
                result = res_json.get("LIS_CampanaResult", {})
                lista = result.get("lista")
                if lista is not None:
                    return lista
        except Exception as e:
            print(f"[InfoConsultansController] Error en get_campaigns_api: {e}")
        return []

    def get_pdf_url_api(self, codigo_consultora: str, campana: str, numero_pedido: str) -> dict:
        """
        Llama al endpoint GET_URL para obtener la fecha de facturación y URL del paquete documentario.
        """
        import requests
        url = Config.PAQ_LINK + "GET_URL"
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        data = {
            "Pais": "PE",
            "Tipo": "1",
            "CodigoConsultora": codigo_consultora,
            "Campana": campana,
            "NumeroPedido": numero_pedido
        }
        try:
            response = requests.post(url, json=data, timeout=8)
            if response.status_code == 200:
                res_json = response.json()
                result = res_json.get("GET_URLResult", {})
                objeto = result.get("objeto")
                if objeto and len(objeto) > 0:
                    return objeto[0]
        except Exception as e:
            print(f"[InfoConsultansController] Error en get_pdf_url_api: {e}")
        return {"fechaFacturacion": "-", "url": ""}

    def get_pedido_web_data(self, database: str, consultora_id: str, campana: str) -> dict:
        """
        Obtiene toda la información de PedidoWeb, Detalles, Descompuesto, Sets y SetDetalles
        para una consultora y campaña dadas.
        """
        data = {
            "pedido_web": [],
            "pedido_web_detalle": [],
            "pedido_web_detalle_desc": [],
            "pedido_web_set": [],
            "pedido_web_set_detalle": []
        }
        if not database or not consultora_id or not campana:
            return data

        try:
            with DatabaseConnection(self.server, self.port, database, self.username, self.password) as connection:
                cursor = connection.cursor()

                # 1. Consultar PedidoWeb (Incluyendo OpcionFechaFacturar y ReservationSystem)
                cursor.execute("""
                    SELECT OpcionFechaFacturar, ReservationSystem, PedidoID, CampaniaID, FechaRegistro, FechaReserva, EstadoPedido, MontoTotalProl, Bloqueado, indicadorenviado, GPRSB, ValidacionAbierta
                    FROM dbo.PedidoWeb WITH(NOLOCK)
                    WHERE ConsultoraID = ? AND CampaniaID = ?
                """, (consultora_id, campana))
                
                for row in cursor.fetchall():
                    # Formatear fecha registro
                    fecha_reg_str = row[4].strftime("%d/%m/%Y %H:%M:%S") if hasattr(row[4], "strftime") else str(row[4] or "-")
                    fecha_res_str = row[5].strftime("%d/%m/%Y %H:%M:%S") if hasattr(row[5], "strftime") else str(row[5] or "-")
                    data["pedido_web"].append((
                        "SI" if row[0] == 1 else ("NO" if row[0] == 0 else "-"),  # OpcionFechaFacturar
                        str(row[1] or "-"),                                         # ReservationSystem
                        str(row[2]),                                                # PedidoID
                        str(row[3]),                                                # CampaniaID
                        fecha_reg_str,
                        fecha_res_str,
                        str(row[6]),                                                # EstadoPedido
                        f"{row[7]:.2f}" if row[7] is not None else "0.00",          # MontoTotalProl
                        "SI" if row[8] == 1 else "NO",                              # Bloqueado
                        "SI" if row[9] == 1 else "NO",                              # indicadorenviado
                        "SI" if row[10] == 1 else "NO",                             # GPRSB
                        "SI" if row[10] == 1 else "NO",                             # ValidacionAbierta
                    ))

                # 2. Consultar PedidoWebDetalle (Ordenado por CUV, incluyendo CANTIDAD, CUV, FECHACREACION al inicio)
                cursor.execute("""
                    SELECT Cantidad, CUV, FechaCreacion, PedidoID, PedidoDetalleID, PrecioUnidad, ImporteTotal, OfertaWeb, TipoPedido, EsSugerido
                    FROM dbo.PedidoWebDetalle WITH(NOLOCK)
                    WHERE ConsultoraID = ? AND CampaniaID = ?
                    ORDER BY CUV
                """, (consultora_id, campana))
                
                for row in cursor.fetchall():
                    fecha_creacion_str = row[2].strftime("%d/%m/%Y %H:%M:%S") if hasattr(row[2], "strftime") else str(row[2] or "-")
                    data["pedido_web_detalle"].append(( 
                        str(row[0]),         # Cantidad
                        str(row[1]),         # CUV
                        fecha_creacion_str,  # FechaCreacion
                        str(row[3]),         # PedidoID
                        str(row[4]),         # PedidoDetalleID
                        f"{row[5]:.2f}" if row[5] is not None else "0.00",
                        f"{row[6]:.2f}" if row[6] is not None else "0.00",
                        "SI" if row[7] == 1 else "NO",
                        str(row[8] or "-"),  # TipoPedido
                        "SI" if row[9] == 1 else "NO"
                    ))

                # 3. Consultar PedidoWebDetalleDescompuesto (Ordenado por Cuv)
                cursor.execute("""
                    SELECT PedidoID, Cuv, CodigoSap, NombreSap, CantidadSolicitada, Precio, SubTotal, Ganancia, NombreEstrategia
                    FROM dbo.PedidoWebDetalleDescompuesto WITH(NOLOCK)
                    WHERE PedidoID IN (
                        SELECT PedidoID FROM dbo.PedidoWeb WITH(NOLOCK)
                        WHERE ConsultoraID = ? AND CampaniaID = ?
                    ) AND CampaniaID = ?
                    ORDER BY Cuv
                """, (consultora_id, campana, campana))
                
                for row in cursor.fetchall():
                    data["pedido_web_detalle_desc"].append((
                        str(row[0]),  # PedidoID
                        str(row[1]),  # Cuv
                        str(row[2] or "-"),  # CodigoSap
                        str(row[3] or "-"),  # NombreSap
                        str(row[4] or "0"),  # CantidadSolicitada
                        f"{row[5]:.2f}" if row[5] is not None else "0.00",
                        f"{row[6]:.2f}" if row[6] is not None else "0.00",
                        f"{row[7]:.2f}" if row[7] is not None else "0.00",
                        str(row[8] or "-")  # NombreEstrategia
                    ))

                # 4. Consultar PedidoWebSet (Incluyendo CANTIDAD, CUVSET al inicio)
                cursor.execute("""
                    SELECT Cantidad, CuvSet, PedidoID, SetID, PrecioUnidad, ImporteTotal, Campania
                    FROM dbo.PedidoWebSet WITH(NOLOCK)
                    WHERE ConsultoraID = ? AND Campania = ?
                """, (consultora_id, campana))
                
                for row in cursor.fetchall():
                    data["pedido_web_set"].append((
                        str(row[0]),         # Cantidad
                        str(row[1]),         # CuvSet
                        str(row[2]),         # PedidoID
                        str(row[3]),         # SetID
                        f"{row[4]:.2f}" if row[4] is not None else "0.00",
                        f"{row[5]:.2f}" if row[5] is not None else "0.00",
                        str(row[6] or "-")   # Campania
                    ))

                # 5. Consultar PedidoWebSetDetalle (Incluyendo CANTIDAD, CUVPRODUCTO al inicio)
                cursor.execute("""
                    SELECT Cantidad, CuvProducto, SetID, SetDetalleID, FactorRepeticion, PrecioUnidad, Grupo
                    FROM dbo.PedidoWebSetDetalle WITH(NOLOCK)
                    WHERE SetID IN (
                        SELECT SetID FROM dbo.PedidoWebSet WITH(NOLOCK)
                        WHERE ConsultoraID = ? AND Campania = ?
                    )
                """, (consultora_id, campana))
                
                for row in cursor.fetchall():
                    data["pedido_web_set_detalle"].append((
                        str(row[0]),         # Cantidad
                        str(row[1]),         # CuvProducto
                        str(row[2]),         # SetID
                        str(row[3]),         # SetDetalleID
                        str(row[4] or "0"),  # FactorRepeticion
                        f"{row[5]:.2f}" if row[5] is not None else "0.00",
                        str(row[6] or "-")   # Grupo
                    ))

        except Exception as e:
            print(f"[InfoConsultansController] Error en get_pedido_web_data: {e}")

        return data

    def delete_pedido_web(self, database: str, consultora_id: str, campana: str) -> bool:
        """
        Elimina el PedidoWeb y sus registros dependientes para la consultora y campaña dadas.
        """
        if not database or not consultora_id or not campana:
            return False
        try:
            with DatabaseConnection(self.server, self.port, database, self.username, self.password) as connection:
                cursor = connection.cursor()
                
                # Buscar el PedidoID
                cursor.execute("""
                    SELECT PedidoID FROM dbo.PedidoWeb WITH(NOLOCK)
                    WHERE ConsultoraID = ? AND CampaniaID = ?
                """, (consultora_id, campana))
                row = cursor.fetchone()
                if not row:
                    return False
                pedido_id = row[0]
                
                # Eliminar en orden de dependencias para evitar violaciones de clave foránea
                # 1. Detalle del SET
                cursor.execute("""
                    DELETE d
                    FROM dbo.PedidoWebSetDetalle d
                    INNER JOIN dbo.PedidoWebSet s ON s.SetID = d.SetID
                    WHERE s.PedidoID = ? AND s.Campania = ?
                """, (pedido_id, campana))
                
                # 2. Cabecera del SET
                cursor.execute("""
                    DELETE FROM dbo.PedidoWebSet
                    WHERE PedidoID = ? AND Campania = ?
                """, (pedido_id, campana))
                
                # 3. Detalle descompuesto
                cursor.execute("""
                    DELETE FROM dbo.PedidoWebDetalleDescompuesto
                    WHERE PedidoID = ? AND CampaniaID = ?
                """, (pedido_id, campana))
                
                # 4. Detalle de PedidoWeb
                cursor.execute("""
                    DELETE FROM dbo.PedidoWebDetalle
                    WHERE PedidoID = ? AND CampaniaID = ?
                """, (pedido_id, campana))
                
                # 5. Cabecera de PedidoWeb
                cursor.execute("""
                    DELETE FROM dbo.PedidoWeb
                    WHERE PedidoID = ?
                """, (pedido_id,))
                
                connection.commit()
                return True
        except Exception as e:
            print(f"[InfoConsultansController] Error al eliminar pedido web: {e}")
            return False
