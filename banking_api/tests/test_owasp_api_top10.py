from banking_api.tests.test_api import AUTH_A, AUTH_B


def test_rejeita_propriedade_de_saldo_no_corpo_sem_mover_dinheiro(client):
    def saldos():
        return [
            client.get(f"/contas/conta-{conta}", headers=headers).json()["saldo_centavos"]
            for conta, headers in [("a", AUTH_A), ("b", AUTH_B)]
        ]

    antes = saldos()
    resposta = client.post(
        "/transferencias",
        headers=AUTH_A,
        json={
            "origem": "conta-a",
            "destino": "conta-b",
            "valor_centavos": 250,
            "saldo_centavos": 999_999,
        },
    )

    assert resposta.status_code == 422
    assert saldos() == antes
