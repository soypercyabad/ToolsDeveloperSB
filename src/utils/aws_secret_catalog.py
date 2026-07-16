from __future__ import annotations

from pathlib import Path

from utils.path import PathHelper


class AwsSecretCatalogError(Exception):
    """Error controlado al leer o interpretar el catálogo de secretos."""


class AwsSecretCatalog:
    DOMAIN_SB = "Somos Belcorp"
    DOMAIN_FFVV = "FFVV"

    _SB_FILE = "Secret_SB.MD"
    _FFVV_FILE = "Secre_FFVV.MD"

    _ENV_OPTIONS = {
        DOMAIN_SB: ["TS", "QA", "PPR", "PPRFIX"],
        DOMAIN_FFVV: ["Stage", "QA", "PPR"],
    }

    _FFVV_BLOCK_ENVS = {
        0: {"stage", "ppr"},
        1: {"qa", "ppr"},
    }

    @classmethod
    def get_domains(cls) -> list[str]:
        return [cls.DOMAIN_SB, cls.DOMAIN_FFVV]

    @classmethod
    def get_env_options(cls, domain: str) -> list[str]:
        envs = cls._ENV_OPTIONS.get(domain)
        if not envs:
            raise AwsSecretCatalogError(f"Dominio no soportado: {domain}")
        return list(envs)

    @classmethod
    def get_groups(cls, domain: str, env: str) -> list[dict]:
        if env not in cls.get_env_options(domain):
            raise AwsSecretCatalogError(
                f"El entorno '{env}' no es válido para el dominio '{domain}'."
            )

        if domain == cls.DOMAIN_SB:
            return cls._parse_sb(env)
        if domain == cls.DOMAIN_FFVV:
            return cls._parse_ffvv(env)

        raise AwsSecretCatalogError(f"Dominio no soportado: {domain}")

    @classmethod
    def _parse_sb(cls, env: str) -> list[dict]:
        lines = cls._read_lines(cls._SB_FILE)
        groups: list[dict] = []
        current_group: dict | None = None

        for raw_line in lines:
            line = raw_line.strip()
            if not line or cls._is_note_line(line):
                continue

            if line.startswith("##"):
                group_name = cls._clean_header(line)
                if not group_name or group_name.lower() == "repositorio":
                    current_group = None
                    continue

                current_group = {"group": group_name, "items": []}
                groups.append(current_group)
                continue

            if line.startswith("-") and current_group:
                secret_id = cls._clean_item(line)
                if secret_id:
                    current_group["items"].append(cls._expand_env(secret_id, env))

        return [group for group in groups if group["items"]]

    @classmethod
    def _parse_ffvv(cls, env: str) -> list[dict]:
        lines = cls._read_lines(cls._FFVV_FILE)
        groups: list[dict] = []
        current_group: dict | None = None
        block_index = 0

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue

            if cls._is_separator(line):
                block_index += 1
                current_group = None
                continue

            if cls._is_note_line(line):
                continue

            if line.startswith("##"):
                group_name = cls._clean_header(line)
                if not group_name or group_name.lower() == "repositorio":
                    current_group = None
                    continue

                current_group = {
                    "group": group_name,
                    "items": [],
                    "allowed_envs": cls._FFVV_BLOCK_ENVS.get(block_index, {"ppr"}),
                }
                groups.append(current_group)
                continue

            if line.startswith("-") and current_group:
                secret_id = cls._clean_item(line)
                if secret_id:
                    current_group["items"].append(secret_id)

        filtered_groups = []
        for group in groups:
            if env.lower() not in group["allowed_envs"]:
                continue

            expanded_items = [cls._expand_env(item, env) for item in group["items"]]
            if expanded_items:
                filtered_groups.append({"group": group["group"], "items": expanded_items})

        return filtered_groups

    @staticmethod
    def _expand_env(secret_id: str, env: str) -> str:
        return secret_id.replace("{env}", env.lower())

    @staticmethod
    def _clean_header(line: str) -> str:
        return line[2:].strip().strip('"').strip()

    @staticmethod
    def _clean_item(line: str) -> str:
        return line.lstrip("-").strip().rstrip("`").strip()

    @staticmethod
    def _is_separator(line: str) -> bool:
        return len(line) >= 5 and set(line) == {"#"}

    @staticmethod
    def _is_note_line(line: str) -> bool:
        lowered = line.lower()
        return lowered.startswith("para este") or lowered.startswith("el {env}")

    @staticmethod
    def _read_lines(relative_path: str) -> list[str]:
        file_path = Path(PathHelper.resource_path(relative_path))
        if not file_path.exists():
            raise AwsSecretCatalogError(
                f"No se encontró el catálogo de secretos: {file_path}"
            )
        return file_path.read_text(encoding="utf-8").splitlines()
