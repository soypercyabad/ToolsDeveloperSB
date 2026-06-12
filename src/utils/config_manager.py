import os
import json
import base64
import requests
from pathlib import Path
from cryptography.fernet import Fernet
from config import Config

class ConfigManager:
    """
    Gestiona la lectura y escritura dinámica de la configuración de servidores.
    Flujo de lectura:
      1. Descarga desde GitHub (Online)
      2. Si falla, lee Cache Local (Offline)
      3. Si falla, usa Defaults (de Config.SERVERS original / .env)
    """

    # Repositorio (dueño/repo)
    REPO_OWNER = "soypercyabad"
    REPO_NAME = "ToolsDeveloperSB"
    FILE_PATH_GITHUB = "config/servers.bin"
    
    def __init__(self):
        self._SECRET_KEY = Config.SECRET_KEY.encode()
        self.fernet = Fernet(self._SECRET_KEY)
        self.app_data_dir = Path(os.getenv('APPDATA')) / "ToolsDeveloperSB"
        self.app_data_dir.mkdir(parents=True, exist_ok=True)
        self.local_cache_path = self.app_data_dir / "servers.bin"
        self._servers_cache = None

    def get_servers(self):
        """Devuelve el diccionario de servidores usando la cadena de fallbacks."""
        if self._servers_cache is not None:
            return self._servers_cache

        servers = self._fetch_from_github()
        if servers:
            self._write_local_cache(servers)
            self._servers_cache = servers
            return servers

        servers = self._read_local_cache()
        if servers:
            self._servers_cache = servers
            return servers

        # Fallback a la configuración empaquetada en el ejecutable (.exe)
        servers = self._read_bundled_config()
        if servers:
            self._servers_cache = servers
            return servers

        # Fallback a los defaults (el diccionario quemado en config.py)
        servers = self._get_env_defaults()
        self._servers_cache = servers
        return servers

    def _read_bundled_config(self):
        try:
            from utils.path import PathHelper
            bundled_path = Path(PathHelper.resource_path("config/servers.bin"))
            if bundled_path.exists():
                encrypted_bytes = bundled_path.read_bytes()
                return self._decrypt_data(encrypted_bytes)
        except Exception as e:
            print(f"[ConfigManager] Error leyendo configuración empaquetada: {e}")
        return None

    def save_servers(self, servers_dict):
        """Guarda la configuración en GitHub y en local."""
        self._servers_cache = servers_dict
        self._write_local_cache(servers_dict)
        success = self._push_to_github(servers_dict)
        return success

    # --- Métodos Privados ---

    def _encrypt_data(self, data_dict):
        json_data = json.dumps(data_dict).encode('utf-8')
        return self.fernet.encrypt(json_data)

    def _decrypt_data(self, encrypted_bytes):
        try:
            decrypted_data = self.fernet.decrypt(encrypted_bytes)
            return json.loads(decrypted_data.decode('utf-8'))
        except Exception as e:
            print(f"[ConfigManager] Error descifrando: {e}")
            return None

    def _fetch_from_github(self):
        """Descarga el archivo servers.bin desde GitHub usando la API REST."""
        token = Config.GH_TOKEN
        if not token:
            return None

        url = f"https://api.github.com/repos/{self.REPO_OWNER}/{self.REPO_NAME}/contents/{self.FILE_PATH_GITHUB}"
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3.raw"
        }
        try:
            response = requests.get(url, headers=headers, timeout=5)
            if response.status_code == 200:
                encrypted_bytes = response.content
                return self._decrypt_data(encrypted_bytes)
        except Exception as e:
            print(f"[ConfigManager] Error conectando a GitHub: {e}")
        return None

    def _push_to_github(self, servers_dict):
        """Sube o actualiza el archivo servers.bin en GitHub."""
        token = Config.GH_TOKEN
        if not token:
            print("[ConfigManager] No se pudo subir la configuración a GitHub: Token no disponible")
            return False

        url = f"https://api.github.com/repos/{self.REPO_OWNER}/{self.REPO_NAME}/contents/{self.FILE_PATH_GITHUB}"
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json"
        }

        # Primero obtenemos el SHA del archivo actual (si existe) para poder sobreescribirlo
        sha = None
        try:
            resp_get = requests.get(url, headers=headers, timeout=5)
            if resp_get.status_code == 200:
                sha = resp_get.json().get("sha")
            elif resp_get.status_code == 404:
                print("[ConfigManager] Archivo no encontrado en GitHub (será creado)")
        except Exception as e:
            print(f"[ConfigManager] Error obteniendo SHA: {e}")

        encrypted_bytes = self._encrypt_data(servers_dict)
        encoded_content = base64.b64encode(encrypted_bytes).decode('utf-8')

        data = {
            "message": "Update servers configuration [skip ci]",
            "content": encoded_content
        }
        if sha:
            data["sha"] = sha

        try:
            resp_put = requests.put(url, headers=headers, json=data, timeout=5)
            if resp_put.status_code in [200, 201]:
                print("[ConfigManager] Configuración sincronizada exitosamente con GitHub")
                return True
            else:
                print(f"[ConfigManager] Error haciendo push a GitHub: {resp_put.status_code} - {resp_put.text}")
                return False
        except Exception as e:
            print(f"[ConfigManager] Error haciendo push a GitHub: {e}")
            return False

    def _read_local_cache(self):
        if self.local_cache_path.exists():
            try:
                encrypted_bytes = self.local_cache_path.read_bytes()
                return self._decrypt_data(encrypted_bytes)
            except:
                return None
        return None

    def _write_local_cache(self, servers_dict):
        try:
            encrypted_bytes = self._encrypt_data(servers_dict)
            self.local_cache_path.write_bytes(encrypted_bytes)
        except Exception as e:
            print(f"[ConfigManager] Error escribiendo cache local: {e}")

    def _get_env_defaults(self):
        """Devuelve los valores predeterminados basados en las variables de entorno de config.py"""
        # Estructura inicial estandarizada
        return {
            "QA": {
                "server": os.getenv("DB_SERVER_QA"),
                "port": os.getenv("DB_PORT_QA", "1433"),
                "user": os.getenv("DB_USER_QA"),
                "pwd": os.getenv("DB_PWD_QA"),
                "label": "Servidor QA/TS",
                "environments": ["QA", "TS", "RV", "RV2"],
                "ods_suffixes": ["_TS", "_RV", "_RV2", "_PPRFIX"]
            },
            "PPR": {
                "server": os.getenv("DB_SERVER_PPR"),
                "port": os.getenv("DB_PORT_PPR", "1433"),
                "user": os.getenv("DB_USER_PPR"),
                "pwd": os.getenv("DB_PWD_PPR"),
                "label": "Servidor PPR",
                "environments": ["PPR", "PPRFIX"],
                "ods_suffixes": ["_PPRFIX"]
            },
            "PPR_OLD": {
                "server": os.getenv("DB_SERVER_PPR_OLD"),
                "port": os.getenv("DB_PORT_PPR_OLD", "1433"),
                "user": os.getenv("DB_USER_PPR_OLD"),
                "pwd": os.getenv("DB_PWD_PPR_OLD"),
                "label": "Servidor PPR_OLD",
                "environments": ["QA", "PPRFIX"],
                "ods_suffixes": []
            },
            "PROL": {
                "server": os.getenv("DB_SERVER_PROL"),
                "port": os.getenv("DB_PORT_PROL", "1433"),
                "user": os.getenv("DB_USER_PROL"),
                "pwd": os.getenv("DB_PWD_PROL"),
                "label": "Servidor PROL",
                "environments": ["PROLPAIS", "QAS", "TS", "RV", "RV2"],
                "ods_suffixes": []
            }
        }
