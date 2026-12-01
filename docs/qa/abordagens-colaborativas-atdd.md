# Abordagens colaborativas e ATDD

Este material transforma regras da transferência em exemplos de aceite compartilháveis e executáveis. Os critérios estão versionados em Gherkin e ligados aos testes BDD e à matriz de rastreabilidade.

## Contexto de negócio

**História:** como titular de uma conta, quero transferir um valor para outra conta existente para movimentar meu saldo com segurança e receber um comprovante.

Antes de implementar ou alterar o fluxo, produto, desenvolvimento e QA podem discutir exemplos concretos e chegar a um entendimento comum sobre autorização, limites e efeitos financeiros. Neste repositório, os exemplos demonstram essa prática; a existência dos arquivos não significa que uma sessão com stakeholders externos ocorreu.

## Critérios de aceitação

| ID | Critério | Cenário executável |
| --- | --- | --- |
| CA-TRF-01 | Uma transferência autorizada para outra conta existente registra comprovante, debita a origem, credita o destino e conserva o total. | `Transferência autorizada registra comprovante e conserva o saldo` |
| CA-TRF-02 | A conta pode transferir todo o saldo disponível; após a operação, a origem fica com zero e o destino recebe o valor. | `Transferência do saldo disponível exato` |
| CA-TRF-03 | Uma tentativa um centavo acima do saldo disponível é recusada com `409 saldo_insuficiente`, sem alterar os saldos. | `Transferência acima do saldo é recusada sem movimentação` |
| CA-TRF-04 | O token de outra conta não autoriza a transferência a partir da conta de origem; a API retorna `404 conta_nao_encontrada` e não movimenta valores. | `Titular não transfere a partir de outra conta` |

Os exemplos completos estão em [`transferencia.feature`](../../banking_api/tests/features/transferencia.feature), com as implementações em [`test_transferencia_bdd.py`](../../banking_api/tests/test_transferencia_bdd.py). As tags `@CA-TRF-01` a `@CA-TRF-04` ligam os critérios aos cenários.

## Como usar o ATDD

1. Discutir a história e os exemplos com as pessoas envolvidas antes de alterar o comportamento.
2. Resolver dúvidas sobre status, mensagens, autorização e efeitos nos saldos.
3. Escrever os exemplos em linguagem de negócio e obter acordo sobre o resultado esperado.
4. Automatizar os exemplos como testes de aceitação.
5. Implementar ou ajustar o comportamento até que os exemplos passem.
6. Manter os critérios e os testes juntos quando a regra mudar.

Given/When/Then descreve o contexto, a ação e o resultado observável. O Gherkin melhora a conversa e deixa o acordo revisável; a execução automatizada verifica se o sistema continua atendendo aos exemplos.

## Rastreabilidade e validação

A matriz de QA registra o ID ATD-01, os quatro critérios e o arquivo de teste BDD. Execute apenas os cenários de aceitação na raiz do projeto, com PostgreSQL de teste configurado:

```bash
python -m pytest banking_api/tests/test_transferencia_bdd.py -q
```

A suíte usa contas e tokens fictícios em esquema PostgreSQL isolado. Os testes verificam status e comprovante da API, e consultam os saldos finais para validar débito, crédito, conservação do total e ausência de efeitos após rejeições.
