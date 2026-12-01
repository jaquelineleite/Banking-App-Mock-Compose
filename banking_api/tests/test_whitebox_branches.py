import logging

import psycopg
from fastapi.testclient import TestClient

from banking_api.database import ContaNaoEncontrada, PostgreSQLBank
from banking_api.eventos import PublicadorTransferencias
from banking_api.main import create_app
from banking_api.tests.api_client import BankingApiClient


def test_listagem_de_contas_proprias_sem_registro_retorna_lista_vazia(
    client, tokens, monkeypatch
):
    def conta_inexistente(self, conta):
        raise ContaNaoEncontrada

    monkeypatch.setattr(PostgreSQLBank, "saldo", conta_inexistente)

    resposta = client.get(
        "/contas",
        headers={"Authorization": f"Bearer {tokens['conta-a']}"},
    )

    assert resposta.status_code == 200
    assert resposta.json() == []


def test_falha_ao_despachar_evento_preserva_resposta_da_transferencia(
    postgres_dsn, tokens, monkeypatch, caplog
):
    class PublicadorFalso:
        topico = "transferencias-teste"

    monkeypatch.setattr(
        PublicadorTransferencias,
        "configurar",
        classmethod(lambda cls: PublicadorFalso()),
    )

    def falhar_despacho(*args, **kwargs):
        raise psycopg.OperationalError("falha controlada no despacho")

    monkeypatch.setattr("banking_api.main.despachar_lote", falhar_despacho)
    caplog.set_level(logging.WARNING, logger="banking_api.main")

    with TestClient(create_app()) as http:
        api = BankingApiClient(http)
        resposta = api.transferir(
            {"origem": "conta-a", "destino": "conta-b", "valor_centavos": 250},
            tokens["conta-a"],
        )
        origem = api.consultar_conta("conta-a", tokens["conta-a"]).json()
        destino = api.consultar_conta("conta-b", tokens["conta-b"]).json()

    assert resposta.status_code == 201
    assert (origem["saldo_centavos"], destino["saldo_centavos"]) == (9_750, 5_250)
    assert "Falha ao atualizar a outbox" in caplog.text
