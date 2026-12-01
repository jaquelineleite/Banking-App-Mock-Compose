import pytest


DADOS_VALIDOS = {"origem": "conta-a", "destino": "conta-b", "valor_centavos": 250}


def consultar_saldos(api, tokens):
    origem = api.consultar_conta("conta-a", tokens["conta-a"])
    destino = api.consultar_conta("conta-b", tokens["conta-b"])
    assert origem.status_code == destino.status_code == 200
    return origem.json()["saldo_centavos"], destino.json()["saldo_centavos"]


@pytest.mark.parametrize(
    ("regra", "titular_token", "token_invalido", "origem", "destino", "valor", "status", "erro"),
    [
        pytest.param(
            "R1", "conta-a", True, "conta-a", "conta-b", 250, 401, "token_invalido",
            id="R1-token-invalido",
        ),
        pytest.param(
            "R2", "conta-b", False, "conta-a", "conta-b", 250, 404,
            "conta_nao_encontrada", id="R2-origem-fora-do-escopo",
        ),
        pytest.param(
            "R3", "conta-a", False, "conta-a", "conta-inexistente", 250, 404,
            "conta_nao_encontrada", id="R3-destino-inexistente",
        ),
        pytest.param(
            "R4", "conta-a", False, "conta-a", "conta-a", 250, 409, "mesma_conta",
            id="R4-mesma-conta",
        ),
        pytest.param(
            "R5", "conta-a", False, "conta-a", "conta-b", 0, 422,
            "greater_than_equal", id="R5-valor-fora-do-contrato",
        ),
        pytest.param(
            "R6", "conta-a", False, "conta-a", "conta-b", 10_001, 409,
            "saldo_insuficiente", id="R6-saldo-insuficiente",
        ),
        pytest.param(
            "R7", "conta-a", False, "conta-a", "conta-b", 250, 201, None,
            id="R7-transferencia-aprovada",
        ),
    ],
)
def test_tabela_de_decisao_da_transferencia(
    api, tokens, regra, titular_token, token_invalido, origem, destino, valor, status, erro
):
    saldos_antes = consultar_saldos(api, tokens)
    token = tokens[titular_token]
    if token_invalido:
        token = f"{token}-invalido"

    resposta = api.transferir(
        DADOS_VALIDOS | {"origem": origem, "destino": destino, "valor_centavos": valor},
        token,
    )

    assert resposta.status_code == status, f"Regra exercitada: {regra}"
    if status == 422:
        assert any(
            item["loc"] == ["body", "valor_centavos"] and item["type"] == erro
            for item in resposta.json()["detail"]
        )
    elif erro is not None:
        assert resposta.json() == {"detail": erro}

    saldos_depois = consultar_saldos(api, tokens)
    if status == 201:
        assert resposta.json()["valor_centavos"] == valor
        assert saldos_depois == (saldos_antes[0] - valor, saldos_antes[1] + valor)
    else:
        assert saldos_depois == saldos_antes
