import socket
import pyodbc
from config import Config


class DatabaseConnectionError(Exception):
    """Custom exception for database connection errors."""
    pass


class DatabaseConnection:
    """Context manager for database connections."""
    
    def __init__(self, server, port, database, username, password):
        self.server = server
        self.port = port
        self.database = database
        self.username = username
        self.password = password
        self.connection = None
    
    def __enter__(self):
        conn_str = (
            f"DRIVER={Config.DB_DRIVER};"
            f"SERVER={self.server};"
            f"PORT={self.port};"
            f"DATABASE={self.database};"
            f"UID={self.username};"
            f"PWD={self.password}"
        )
        try:
            self.connection = pyodbc.connect(conn_str, timeout=15)
            return self.connection
        except pyodbc.Error as e:
            raise DatabaseConnectionError(f"Error al conectar con la base de datos: {str(e)}")
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.connection:
            self.connection.close()
        return False  # Don't suppress exceptions


class DatabaseModel:
    @staticmethod
    def is_server_reachable(server, port, timeout=4):
        """
        Verifica si el servidor es alcanzable por red (TCP socket probe).
        Intenta abrir una conexión TCP al server:port.
        Si no responde en 'timeout' segundos, retorna False.
        
        Esto detecta rápidamente si la VPN está desconectada,
        en lugar de esperar los 15s del timeout de pyodbc.
        """
        try:
            sock = socket.create_connection((server, int(port)), timeout=timeout)
            sock.close()
            return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            return False

    @staticmethod
    def connect(server, port, database, username, password):
        """Legacy method for backward compatibility."""
        conn_str = (
            f"DRIVER={Config.DB_DRIVER};"
            f"SERVER={server};"
            f"PORT={port};"
            f"DATABASE={database};"
            f"UID={username};"
            f"PWD={password}"
        )
        try:
            return pyodbc.connect(conn_str, timeout=15)
        except pyodbc.Error as e:
            raise DatabaseConnectionError(f"Error al conectar con la base de datos: {str(e)}")