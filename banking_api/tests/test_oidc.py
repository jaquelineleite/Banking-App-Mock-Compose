import json
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from jwt.algorithms import RSAAlgorithm

from banking_api.main import create_app


@pytest.fixture(scope="module")
def chave():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def issuer(chave):
    jwk = RSAAlgorithm.to_jwk(chave.public_key(), as_dict=True)
    jwk.update(kid="teste", use="sig", alg="RS256")

    class JWKS(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/realms/banking/protocol/openid-connect/certs":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"keys": [jwk]}).encode())

        def log_message(self, *_args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), JWKS) as servidor:
        thread = Thread(target=servidor.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{servidor.server_port}/realms/banking"
        finally:
            servidor.shutdown()
            thread.join()


@pytest.fixture
def oidc(monkeypatch, issuer, chave):
    monkeypatch.setenv("BANKING_AUTH_MODE", "oidc")
    monkeypatch.setenv("BANKING_OIDC_ISSUER", issuer)
    monkeypatch.setenv("BANKING_OIDC_AUDIENCE", "banking-api")
    monkeypatch.setenv("BANKING_OIDC_SUBJECT_ACCOUNTS", '{"titular-a":"conta-a","titular-b":"conta-b"}')
    monkeypatch.setenv("BANKING_DATABASE_URL", "postgresql://unused")
    monkeypatch.setenv("BANKING_LAB_TOKEN_A", "a" * 32)

    def emitir(assinatura=chave, kid="teste", **alteracoes):
        dados = {
            "sub": "titular-a",
            "iss": issuer,
            "aud": "banking-api",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            "scope": "contas:ler transferencias:criar",
            "typ": "Bearer",
        }
        return jwt.encode(dados | alteracoes, assinatura, algorithm="RS256", headers={"kid": kid})

    return emitir


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    "alteracoes",
    [
        {"iss": "https://issuer.example.invalid"},
        {"aud": "outro-servico"},
        {"exp": 1},
        {"sub": "sem-vinculo"},
        {"typ": "ID"},
    ],
)
def test_recusa_claim_invalida(oidc, alteracoes):
    with TestClient(create_app()) as client:
        resposta = client.get("/contas", headers=bearer(oidc(**alteracoes)))
        assert resposta.status_code == 401
        assert resposta.headers["WWW-Authenticate"] == "Bearer"


def test_recusa_assinatura_incorreta_chave_desconhecida_e_tokens_incompativeis(oidc):
    outra_chave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with TestClient(create_app()) as client:
        assert client.get("/contas").status_code == 401
        for token in ("token-invalido", "a" * 32, oidc(assinatura=outra_chave), oidc(kid="desconhecida")):
            assert client.get("/contas", headers=bearer(token)).status_code == 401


def test_exige_escopo_da_operacao_e_documenta_o_contrato(oidc):
    with TestClient(create_app()) as client:
        leitura = bearer(oidc(scope="contas:ler"))
        transferencia = bearer(oidc(scope="transferencias:criar"))
        assert client.get("/contas", headers=transferencia).status_code == 403
        resposta = client.post("/transferencias", headers=leitura, json={
            "origem": "conta-a", "destino": "conta-b", "valor_centavos": 1,
        })
        assert resposta.status_code == 403
        assert 'scope="transferencias:criar"' in resposta.headers["WWW-Authenticate"]
        contrato = client.get("/openapi.json").json()
        assert contrato["paths"]["/contas"]["get"]["security"] == [
            {"OAuth2AuthorizationCodeBearer": ["contas:ler"]},
        ]
        assert contrato["paths"]["/transferencias"]["post"]["security"] == [
            {"OAuth2AuthorizationCodeBearer": ["transferencias:criar"]},
        ]
        assert "403" in contrato["paths"]["/transferencias"]["post"]["responses"]


def test_oidc_preserva_titular_e_saldos(oidc, postgres_dsn):
    with TestClient(create_app()) as client:
        a = bearer(oidc())
        b = bearer(oidc(sub="titular-b"))
        for headers, propria, outra in [(a, "conta-a", "conta-b"), (b, "conta-b", "conta-a")]:
            assert [conta["id"] for conta in client.get("/contas", headers=headers).json()] == [propria]
            assert client.get(f"/contas/{outra}", headers=headers).status_code == 404
            assert client.post("/transferencias", headers=headers, json={
                "origem": outra, "destino": propria, "valor_centavos": 100,
            }).status_code == 404

        assert client.get("/contas/conta-a", headers=a).json()["saldo_centavos"] == 10_000
        assert client.get("/contas/conta-b", headers=b).json()["saldo_centavos"] == 5_000
        assert client.post("/transferencias", headers=a, json={
            "origem": "conta-a", "destino": "conta-b", "valor_centavos": 100,
        }).status_code == 201
        assert client.get("/contas/conta-a", headers=a).json()["saldo_centavos"] == 9_900
        assert client.get("/contas/conta-b", headers=b).json()["saldo_centavos"] == 5_100
