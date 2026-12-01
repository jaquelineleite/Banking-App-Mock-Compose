# language: pt
Funcionalidade: Transferência entre contas de laboratório

  @CA-TRF-01
  Cenário: Transferência autorizada registra comprovante e conserva o saldo
    Dado que a conta A tem 10000 centavos e a conta B tem 5000 centavos
    Quando transfiro 250 centavos da conta A para a conta B
    Então o comprovante confirma a origem, o destino e 250 centavos em BRL
    E os saldos finais são 9750 e 5250 centavos
    E o saldo total das duas contas permanece igual ao inicial

  @CA-TRF-02
  Cenário: Transferência do saldo disponível exato
    Dado que a conta A tem 10000 centavos e a conta B tem 5000 centavos
    Quando transfiro 10000 centavos da conta A para a conta B
    Então o comprovante confirma a origem, o destino e 10000 centavos em BRL
    E os saldos finais são 0 e 15000 centavos
    E o saldo total das duas contas permanece igual ao inicial

  @CA-TRF-03
  Cenário: Transferência acima do saldo é recusada sem movimentação
    Dado que a conta A tem 10000 centavos e a conta B tem 5000 centavos
    Quando transfiro 10001 centavos da conta A para a conta B
    Então a API recusa com 409 e detalhe 'saldo_insuficiente' sem alterar os saldos

  @CA-TRF-04
  Cenário: Titular não transfere a partir de outra conta
    Dado que a conta A tem 10000 centavos e a conta B tem 5000 centavos
    Quando titular da conta B tenta transferir 250 centavos da conta A para a conta B
    Então a API recusa com 404 e detalhe 'conta_nao_encontrada' sem alterar os saldos
