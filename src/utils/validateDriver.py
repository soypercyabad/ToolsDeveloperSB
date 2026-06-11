"""
Utilidad para validar la presencia del driver ODBC requerido.
"""
import pyodbc


class DriverValidator:
    """Validador de drivers ODBC."""
    
    REQUIRED_DRIVER = "ODBC Driver 17 for SQL Server"
    DOWNLOAD_URL = "https://go.microsoft.com/fwlink/?linkid=2249004"
    
    @staticmethod
    def check_odbc_driver():
        """
        Verifica si el driver ODBC Driver 17 for SQL Server está instalado.
        
        Returns:
            bool: True si el driver está disponible, False en caso contrario.
        """
        try:
            available_drivers = pyodbc.drivers()
            return DriverValidator.REQUIRED_DRIVER in available_drivers
        except Exception as e:
            print(f"Error al verificar drivers ODBC: {e}")
            return False
    
    @staticmethod
    def get_available_drivers():
        """
        Obtiene la lista de drivers ODBC disponibles en el sistema.
        
        Returns:
            list: Lista de nombres de drivers disponibles.
        """
        try:
            return pyodbc.drivers()
        except Exception as e:
            print(f"Error al obtener drivers ODBC: {e}")
            return []
