from __future__ import annotations

import json
import logging

from models.AwsSecretsModel import (
    AwsSecretsAuthorizationError,
    AwsSecretsError,
    AwsSecretsModel,
)
from utils.aws_secret_catalog import AwsSecretCatalog, AwsSecretCatalogError

logger = logging.getLogger(__name__)


class AwsSecretsController:
    KNOWN_ENVS = {"ts", "qa", "qas", "ppr", "pprfix", "prd", "prod", "dev", "uat", "sum", "local", "rv"}
    ALLOWED_PROJECTS = {
        # Somos Belcorp / Portal / PROL
        "sb", "sb-cart-ws-qas", "sb-checkout-db-qas", "sb-checkout-ws-qas",
        "sb-microservicios-ppr", "sb-microservicios-prd", "sb-microservicios-ts",
        "sb-offer-ws-qas", "sb-one-shot-processes-ppr", "sb-one-shot-processes-ts",
        "sb-order-query-ws-qas", "sb-soma3-acl-qas", "sb-soma3-poc-token", "sb-soma3-qas",
        "sb-stock-out-fn-ppr", "sb-stock-out-fn-prd", "sb-stock-out-fn-ts",
        "portal-consultoras", "portal-consultoras-ppr", "portal-consultoras-prd", "portal-consultoras-ts",
        "ws-consultoras-ppr", "ws-consultoras-prd", "ws-consultoras-ts",
        "ws-prol-sicc-ppr", "ws-prol-sicc-prd", "ws-prol-sicc-ts",
        "sms-consultoras-ppr", "sms-consultoras-prd", "sms-consultoras-ts",
        "somosbelcorp", "ssicc-current-account-report-api",
        # FFVV / Únete / App Consultoras
        "ffvv", "ffvvnewapp", "unete",
        "app-consultoras", "app-consultoras-dev", "app-consultoras-prod",
        "app-consultoras-qa", "app-consultoras-uat",
        # Personalización / Search / eCatalog
        "personalizacion-search-v2-ppr", "personalizacion-search-v2-prd", "personalizacion-search-v2-ts",
        "ecatalog", "ecatalog-offer-ws-qas", "sales-force",
    }

    def __init__(self):
        self.model = AwsSecretsModel()

    def preload_secrets(self) -> list[str]:
        return self.model.list_all_secrets()

    @staticmethod
    def _base_project(root: str) -> str:
        low = root.lower()
        for suffix in ("-pprfix", "-qas", "-prod", "-ppr", "-prd", "-uat", "-dev", "-qa", "-ts"):
            if low.endswith(suffix):
                return low[: -len(suffix)]
        return low

    @staticmethod
    def _root_env(root: str) -> str | None:
        low = root.lower()
        for suffix in ("-pprfix", "-qas", "-prod", "-ppr", "-prd", "-uat", "-dev", "-qa", "-ts"):
            if low.endswith(suffix):
                return suffix.lstrip("-").upper()
        return None

    def get_projects(self) -> list[str]:
        secrets = self.model.list_all_secrets()
        projects = {
            self._base_project(sid.split("/", 1)[0])
            for sid in secrets
            if "/" in sid and sid.split("/", 1)[0].lower() in self.ALLOWED_PROJECTS
        }
        return sorted(projects, key=str.lower)

    def get_domains(self) -> list[str]:
        return AwsSecretCatalog.get_domains()

    def get_env_options(self, domain: str) -> list[str]:
        secrets = self.model.list_all_secrets()
        base = (domain or "").strip().lower()
        envs: set[str] = set()
        for sid in secrets:
            if "/" not in sid:
                continue
            root = sid.split("/", 1)[0]
            if root.lower() not in self.ALLOWED_PROJECTS or self._base_project(root) != base:
                continue
            root_env = self._root_env(root)
            if root_env:
                envs.add(root_env)
                continue
            last_seg = sid.rsplit("/", 1)[-1].lower()
            if last_seg in self.KNOWN_ENVS:
                envs.add(last_seg.upper())
            else:
                envs.add("GENERAL")
        if not envs:
            return ["-"]
        order = ["TS", "QA", "QAS", "DEV", "UAT", "PPR", "PPRFIX", "PRD", "PROD", "SUM", "LOCAL", "RV", "GENERAL"]
        return sorted(envs, key=lambda e: (order.index(e) if e in order else 99, e))

    def validate_credentials(self, access_key: str, secret_key: str) -> dict:
        try:
            self.model.set_credentials(access_key, secret_key)
            return self.model.validate_credentials()
        except AwsSecretsAuthorizationError:
            raise
        except AwsSecretsError:
            raise
        except Exception as exc:
            logger.exception("Error inesperado al validar credenciales AWS")
            raise AwsSecretsError(
                "No se pudo validar el acceso a AWS Secrets Manager."
            ) from exc

    def get_secret_groups(self, domain: str, env: str) -> list[dict]:
        try:
            all_secrets = self.model.list_all_secrets()
            return self._group_secrets(all_secrets, domain, env)
        except AwsSecretsError:
            raise
        except Exception as exc:
            logger.warning("Fallback a catálogo estático: %s", exc)
            try:
                return AwsSecretCatalog.get_groups(domain, env)
            except AwsSecretCatalogError as cat_exc:
                raise AwsSecretsError(str(cat_exc)) from cat_exc

    @staticmethod
    def _group_secrets(all_secrets: list[str], domain: str, env: str) -> list[dict]:
        env_norm = (env or "").strip().lower()
        base = (domain or "").strip().lower()
        grouped: dict[str, list[str]] = {}

        for sid in all_secrets:
            if "/" not in sid:
                continue
            parts = [p for p in sid.split("/") if p]
            root = parts[0]
            if root.lower() not in AwsSecretsController.ALLOWED_PROJECTS:
                continue
            if AwsSecretsController._base_project(root) != base:
                continue

            root_env = AwsSecretsController._root_env(root)
            if root_env:
                if root_env.lower() != env_norm:
                    continue
            else:
                last_seg = parts[-1].lower()
                is_known = last_seg in AwsSecretsController.KNOWN_ENVS
                if env_norm == "general":
                    if is_known:
                        continue
                elif last_seg != env_norm:
                    continue

            group_name = parts[1].upper() if len(parts) >= 3 else root.upper()
            grouped.setdefault(group_name, []).append(sid)

        return [
            {"group": g, "items": sorted(items)}
            for g, items in sorted(grouped.items())
        ]

    def load_secret(self, secret_id: str) -> dict:
        return self.model.get_secret_value(secret_id)

    def update_secret(self, secret_id: str, edited_text: str) -> dict:
        self._validate_json(edited_text)
        return self.model.update_secret_value(secret_id, edited_text)

    @staticmethod
    def normalize_json_text(secret_text: str) -> str:
        parsed = json.loads(secret_text)
        return json.dumps(parsed, ensure_ascii=False, sort_keys=True)

    def has_changes(self, original_normalized: str, current_text: str) -> bool:
        current_normalized = self.normalize_json_text(current_text)
        return current_normalized != original_normalized

    @staticmethod
    def _validate_json(secret_text: str) -> None:
        try:
            json.loads(secret_text)
        except json.JSONDecodeError as exc:
            raise AwsSecretsError("El contenido editado no es un JSON válido.") from exc
