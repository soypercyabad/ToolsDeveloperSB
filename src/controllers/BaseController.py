import re
from config import Config
from models.DatabaseModel import DatabaseConnection, DatabaseConnectionError
from utils.helpers import Helpers


class BaseController:
    _database_cache = {}  # Cache de bases de datos por servidor
    
    def __init__(self, server, username):
        self.server = server
        self.username = username
        self.password = Helpers.get_password(server)
        self.port = Helpers.get_port(server)
        # Ya no conectamos aquí - usamos context manager cuando sea necesario

    def get_all_databases(self):
        """Obtiene todas las bases de datos del servidor con caché."""
        # Verificar caché
        cache_key = f"{self.server}:{self.username}"
        if cache_key in BaseController._database_cache:
            return BaseController._database_cache[cache_key]
        
        try:
            with DatabaseConnection(self.server, self.port, 'master', self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute("SELECT name FROM sys.databases")
                databases = cursor.fetchall()
                
                # Obtener la configuración dinámica del servidor
                server_config = Helpers.get_server_config(self.server)
                allowed_suffixes = []
                if server_config:
                    # Incluir sufijos ODS configurados
                    for suf in server_config.get("ods_suffixes", []):
                        if suf not in allowed_suffixes:
                            allowed_suffixes.append(suf)
                    # Incluir ambientes secundarios (índice 1 en adelante)
                    envs = server_config.get("environments", [])
                    for i in range(1, len(envs)):
                        suf = f"_{envs[i]}"
                        if suf not in allowed_suffixes:
                            allowed_suffixes.append(suf)
                
                # Construir el sufijo Regex
                if allowed_suffixes:
                    safe_suffixes = [re.escape(s) for s in allowed_suffixes]
                    suf_regex = r'(' + '|'.join(safe_suffixes) + r')?$'
                else:
                    suf_regex = r'$'

                serverProl = Helpers.get_server("PROL")

                patterns = {
                    serverProl: re.compile(r'^PROL[A-Z]+' + suf_regex),
                    "default": re.compile(r'^Belcorp[A-Z][a-zA-Z]+' + suf_regex)
                }

                pattern = patterns.get(self.server, patterns["default"])
                filtered_databases = [db.name for db in databases if pattern.match(db.name)]
                
                # Guardar en caché
                BaseController._database_cache[cache_key] = filtered_databases
                
                return filtered_databases
                
        except DatabaseConnectionError as e:
            print(f"Error de conexión al obtener bases de datos: {str(e)}")
            return []
        except Exception as e:
            print(f"Error al obtener bases de datos: {str(e)}")
            return []
    
    def get_ods_databases(self):
        """Obtiene todas las bases de datos ODS del servidor con caché (excepto PROL)."""
        serverProl = Helpers.get_server("PROL")
        
        # No retornar ODS para servidor PROL
        if self.server == serverProl:
            return []
        
        # Verificar caché
        cache_key = f"{self.server}:{self.username}:ods"
        if cache_key in BaseController._database_cache:
            return BaseController._database_cache[cache_key]
        
        try:
            with DatabaseConnection(self.server, self.port, 'master', self.username, self.password) as connection:
                cursor = connection.cursor()
                cursor.execute("SELECT name FROM sys.databases")
                databases = cursor.fetchall()
                
                # Obtener la configuración dinámica del servidor
                server_config = Helpers.get_server_config(self.server)
                allowed_suffixes = []
                if server_config:
                    for suf in server_config.get("ods_suffixes", []):
                        if suf not in allowed_suffixes:
                            allowed_suffixes.append(suf)
                    envs = server_config.get("environments", [])
                    for i in range(1, len(envs)):
                        suf = f"_{envs[i]}"
                        if suf not in allowed_suffixes:
                            allowed_suffixes.append(suf)
                
                # Construir el sufijo Regex para ODS
                if allowed_suffixes:
                    safe_suffixes = [re.escape(s) for s in allowed_suffixes]
                    suf_regex = r'(' + '|'.join(safe_suffixes) + r')?$'
                else:
                    suf_regex = r'$'

                # Patrón para bases ODS: ODS_XX o ODS_XX_F#### con los sufijos permitidos
                pattern = re.compile(r'^ODS_[A-Z]{2}(_F\d+)?' + suf_regex)
                filtered_databases = [db.name for db in databases if pattern.match(db.name)]
                
                # Guardar en caché
                BaseController._database_cache[cache_key] = filtered_databases
                
                return filtered_databases
                
        except DatabaseConnectionError as e:
            print(f"Error de conexión al obtener bases de datos ODS: {str(e)}")
            return []
        except Exception as e:
            print(f"Error al obtener bases de datos ODS: {str(e)}")
            return []
    
    @classmethod
    def clear_cache(cls):
        """Limpia el caché de bases de datos."""
        cls._database_cache = {}