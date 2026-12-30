from __future__ import annotations

import json
import logging

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from config import Config

logger = logging.getLogger(__name__)


class AwsSecretsError(Exception):
    """Error base para la integración con AWS Secrets Manager."""


class AwsSecretsAuthorizationError(AwsSecretsError):
    """Error de autenticación o autorización en AWS."""


class AwsSecretsModel:
    def __init__(self, region_name: str | None = None):
        self.region_name = region_name or Config.AWS_REGION
        self._client = None
        self._cached_secrets: list[str] | None = None

    def set_credentials(self, access_key: str, secret_key: str) -> None:
        access_key = (access_key or "").strip()
        secret_key = (secret_key or "").strip()

        if not access_key or not secret_key:
            raise AwsSecretsError("Debe ingresar Access Key y Secret Key.")

        self._client = boto3.client(
            "secretsmanager",
            region_name=self.region_name,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
        )
        self._cached_secrets = None

    def validate_credentials(self) -> dict:
        client = self._get_client()
        try:
            client.list_secrets(MaxResults=1)
            logger.info("Validación AWS exitosa para Secrets Manager en región %s", self.region_name)
            return {
                "success": True,
                "region": self.region_name,
                "message": "Credenciales validadas correctamente.",
            }
        except ClientError as exc:
            raise self._map_client_error(exc) from exc
        except BotoCoreError as exc:
            raise AwsSecretsError("No se pudo conectar con AWS Secrets Manager.") from exc

    def list_all_secrets(self, force_refresh: bool = False) -> list[str]:
        if self._cached_secrets is not None and not force_refresh:
            return self._cached_secrets

        client = self._get_client()
        names: list[str] = []
        try:
            paginator = client.get_paginator("list_secrets")
            for page in paginator.paginate():
                for entry in page.get("SecretList", []):
                    name = entry.get("Name")
                    if name:
                        names.append(name)
            self._cached_secrets = sorted(set(names))
            return self._cached_secrets
        except ClientError as exc:
            raise self._map_client_error(exc) from exc
        except BotoCoreError as exc:
            raise AwsSecretsError("Error de red al listar secretos en AWS.") from exc

    def get_secret_value(self, secret_id: str) -> dict:
        client = self._get_client()
        try:
            response = client.get_secret_value(SecretId=secret_id)
        except ClientError as exc:
            raise self._map_client_error(exc, secret_id=secret_id) from exc
        except BotoCoreError as exc:
            raise AwsSecretsError("Error de red al consultar el secreto en AWS.") from exc

        if "SecretBinary" in response:
            raise AwsSecretsError(
                "El secreto es binario y no puede visualizarse o editarse en esta versión."
            )

        secret_string = response.get("SecretString", "")
        if not secret_string:
            raise AwsSecretsError("AWS devolvió un secreto vacío.")

        is_json = True
        pretty_text = secret_string
        normalized_text = secret_string

        try:
            parsed = json.loads(secret_string)
            pretty_text = json.dumps(parsed, indent=2, ensure_ascii=False)
            normalized_text = json.dumps(parsed, ensure_ascii=False, sort_keys=True)
        except json.JSONDecodeError:
            is_json = False

        return {
            "secret_id": secret_id,
            "display_text": pretty_text,
            "normalized_text": normalized_text,
            "raw_text": secret_string,
            "version_id": response.get("VersionId"),
            "arn": response.get("ARN"),
            "is_json": is_json,
        }

    def update_secret_value(self, secret_id: str, secret_text: str) -> dict:
        client = self._get_client()

        try:
            parsed = json.loads(secret_text)
        except json.JSONDecodeError as exc:
            raise AwsSecretsError("El contenido editado no es un JSON válido.") from exc

        secret_string = json.dumps(parsed, indent=2, ensure_ascii=False)

        try:
            response = client.put_secret_value(
                SecretId=secret_id,
                SecretString=secret_string,
            )
        except ClientError as exc:
            raise self._map_client_error(exc, secret_id=secret_id) from exc
        except BotoCoreError as exc:
            raise AwsSecretsError("No se pudo actualizar el secreto en AWS.") from exc

        logger.info("Se actualizó el secreto '%s' en AWS Secrets Manager", secret_id)
        return {
            "secret_id": secret_id,
            "version_id": response.get("VersionId"),
            "display_text": secret_string,
            "normalized_text": json.dumps(parsed, ensure_ascii=False, sort_keys=True),
            "raw_text": secret_string,
            "is_json": True,
        }

    def _get_client(self):
        if self._client is None:
            raise AwsSecretsError("Primero debe validar las credenciales de AWS.")
        return self._client

    @staticmethod
    def _map_client_error(exc: ClientError, secret_id: str | None = None) -> AwsSecretsError:
        error = exc.response.get("Error", {})
        code = error.get("Code", "Unknown")

        if code in {
            "AccessDeniedException",
            "UnrecognizedClientException",
            "InvalidClientTokenId",
            "SignatureDoesNotMatch",
            "UnauthorizedOperation",
        }:
            return AwsSecretsAuthorizationError(
                "Las credenciales ingresadas no cuentan con acceso autorizado."
            )

        if code in {"ResourceNotFoundException", "SecretsManagerException"} and secret_id:
            return AwsSecretsError(f"No se encontró el secreto '{secret_id}'.")

        message = error.get("Message") or "Ocurrió un error al comunicarse con AWS."
        return AwsSecretsError(message)
