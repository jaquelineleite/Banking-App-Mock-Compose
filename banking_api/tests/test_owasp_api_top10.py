def autorizacao(token):
    return {"Authorization": f"Bearer {token}"}


def test_rejeita_propriedade_de_saldo_no_corpo_sem_mover_dinheiro(client, tokens):
    def saldos():
        return [
            client.get(
                f"/contas/{conta.removeprefix('conta-')}",
                headers=autorizacao(token),
            ).json()["saldo_centavos"]
            for conta, token in tokens.items()
        ]

    antes = saldos()
    resposta = client.post(
        "/transferencias",
        headers=autorizacao(tokens["conta-a"]),
        json={
            "origem": "conta-a",
            "destino": "conta-b",
            "valor_centavos": 250,
            "saldo_centavos": 999_999,
        },
    )

    assert resposta.status_code == 422
    assert saldos() == antes
