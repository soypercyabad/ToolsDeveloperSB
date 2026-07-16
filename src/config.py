import os
from dotenv import load_dotenv, get_key
from utils.path import PathHelper

env_path = PathHelper.resource_path(".env")  # Ruta corregida
load_dotenv(env_path, override=True)

class Config:
    PAQ_LINK= os.getenv("PAQ_LINK")
    ENTORNO= os.getenv("ENTORNO")
    DB_DRIVER = os.getenv("DB_DRIVER")
    GH_TOKEN = os.getenv("GH_TOKEN")
    SECRET_KEY = os.getenv("SECRET_KEY")
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    ADMIN_PWD = os.getenv("ADMIN_PWD") # Contraseña por defecto si no está en el .env
    SERVERS = None # Se poblará dinámicamente

# Inicializar y poblar servidores dinámicos de forma automática
from utils.config_manager import ConfigManager
_config_manager = ConfigManager()
Config.SERVERS = _config_manager.get_servers()

