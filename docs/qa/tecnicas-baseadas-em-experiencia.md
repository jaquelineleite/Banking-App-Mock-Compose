# Técnicas baseadas em experiência

Este guia aplica error guessing, teste exploratório e checklist à transferência entre contas da API de laboratório. A suíte automatizada cobre um palpite de falha de autenticação; o charter exploratório e a lista de verificação organizam sondagens adicionais sem apresentar sessões manuais ainda não realizadas como evidência.

## Error guessing

Error guessing usa conhecimento do domínio, defeitos anteriores e pontos frágeis da implementação para escolher onde procurar falhas. Neste fluxo, hipóteses úteis incluem esquema de autenticação incorreto, credencial incompleta, corpo inválido, combinações de erros e rejeições que alterem saldo indevidamente.

O teste automatizado `test_rejeita_esquema_ou_credencial_malformada` cobre três entradas (`Basic`, esquema desconhecido e `Bearer` sem credencial). Para cada uma, verifica `401`, o desafio `WWW-Authenticate: Bearer` e a preservação dos dois saldos. Os casos já existentes para token ausente/inválido, conta fora do escopo, destino inexistente, mesma conta, saldo insuficiente e valores inválidos continuam sendo evidências complementares.

## Charter de teste exploratório

**Missão:** encontrar respostas inesperadas, inconsistências de autenticação e efeitos financeiros em requisições inválidas ou em combinações de condições.

**Duração sugerida:** 30 minutos.

**Preparação:** usar a API local e o PostgreSQL de teste seguindo o [guia do laboratório](../../banking_api/README.md). Cada execução deve começar em esquema isolado com conta A em 10.000 centavos e conta B em 5.000 centavos. Usar somente tokens e dados fictícios.

**Explorar:**

- Variar o cabeçalho de autorização: ausente, credencial inválida, esquema Basic, esquema desconhecido e Bearer sem credencial.
- Combinar credencial inválida com JSON malformado, campos ausentes ou campos extras; observar qual erro prevalece e registrar se a política está definida.
- Tentar origem fora do escopo do token, conta de destino inexistente e origem igual ao destino.
- Comparar saldo exato com saldo insuficiente por um centavo; repetir com valor inválido e com valor acima do limite contratual.
- Reenviar uma transferência com a mesma chave de idempotência e, em seguida, com os mesmos dados e uma chave reutilizada para dados diferentes.
- Após cada rejeição, consultar as duas contas e verificar se os saldos e comprovantes permaneceram consistentes.

A exploração serve para aprender sobre o comportamento do sistema e ajustar os próximos testes. Quando a regra de precedência entre erros não estiver definida, registrar a observação e alinhar a regra antes de transformar a observação em uma expectativa automatizada.

## Checklist de transferência

- [ ] A chamada usa somente token fictício válido para o titular da origem.
- [ ] Token ausente, inválido ou em esquema malformado recebe `401` e anuncia Bearer.
- [ ] O titular do token não consegue transferir a partir de outra conta.
- [ ] Destino inexistente, mesma conta e saldo insuficiente são rejeitados com o erro esperado.
- [ ] Campos ausentes, extras, tipos inválidos, zero, negativo e valor acima do limite são rejeitados.
- [ ] A rejeição deixa os dois saldos e os comprovantes sem alteração.
- [ ] A aprovação confere status, comprovante, débito, crédito e conservação do total.
- [ ] Reenvio idempotente devolve o comprovante original sem duplicar o efeito.
- [ ] Dados, tokens e evidências não contêm informações reais ou segredos.

## Registro de sessão

Para cada sessão manual, anotar data, versão/commit, ambiente, dados usados, charter, sondagens realizadas, resultado observado, evidências, defeitos e testes de acompanhamento. Remover tokens e outros segredos dos registros. Um charter documentado não comprova execução: marcar a sessão como executada somente depois de concluir e registrar a exploração.

## Execução automatizada

Na raiz do repositório, com o PostgreSQL de teste configurado:

```bash
python -m pytest banking_api/tests/test_api.py -q
```

O caso automatizado de autenticação também roda na suíte da API do GitHub Actions.
