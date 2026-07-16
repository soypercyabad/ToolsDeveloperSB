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
    def __init__(self):
        self.model = AwsSecretsModel()

    def get_domains(self) -> list[str]:
        return AwsSecretCatalog.get_domains()

    def get_env_options(self, domain: str) -> list[str]:
        return AwsSecretCatalog.get_env_options(domain)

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
            return AwsSecretCatalog.get_groups(domain, env)
        except AwsSecretCatalogError as exc:
            raise AwsSecretsError(str(exc)) from exc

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
