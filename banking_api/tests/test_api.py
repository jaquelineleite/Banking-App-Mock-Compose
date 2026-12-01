import secrets

import pytest

from banking_api.main import create_app


ENV_A = "BANKING_LAB_TOKEN_A"
ENV_B = "BANKING_LAB_TOKEN_B"
ENVIO = {"origem": "conta-a", "destino": "conta-b", "valor_centavos": 250}


def autorizacao(token):
    return {"Authorization": f"Bearer {token}"}


def saldos(client, tokens):
    return [
        client.get(
            f"/contas/{conta}",
            headers=autorizacao(token),
        ).json()["saldo_centavos"]
        for conta, token in tokens.items()
    ]


def test_lista_e_consulta_apenas_contas_proprias(client, tokens):
    headers_a = autorizacao(tokens["conta-a"])
    response = client.get("/contas", headers=headers_a)
    assert response.status_code == 200
    assert response.json() == [{"id": "conta-a", "saldo_centavos": 10_000, "moeda": "BRL"}]
    assert saldos(client, tokens) == [10_000, 5_000]
    assert client.get("/contas/conta-b", headers=headers_a).status_code == 404


@pytest.mark.parametrize("tipo_token", ["ausente", "invalido"])
def test_requer_token_valido(client, tokens, tipo_token):
    headers = (
        {}
        if tipo_token == "ausente"
        else autorizacao(f"{tokens['conta-a']}-invalido")
    )
    resposta = client.get("/contas", headers=headers)
    assert resposta.status_code == 401
    assert resposta.headers["WWW-Authenticate"] == "Bearer"
    assert client.post("/transferencias", headers=headers, json=ENVIO).status_code == 401
    assert saldos(client, tokens) == [10_000, 5_000]


@pytest.mark.parametrize("valor", [250, 10_000])
def test_transfere_valor_preservando_total(client, tokens, valor):
    resposta = client.post(
        "/transferencias",
        headers=autorizacao(tokens["conta-a"]),
        json=ENVIO | {"valor_centavos": valor},
    )
    assert resposta.status_code == 201
    assert resposta.json()["valor_centavos"] == valor
    assert saldos(client, tokens) == [10_000 - valor, 5_000 + valor]


@pytest.mark.parametrize("valor", [0, -1, "250", 1.5, True, 1_000_000_001])
def test_recusa_valores_fora_do_contrato(client, tokens, valor):
    resposta = client.post(
        "/transferencias",
        headers=autorizacao(tokens["conta-a"]),
        json=ENVIO | {"valor_centavos": valor},
    )
    assert resposta.status_code == 422
    assert saldos(client, tokens) == [10_000, 5_000]


@pytest.mark.parametrize(
    ("alteracao", "conta_token", "status", "detail"),
    [
        ({}, "conta-b", 404, "conta_nao_encontrada"),
        ({"destino": "inexistente"}, "conta-a", 404, "conta_nao_encontrada"),
        ({"destino": "conta-a"}, "conta-a", 409, "mesma_conta"),
        ({"valor_centavos": 10_001}, "conta-a", 409, "saldo_insuficiente"),
    ],
)
def test_rejeicao_preserva_os_dois_saldos(
    client, tokens, alteracao, conta_token, status, detail
):
    resposta = client.post(
        "/transferencias",
        headers=autorizacao(tokens[conta_token]),
        json=ENVIO | alteracao,
    )
    assert resposta.status_code == status
    assert resposta.json() == {"detail": detail}
    assert saldos(client, tokens) == [10_000, 5_000]


def test_openapi_documenta_seguranca_limites_e_respostas(client):
    contrato = client.get("/openapi.json").json()
    assert contrato["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
    post = contrato["paths"]["/transferencias"]["post"]
    assert post["security"] == [{"HTTPBearer": []}]
    assert set(post["responses"]) == {"201", "401", "404", "409", "422", "503"}
    valor = contrato["components"]["schemas"]["SolicitacaoTransferencia"]["properties"]["valor_centavos"]
    assert (valor["type"], valor["minimum"], valor["maximum"]) == ("integer", 1, 1_000_000_000)


def test_configuracao_recusa_tokens_ausentes_ou_iguais(monkeypatch):
    monkeypatch.delenv(ENV_A, raising=False)
    monkeypatch.delenv(ENV_B, raising=False)
    with pytest.raises(RuntimeError, match=ENV_A):
        create_app()

    token_de_teste = secrets.token_urlsafe(32)
    monkeypatch.setenv(ENV_A, token_de_teste)
    monkeypatch.setenv(ENV_B, token_de_teste)
    with pytest.raises(RuntimeError, match=ENV_B):
        create_app()



@pytest.mark.parametrize(
    "authorization",
    [
        pytest.param("Basic abc123", id="esquema-basic"),
        pytest.param("Token abc123", id="esquema-desconhecido"),
        pytest.param("Bearer", id="bearer-sem-credencial"),
    ],
)
def test_rejeita_esquema_ou_credencial_malformada(client, tokens, authorization):
    saldos_antes = saldos(client, tokens)

    resposta = client.post(
        "/transferencias",
        headers={"Authorization": authorization},
        json=ENVIO,
    )

    assert resposta.status_code == 401
    assert resposta.headers["WWW-Authenticate"] == "Bearer"
    assert saldos(client, tokens) == saldos_antes
