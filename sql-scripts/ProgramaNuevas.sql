DECLARE @Campania INT = ?,
        @ConsecutivoNueva INT = ?,
        @CantConsultoras INT 
SELECT TOP (@CantConsultoras) 
    U.CodigoUsuario, 
    C.Codigo, 
    ICPN.CodigoNivel, 
    CPN.Participa, 
    CPN.MontoVentaExigido, 
    CPN.Campania,
    C.ConsecutivoNueva,
    CPN.CodigoPrograma
FROM ods.Consultora C
INNER JOIN ods.ConsultorasProgramaNuevas CPN ON CPN.CodigoConsultora = C.Codigo 
INNER JOIN IncentivosConsultoraProgramaNuevas ICPN ON ICPN.CodigoConsultora = C.Codigo 
INNER JOIN Usuario U ON U.CodigoConsultora = C.Codigo
WHERE C.ConsecutivoNueva = @ConsecutivoNueva
AND ICPN.CodigoCampania = @Campania
AND CPN.Campania = @Campania
AND CPN.Participa = 1
AND ICPN.CodigoNivel = RIGHT('0' + CAST(@ConsecutivoNueva + 1 AS VARCHAR(2)), 2)
AND C.AutorizaPedido = 1
ORDER BY NEWID()