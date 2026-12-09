from hmac import compare_digest
from os import getenv

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(provided: str | None = Security(api_key_header)):
    expected = getenv("MAINTAI_API_KEY")
    if not expected:
        raise HTTPException(503, "Clé API non configurée")
    if provided is None or not compare_digest(expected.encode(), provided.encode()):
        raise HTTPException(401, "Clé API manquante ou invalide")
