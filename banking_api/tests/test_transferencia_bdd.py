from uuid import UUID

from pytest_bdd import given, parsers, scenario, then, when


@scenario("features/transferencia.feature", "Transferência autorizada registra comprovante e conserva o saldo")
def test_transferencia_autorizada_conserva_saldo():
    pass


@scenario("features/transferencia.feature", "Transferência do saldo disponível exato")
def test_transferencia_do_saldo_exato():
    pass


@scenario("features/transferencia.feature", "Transferência acima do saldo é recusada sem movimentação")
def test_transferencia_acima_do_saldo_e_recusada():
    pass


@scenario("features/transferencia.feature", "Titular não transfere a partir de outra conta")
def test_titular_nao_transfere_a_partir_de_outra_conta():
    pass


def consultar_saldos(api, tokens):
    respostas = [api.consultar_conta(conta, token) for conta, token in tokens.items()]
    assert [resposta.status_code for resposta in respostas] == [200, 200]
    return tuple(resposta.json()["saldo_centavos"] for resposta in respostas)


@given(
    parsers.parse("que a conta A tem {origem:d} centavos e a conta B tem {destino:d} centavos"),
    target_fixture="saldos_iniciais",
)
def verificar_saldos_iniciais(api, tokens, origem, destino):
    saldos = consultar_saldos(api, tokens)
    assert saldos == (origem, destino)
    return saldos


@when(
    parsers.parse("transfiro {valor:d} centavos da conta A para a conta B"),
    target_fixture="resposta_transferencia",
)
def enviar_transferencia(api, tokens, valor):
    return api.transferir(
        {"origem": "conta-a", "destino": "conta-b", "valor_centavos": valor},
        tokens["conta-a"],
    )


@when(
    parsers.parse(
        "titular da conta B tenta transferir {valor:d} centavos da conta A para a conta B"
    ),
    target_fixture="resposta_transferencia",
)
def transferir_com_token_de_outra_conta(api, tokens, valor):
    return api.transferir(
        {"origem": "conta-a", "destino": "conta-b", "valor_centavos": valor},
        tokens["conta-b"],
    )


@then(parsers.parse("o comprovante confirma a origem, o destino e {valor:d} centavos em BRL"))
def verificar_comprovante(resposta_transferencia, valor):
    assert resposta_transferencia.status_code == 201
    comprovante = resposta_transferencia.json()
    assert UUID(comprovante["id"]).version == 4
    assert comprovante["origem"] == "conta-a"
    assert comprovante["destino"] == "conta-b"
    assert comprovante["valor_centavos"] == valor
    assert comprovante["moeda"] == "BRL"


@then(parsers.parse("os saldos finais são {origem:d} e {destino:d} centavos"), target_fixture="saldos_finais")
def verificar_saldos_finais(api, tokens, origem, destino):
    saldos = consultar_saldos(api, tokens)
    assert saldos == (origem, destino)
    return saldos


@then("o saldo total das duas contas permanece igual ao inicial")
def verificar_conservacao_do_saldo(saldos_iniciais, saldos_finais):
    assert sum(saldos_finais) == sum(saldos_iniciais)


@then(
    parsers.parse("a API recusa com {status:d} e detalhe '{erro}' sem alterar os saldos")
)
def verificar_rejeicao_sem_efeito(api, tokens, saldos_iniciais, resposta_transferencia, status, erro):
    assert resposta_transferencia.status_code == status
    assert resposta_transferencia.json() == {"detail": erro}
    assert consultar_saldos(api, tokens) == saldos_iniciais
