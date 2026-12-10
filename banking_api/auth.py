"""Autenticação do laboratório e validação de access tokens do Keycloak."""

import json
import os
import re
from hmac import compare_digest
from typing import Annotated
from urllib.parse import urlsplit

import jwt
from fastapi import Depends, HTTPException, Security
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
    OAuth2AuthorizationCodeBearer,
    SecurityScopes,
)

LER_CONTAS = "contas:ler"
CRIAR_TRANSFERENCIA = "transferencias:criar"
ESCOPOS = {
    "openid": "Solicitar identidade OpenID Connect",
    LER_CONTAS: "Consultar a própria conta",
    CRIAR_TRANSFERENCIA: "Transferir a partir da própria conta",
}
CONTAS = {"conta-a", "conta-b"}


def token_invalido() -> HTTPException:
    return HTTPException(401, "token_invalido", headers={"WWW-Authenticate": "Bearer"})


def autenticacao_laboratorio():
    tokens = {
        "conta-a": os.environ.get("BANKING_LAB_TOKEN_A", ""),
        "conta-b": os.environ.get("BANKING_LAB_TOKEN_B", ""),
    }
    if len(set(tokens.values())) != len(tokens) or any(
        not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token) for token in tokens.values()
    ):
        raise RuntimeError("Configure dois tokens distintos em BANKING_LAB_TOKEN_A e BANKING_LAB_TOKEN_B.")

    bearer = HTTPBearer(auto_error=False)

    def conta_autenticada(
        credencial: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ) -> str:
        recebido = credencial.credentials.encode("utf-8") if credencial else b""
        contas = [
            conta for conta, token in tokens.items()
            if compare_digest(recebido, token.encode("ascii"))
        ]
        if not contas:
            raise token_invalido()
        return contas[0]

    return conta_autenticada


def autenticacao_oidc():
    issuer = os.environ.get("BANKING_OIDC_ISSUER", "")
    audience = os.environ.get("BANKING_OIDC_AUDIENCE", "")
    url = urlsplit(issuer)
    loopback = url.hostname in {"localhost", "127.0.0.1", "::1"}
    if (
        not url.hostname or url.username is not None or url.query or url.fragment
        or issuer.endswith("/") or not audience.strip()
        or (url.scheme != "https" and not (url.scheme == "http" and loopback))
    ):
        raise RuntimeError("Configure BANKING_OIDC_ISSUER e BANKING_OIDC_AUDIENCE.")

    try:
        titulares = json.loads(os.environ.get("BANKING_OIDC_SUBJECT_ACCOUNTS", ""))
    except ValueError:
        titulares = None
    if not isinstance(titulares, dict) or not titulares or any(
        not sub.strip() or not isinstance(conta, str) or conta not in CONTAS
        for sub, conta in titulares.items()
    ):
        raise RuntimeError("Configure BANKING_OIDC_SUBJECT_ACCOUNTS com os titulares do laboratório.")

    protocolo = f"{issuer}/protocol/openid-connect"
    chaves = jwt.PyJWKClient(f"{protocolo}/certs", timeout=3)
    oauth = OAuth2AuthorizationCodeBearer(
        authorizationUrl=f"{protocolo}/auth",
        tokenUrl=f"{protocolo}/token",
        scopes=ESCOPOS,
        auto_error=False,
    )

    def conta_autenticada(
        security_scopes: SecurityScopes,
        token: Annotated[str | None, Depends(oauth)],
    ) -> str:
        if not token:
            raise token_invalido()

        try:
            if jwt.get_unverified_header(token).get("alg") != "RS256":
                raise token_invalido()
            chave = chaves.get_signing_key_from_jwt(token)
            dados = jwt.decode(
                token, chave.key, algorithms=["RS256"], issuer=issuer, audience=audience,
                options={"require": ["iss", "aud", "exp", "sub", "typ"]},
            )
        except jwt.PyJWKClientConnectionError as erro:
            raise HTTPException(503, "provedor_identidade_indisponivel") from erro
        except jwt.PyJWTError as erro:
            raise token_invalido() from erro

        conta = titulares.get(dados["sub"])
        if dados["typ"] != "Bearer" or not conta:
            raise token_invalido()
        escopos = dados.get("scope", "")
        if not isinstance(escopos, str) or not set(security_scopes.scopes).issubset(escopos.split()):
            raise HTTPException(
                403, "escopo_insuficiente",
                headers={"WWW-Authenticate": f'Bearer error="insufficient_scope", scope="{security_scopes.scope_str}"'},
            )
        return conta

    return conta_autenticada


def configurar_autenticacao():
    modo = os.environ.get("BANKING_AUTH_MODE", "lab")
    if modo == "lab":
        return autenticacao_laboratorio(), False
    if modo == "oidc":
        return autenticacao_oidc(), True
    raise RuntimeError("BANKING_AUTH_MODE deve ser lab ou oidc.")
