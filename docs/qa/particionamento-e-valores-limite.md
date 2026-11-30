# Particionamento de equivalência e análise de valores-limite

Este guia usa a rota `POST /transferencias` do laboratório bancário para praticar duas técnicas de caixa-preta. A rota recebe o valor em centavos inteiros; o contrato aceita valores de **1 a 1.000.000.000 centavos**, inclusive. Nos exemplos abaixo, a conta de origem começa com **10.000 centavos**.

## 1. Particionamento de equivalência

O particionamento de equivalência agrupa entradas que, de acordo com a regra, devem produzir comportamento semelhante. Em vez de testar cada valor possível, escolhemos um representante de cada partição relevante.

As partições dependem da regra e do estado inicial. Para este exemplo, fixamos o saldo em 10.000 centavos:

| Partição de valor | Regra | Representante | Resultado esperado |
| --- | --- | ---: | --- |
| Abaixo do mínimo permitido | valor < 1 | 0 | HTTP 422; saldos preservados |
| Dentro do domínio e coberto pelo saldo | 1 ≤ valor ≤ 10.000 | 250 | HTTP 201; débito e crédito de 250 |
| Dentro do domínio, mas acima do saldo | 10.000 < valor ≤ 1.000.000.000 | 15.000 | HTTP 409; saldos preservados |
| Acima do máximo permitido | valor > 1.000.000.000 | 1.000.000.001 | HTTP 422; saldos preservados |

Há uma regra de domínio e uma regra de negócio atuando juntas. Um valor pode ser válido para o contrato e, ainda assim, ser recusado por falta de saldo. Por isso, “valor válido” não significa sempre “transferência aprovada”.

Também particionamos o formato do campo: inteiro válido, campo ausente, nulo, decimal, texto, booleano e campo extra. A suíte já tem exemplos dessas classes em `test_transferencia_limites.py` e `test_api.py`.

## 2. Análise de valores-limite

A análise de valores-limite concentra os testes nas bordas entre partições, onde erros de comparação como `<` versus `<=` são comuns. Para cada limite numérico, uma seleção de três valores usa o imediatamente abaixo, o limite e o imediatamente acima.

| Limite investigado | Abaixo | No limite | Acima |
| --- | ---: | ---: | ---: |
| Mínimo do contrato: 1 | 0 | 1 | 2 |
| Saldo inicial: 10.000 | 9.999 | 10.000 | 10.001 |
| Máximo do contrato: 1.000.000.000 | 999.999.999 | 1.000.000.000 | 1.000.000.001 |

A resposta esperada muda conforme a regra que cruza a borda. No limite do saldo, por exemplo, a transferência de 10.000 centavos é aceita; 10.001 centavos está dentro do limite do contrato, mas deve ser recusada por saldo insuficiente. Já 1.000.000.001 excede o contrato e deve ser recusado como entrada inválida.

## 3. Como as técnicas aparecem nos testes

- `test_particoes_de_equivalencia_do_valor` usa representantes das quatro partições numéricas e verifica também o efeito sobre os saldos.
- `test_limites_de_valor` exercita as bordas do mínimo, do saldo disponível e do máximo.
- `test_payload_invalido_preserva_os_saldos` e `test_recusa_valores_fora_do_contrato` cobrem classes de formato e estrutura do payload.

Particionamento e valores-limite se complementam, mas respondem a perguntas diferentes: **quais grupos de comportamento existem?** e **em que pontos a resposta pode mudar?**

## 4. Exercício de revisão

**Pergunta:** com saldo inicial de 10.000 centavos, como classificar 50.000 centavos? Qual resposta esperar?

**Resposta:** é um valor dentro do domínio permitido pelo contrato, mas pertence à partição “dentro do domínio, acima do saldo”. A API deve retornar HTTP 409 e manter os saldos. Um valor acima de 1.000.000.000 pertence a outra partição e deve retornar HTTP 422.

## Execução

Com o ambiente da API preparado conforme o [guia do laboratório](../../banking_api/README.md), execute:

```bash
python -m pytest banking_api/tests/test_transferencia_limites.py banking_api/tests/test_api.py -q
```

## Referência

- [ISTQB Certified Tester Foundation Level, syllabus v4.0.1, capítulo 4](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf)
