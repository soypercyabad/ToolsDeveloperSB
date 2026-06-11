from controllers.BaseController import BaseController
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError


class CloneUserController(BaseController):
    def __init__(self, server, username):
        super().__init__(server, username)

    def get_all_roles(self, database=None):
        db = database or self.database
        try:
            with DatabaseConnection(self.server, self.port, db, self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute("SELECT CONCAT(RolID, ' - ', Descripcion) AS Rol FROM ROL WHERE Activo = 1;")
                return [row[0] for row in cursor.fetchall()]
        except DatabaseConnectionError as e: 
            print(f"Error de conexión: {str(e)}")
            return None
        except Exception as e:
            print(f"Error al obtener roles: {str(e)}")
            return None

    def clone_user(self, database, rol, usuario):
        try:
            with DatabaseConnection(self.server, self.port, database, self.username, self.password) as connection:
                cursor = connection.cursor()
                print(f"Base de datos: {database}, Rol: {rol}, Usuario: {usuario}")
                
                query = """
                DECLARE @NewUser VARCHAR (50) = ?;
                DECLARE @UseBase VARCHAR (50);
                DECLARE @RolTexto VARCHAR(100) = ?;
                DECLARE @Rol INT;

                SET @Rol = CAST(LEFT(@RolTexto, CHARINDEX(' - ', @RolTexto) - 1) AS INT);
                
                SELECT TOP 1 @UseBase = CodigoUsuario
                FROM USUARIOROL
                WHERE RolID = @Rol
                AND Activo = 1;

                IF @UseBase IS NULL
                BEGIN
                    RAISERROR('No se encontró un usuario base activo para el rol indicado.', 16, 1);
                    RETURN;
                END;

                DELETE FROM UsuarioRol
                WHERE CodigoUsuario = @NewUser;

                DELETE FROM Usuario
                WHERE CodigoConsultora = @NewUser;

                EXEC [usp_CloneUser] @UseBase, @NewUser;
                """

                cursor.execute(query, usuario, rol)
                connection.commit()
                print(f"Usuario {usuario} clonado exitosamente en la base de datos {database}")
                return True, "Operación completada exitosamente"
                
        except DatabaseConnectionError as e:
            print(f"Error de conexión: {str(e)}")
            return False, f"Error de conexión: {str(e)}"
        except Exception as e:
            print(f"Error al clonar usuario: {str(e)}")
            return False, f"Error: {str(e)}"
