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
        (rs.destination_database_name LIKE 'Belcorp%' AND rs.destination_database_name NOT LIKE '%[_]%')
        OR rs.destination_database_name LIKE 'Belcorp%[_]TS'
        OR rs.destination_database_name LIKE 'Belcorp%[_]PPR'
        OR rs.destination_database_name LIKE 'Belcorp%[_]PPRFIX'
        OR (rs.destination_database_name LIKE 'ODS[_]%' AND LEN(rs.destination_database_name) = 6)
        OR rs.destination_database_name LIKE 'ODS%[_]TS'
        OR rs.destination_database_name LIKE 'ODS%[_]PPR'
        OR rs.destination_database_name LIKE 'ODS%[_]PPRFIX'
        OR rs.destination_database_name LIKE 'GEOBELCORP%'
        OR rs.destination_database_name LIKE 'SOPORTECONSULTORAS%'
        OR rs.destination_database_name LIKE 'APPCATALOGO%'
        OR (rs.destination_database_name LIKE 'PROL%' AND rs.destination_database_name NOT LIKE '%[_]%')
        OR rs.destination_database_name LIKE 'PROL%[_]TS'
        OR rs.destination_database_name LIKE 'PROL%[_]QAS'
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
        WHEN destination_database_name LIKE 'Belcorp%' AND destination_database_name NOT LIKE '%[_]%' THEN 1
        WHEN destination_database_name LIKE 'Belcorp%[_]TS' THEN 2
        WHEN destination_database_name LIKE 'Belcorp%[_]PPR' THEN 3
        WHEN destination_database_name LIKE 'Belcorp%[_]PPRFIX' THEN 4
        WHEN destination_database_name LIKE 'ODS[_]%' AND LEN(destination_database_name) = 6 THEN 5
        WHEN destination_database_name LIKE 'ODS%[_]TS' THEN 6
        WHEN destination_database_name LIKE 'ODS%[_]PPR' THEN 7
        WHEN destination_database_name LIKE 'ODS%[_]PPRFIX' THEN 8
        WHEN destination_database_name LIKE 'GEOBELCORP%' THEN 9
        WHEN destination_database_name LIKE 'SOPORTECONSULTORAS%' THEN 10
        WHEN destination_database_name LIKE 'APPCATALOGO%' THEN 11
        WHEN destination_database_name LIKE 'PROL%' AND destination_database_name NOT LIKE '%[_]%' THEN 12
        WHEN destination_database_name LIKE 'PROL%[_]TS' THEN 13
        WHEN destination_database_name LIKE 'PROL%[_]QAS' THEN 14
    END,
    restore_date DESC;