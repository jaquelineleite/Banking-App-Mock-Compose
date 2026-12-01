# Tabela de decisão e teste de transição de estados

Este guia mostra duas técnicas de análise e projeto de testes usando regras de transferência e a outbox Kafka do laboratório bancário.

## 1. Teste de tabela de decisão

Uma tabela de decisão organiza condições e resultados por regra. Cada coluna representa uma combinação que deve produzir uma ação. “—” significa que a condição não muda o resultado daquela regra: por exemplo, quando o token já é inválido, saldo e valor não precisam ser avaliados para decidir o status da requisição.

### Regras da transferência

| Condição ou resultado | R1 | R2 | R3 | R4 | R5 | R6 | R7 |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| C1 — Token válido? | Não | Sim | Sim | Sim | Sim | Sim | Sim |
| C2 — Origem pertence ao titular? | — | Não | Sim | Sim | Sim | Sim | Sim |
| C3 — Destino existe? | — | — | Não | Sim | Sim | Sim | Sim |
| C4 — Origem e destino são diferentes? | — | — | — | Não | Sim | Sim | Sim |
| C5 — Valor dentro do contrato (1 a 1.000.000.000)? | — | — | — | — | Não | Sim | Sim |
| C6 — Saldo suficiente? | — | — | — | — | — | Não | Sim |
| **Resultado esperado** | **401** | **404** | **404** | **409** | **422** | **409** | **201** |
| **Efeito nos saldos** | Sem alteração | Sem alteração | Sem alteração | Sem alteração | Sem alteração | Sem alteração | Débito e crédito |

A ordem deixa claras as condições que decidem a resposta. O caso R5 verifica a validade do contrato; R6 demonstra que um valor dentro do contrato ainda pode exceder o saldo; R7 mostra uma transferência aprovada. Os sete exemplos estão automatizados em `test_tabela_decisao_da_transferencia`, cada qual com o identificador R1–R7.

### Como revisar a tabela

1. Confirme quais regras de negócio e validações entram no escopo.
2. Liste condições que possam alterar a decisão.
3. Defina os resultados e efeitos esperados.
4. Crie uma coluna por combinação relevante, usando “—” quando uma condição for irrelevante para a decisão.
5. Confira que cada regra da tabela tem um teste com resultado e estado financeiro verificados.

## 2. Teste de transição de estados

Teste de transição de estados verifica se o sistema reage corretamente a eventos que movem um objeto entre estados. Na outbox, um evento fica pendente até ser publicado ou até esgotar o limite de tentativas. O estado vem acompanhado do número de tentativas, que faz parte da regra.

```mermaid
stateDiagram-v2
    [*] --> Pendente
    Pendente --> Publicado: Kafka confirma
    Pendente --> Pendente: falha antes da 3ª tentativa
    Pendente --> DLQ: falha na 3ª tentativa
    Publicado --> Publicado: novo despacho não seleciona
    DLQ --> DLQ: novo despacho não seleciona
```

### Modelo e cobertura

| Estado inicial | Evento/condição | Estado final esperado | Evidência automatizada |
| --- | --- | --- | --- |
| Pendente, 0 tentativas | Kafka confirma na primeira tentativa | Publicado, 1 tentativa | Cenário “Uma transferência confirmada gera um evento” |
| Pendente, 1 tentativa | Próxima tentativa falha | Pendente, 2 tentativas | Cenário “O evento permanece disponível para análise após esgotar as tentativas” |
| Pendente, 2 tentativas | Terceira tentativa falha | DLQ, 3 tentativas | Mesmo cenário; confirma o registro na DLQ |
| Pendente, 1 tentativa | Broker volta e confirma na repetição | Publicado, 2 tentativas | Cenário “Uma transferência confirmada recupera o evento quando o Kafka volta” |
| Publicado | Novo despacho | Continua publicado; nenhuma linha selecionada | A recuperação confirma que a segunda chamada a `despachar_lote` retorna zero |
| DLQ | Novo despacho | Continua em DLQ; nenhuma linha selecionada | Cenário de esgotamento confirma que a quarta chamada retorna zero |

O critério usado aqui é **cobertura de todas as transições do modelo**: cada transição válida na tabela tem uma evidência. Os testes conferem estado e tentativas no PostgreSQL; testar apenas o status HTTP não comprovaria o ciclo de vida da outbox.

A implementação limita a três tentativas. Se esse limite mudar, atualize o modelo e os casos de teste juntos. O modelo também não afirma que eventos publicados não podem ser duplicados em toda condição de falha: a auditoria do projeto registra que uma falha entre a confirmação do Kafka e o commit da outbox pode causar duplicidade.

## 3. Exercícios de revisão

**Tabela de decisão:** o que deve acontecer se o token for válido, a origem pertencer ao titular, o destino existir, a origem e o destino forem diferentes, o valor estiver no contrato e o saldo for insuficiente?

**Resposta:** a regra R6 se aplica: HTTP 409, erro `saldo_insuficiente` e nenhum débito ou crédito.

**Transição de estado:** o que deve acontecer quando a outbox está em DLQ e um lote de despacho é executado novamente?

**Resposta:** o registro continua em DLQ. O despachante seleciona apenas registros pendentes, portanto não tenta publicar o evento de novo.

## Referência

- [ISTQB Certified Tester Foundation Level, syllabus v4.0.1, capítulo 4](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf)
