# Testes de caixa-branca: instruções e ramos

Este guia apresenta duas técnicas de teste baseadas na estrutura interna do código, usando o módulo `banking_api.main` como objeto de teste.

## Teste de instruções

O teste de instruções verifica quais instruções executáveis foram percorridas pela suíte. A cobertura de instruções é a proporção de instruções executadas em relação às instruções executáveis incluídas na medição.

Ela ajuda a encontrar trechos sem execução, mas não demonstra que todos os resultados possíveis de uma decisão foram percorridos.

## Teste de ramos

O teste de ramos observa os resultados das decisões no código. Para uma condição `if`, isso significa exercitar os resultados verdadeiro e falso. Para exceções, significa também percorrer os caminhos em que a exceção é tratada e aqueles em que a execução segue normalmente.

Exemplo do serviço:

```python
if publicador is not None and id_transferencia == id_novo:
    try:
        despachar_lote(...)
    except psycopg.Error:
        logger.warning(...)
```

Os testes comparam cenários sem publicador, publicação habilitada, repetição idempotente e falha no despacho. A falha no envio do evento não deve transformar uma transferência já confirmada em erro HTTP.

## Como gerar o relatório

O workflow da API executa pytest-cov sobre `banking_api.main`, habilitando cobertura de ramos:

```bash
python -m pytest banking_api/tests -q \
  --cov=banking_api.main \
  --cov-branch \
  --cov-report=term-missing \
  --cov-report=xml:reports/coverage.xml \
  --cov-report=html:reports/coverage-html
```

No resumo do pytest, confira instruções, ramos, ramos parciais e a porcentagem total combinada. O artefato `banking-api-coverage` do GitHub Actions inclui os relatórios XML e HTML.

## Evidências no projeto

- `test_listagem_de_contas_proprias_sem_registro_retorna_lista_vazia` percorre o tratamento de `ContaNaoEncontrada` na listagem.
- `test_falha_ao_despachar_evento_preserva_resposta_da_transferencia` percorre o tratamento de falha na outbox depois da transferência confirmada.
- Os testes de autorização, validação, idempotência, integridade e Kafka exercitam os demais caminhos de sucesso e rejeição de `main.py`.

## Como interpretar

- **Cobertura de instruções** mostra se uma instrução foi executada.
- **Cobertura de ramos** mostra se os resultados das decisões foram percorridos.
- Uma porcentagem não prova ausência de defeitos, nem substitui a verificação das regras e dos resultados.
- Cobertura de ramos não é a mesma coisa que cobertura de todas as combinações de condições ou de todos os caminhos possíveis.

O objetivo é usar o relatório para localizar caminhos sem evidência e orientar novos testes, não perseguir 100% sem considerar o risco e a relevância do código.

## Exercício

**Pergunta:** se um teste executa a linha do `if`, mas só percorre o resultado verdadeiro, já há cobertura completa do ramo?

**Resposta:** não. A instrução foi executada, mas falta percorrer o resultado falso da decisão.

## Referência

- [ISTQB CTFL v4.0.1, seção 4.3 — White-box Test Techniques](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf)
