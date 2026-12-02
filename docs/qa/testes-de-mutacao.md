# Testes de mutação

Testes de mutação avaliam a capacidade dos testes existentes de revelar defeitos introduzidos de propósito. A ferramenta altera pequenas partes do código, como uma comparação ou um valor, e executa os testes associados. Quando eles falham, o mutante foi detectado; quando passam, o mutante sobreviveu e precisa ser analisado.

## Escopo desta campanha

A configuração limita as mutações aos módulos `banking_api.main` e `banking_api.database`, que implementam autenticação, autorização, validações e movimentações financeiras. A seleção de testes usa a suíte `banking_api/tests`, incluindo casos de API, decisão, BDD, idempotência e concorrência.

O relatório não representa cobertura de mutação do aplicativo Android, do Kafka ou de todo o repositório. Ele mede somente o código e os testes configurados.

## Rodar localmente

Prepare o PostgreSQL de teste conforme o [guia da API](../../banking_api/README.md). Depois rode a suíte limpa antes da campanha:

```bash
python -m pip install -r banking_api/requirements-test.txt
python -m pytest banking_api/tests -q
mutmut run
mutmut results
```

A versão do mutmut está fixada em `banking_api/requirements-test.txt`; a seleção de módulos e testes fica em `setup.cfg`. O cache local fica em `.mutmut-cache/`, ignorado pelo Git.

## Ler e tratar os resultados

- **Killed:** um teste falhou ao executar o código mutado; a suíte detectou aquela alteração.
- **Survived:** os testes associados passaram; inspecione a alteração e decida se falta uma asserção relevante ou se o mutante é equivalente para o comportamento observado.
- **No tests, timeout ou suspicious:** não contam como mutante detectado; precisam de investigação antes de interpretar a campanha.

Consulte o diff de cada mutante sobrevivente. Para uma lacuna real, escreva um teste que observe o comportamento de negócio e rode novamente a campanha. Registre mutantes equivalentes e o motivo de não haver uma expectativa observável para eles. Não trate a porcentagem isolada como prova de qualidade nem persiga 100% sem avaliar o risco.

O GitHub Actions executa a campanha depois da regressão e da performance. Os logs e a saída de `mutmut results`, com os sobreviventes, são publicados no artefato `banking-api-mutation`. Sobreviventes são evidências para revisão, não falhas automáticas: o projeto ainda não definiu um limite com base em resultados classificados.

## Referência

- [Documentação oficial do mutmut](https://mutmut.readthedocs.io/en/latest/), incluindo configuração, seleção de código e análise dos resultados.
