AUTH_A = {"Authorization": f"Bearer {'a' * 32}"}
AUTH_B = {"Authorization": f"Bearer {'b' * 32}"}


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
