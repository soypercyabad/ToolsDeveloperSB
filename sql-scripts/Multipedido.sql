DECLARE @Campania INT = ?,
        @PrimerPedidoFacturado BIT = ?

-- Selecciona sólo los registros que cumplen con las condiciones antes de realizar uniones costosas
SELECT TOP 10 
        U.CodigoUsuario,
        C.Codigo,
        Z.codigo,
        CA.FechaAdelanto,
        CAST(CR.FechaInicioFacturacion AS DATE) AS FechaFacturacion,
        @PrimerPedidoFacturado AS PedidoFacturado
FROM USUARIO U 
INNER JOIN ods.Consultora C ON C.Codigo = U.CodigoConsultora
INNER JOIN ods.Region R ON R.RegionID = C.RegionID
INNER JOIN ods.Zona Z ON Z.RegionID = R.RegionID
INNER JOIN ods.CronogramaAdelantoPedido CA ON CA.CodigoRegion = R.Codigo
INNER JOIN ods.Cronograma CR ON CR.ZonaID = C.ZonaID
INNER JOIN ods.Campania CM ON CM.CampaniaID = CR.CampaniaID
LEFT JOIN PedidoWeb_Multi PWM ON PWM.Consultoraid = C.ConsultoraID 
                            AND PWM.CampaniaID = @Campania
                            AND @PrimerPedidoFacturado = 1
WHERE C.tipofacturacion IN ('OA', 'MB')
AND CA.Campania = @Campania
AND CM.Codigo = @Campania
AND C.AutorizaPedido = 1
-- Filtro adicional para reducir la cantidad de datos procesados
AND (
    @PrimerPedidoFacturado = 0 
    OR PWM.Consultoraid IS NOT NULL
)
ORDER BY NEWID()