from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class AdminPermisosController(BaseController):
    def __init__(self, server, username):
        super().__init__(server, username)

    def get_all_profiles_admin(self, database=None):
        db = database or self.database
        try:
            with DatabaseConnection(self.server, self.port, db, self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute(
                """
                    SELECT Permiso
                    FROM (
                        SELECT DISTINCT 
                            p.PermisoID,
                            CONCAT(p.PermisoID, ' - ', p.Descripcion) AS Permiso
                        FROM Permiso p
                        INNER JOIN Permiso h 
                            ON h.IdPadre = p.PermisoID
                        INNER JOIN Permiso n 
                            ON n.IdPadre = h.PermisoID
                        WHERE p.EsPrincipal <> 1
                    ) x
                    ORDER BY x.PermisoID ASC;
                """
                )
                return [row[0] for row in cursor.fetchall()]
        except DatabaseConnectionError as e: 
            print(f"Error de conexión: {str(e)}")
            return None
        except Exception as e:
            print(f"Error al obtener perfiles: {str(e)}")
            return None

    def get_all_permissions_admin(self, database=None, id_padre=None):
        db = database or self.database
        try:
            with DatabaseConnection(self.server, self.port, db, self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute(
                """
                    DECLARE @IdPadre INT = ?;

                    SELECT 
                        CONCAT(n.PermisoID, ' - ', n.Descripcion) AS Permiso
                    FROM Permiso p
                    INNER JOIN Permiso h ON h.IdPadre = p.PermisoID
                    INNER JOIN Permiso n ON n.IdPadre = h.PermisoID
                    WHERE p.PermisoID = @IdPadre
                    ORDER BY n.PermisoID ASC;
                """,
                id_padre
                )
                return [row[0] for row in cursor.fetchall()]
        except DatabaseConnectionError as e: 
            print(f"Error de conexión: {str(e)}")
            return None
        except Exception as e:
            print(f"Error al obtener permisos: {str(e)}")
            return None

    def admin_permission(self, database=None, id_usuario=None, id_permiso=None):
        db = database or self.database
        try:
            with DatabaseConnection(self.server, self.port, db, self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute(
                """
                    DECLARE @Usuario VARCHAR(50) = ?;
                    DECLARE @PermisoID INT = ?;
                    DECLARE @RolID INT;

                    SELECT @RolID = RolID FROM USUARIOROL WHERE CodigoUsuario = @Usuario;

                    IF @RolID IS NULL
                    BEGIN
                        SELECT 'El usuario no tiene rol asignado' AS Mensaje;
                    END
                    ELSE IF EXISTS (
                        SELECT 1 FROM RolPermiso WHERE RolID = @RolID AND PermisoID = @PermisoID
                    )
                    BEGIN 
                        UPDATE RolPermiso
                        SET Activo = 1, Mostrar = 1
                        WHERE RolID = @RolID  AND PermisoID = @PermisoID;

                        SELECT 'Permiso activado' AS Mensaje;
                    END
                    ELSE
                    BEGIN
                        INSERT INTO RolPermiso (RolID, PermisoID, Activo, Mostrar)
                        VALUES (@RolID, @PermisoID, 1, 1);
                        SELECT 'Permiso agregado' AS Mensaje;
                    END;
                """,
                id_usuario, id_permiso
                )
                row = None
                while True:
                    try:
                        row = cursor.fetchone()
                        if row:
                            break
                    except Exception:
                        pass
                    if not cursor.nextset():
                        break
                message = row[0] if row else "Operación completada"
                connection.commit()
                sin_rol = "no tiene rol" in message.lower() 
                return (not sin_rol, message)
        except DatabaseConnectionError as e: 
            print(f"Error de conexión: {str(e)}")
            return (False, f"Error de conexión: {str(e)}")
        except Exception as e:
            print(f"Error al actualizar permiso: {str(e)}")
            return (False, f"Error: {str(e)}")
