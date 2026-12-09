# Decisões de arquitetura da API bancária de laboratório

Estado registrado na base `0e259d2`. As alternativas são opções de desenho avaliadas nesta documentação.

## ADR 01 · Integridade e idempotência no PostgreSQL

**Contexto.** Uma transferência modifica duas contas. Chamadas concorrentes e reenvios precisam preservar os saldos e a identidade do comprovante.

**Alternativas.** Manter os saldos em memória, coordenar o acesso somente no processo da API ou usar uma transação no banco.

**Decisão e justificativa.** A operação bloqueia as contas por ordem de identificador no PostgreSQL. Débito, crédito e comprovante são gravados na mesma transação. Se houver chave de idempotência, a origem delimita o escopo. Um reenvio equivalente devolve o comprovante original, e uma divergência de destino ou valor gera conflito.

**Consequências e riscos.** As garantias sobrevivem à reinicialização da API. A contenção pode elevar a latência em contas disputadas. A idempotência depende de o cliente reenviar a chave, que é opcional.

**Evidências.** [Persistência](../../banking_api/database.py), [migração](../../banking_api/migrations/002_idempotencia.sql) e [testes concorrentes](../../banking_api/tests/test_concorrencia_bdd.py).

## ADR 02 · Outbox transacional com publicação Kafka

**Contexto.** O comprovante e o evento precisam permanecer correlacionáveis mesmo se o broker estiver indisponível.

**Alternativas.** Publicar diretamente antes da confirmação no banco, publicar após a confirmação sem registrar pendência ou usar outbox.

**Decisão e justificativa.** Quando existe publicador Kafka configurado, a transação grava a pendência de publicação junto com o comprovante. A API tenta despachar após a transação. O despachante limita o lote, usa `FOR UPDATE SKIP LOCKED` e atualiza o estado conforme a confirmação e a política de tentativas.

**Consequências e riscos.** A pendência é recuperável sem repetir débito e crédito. Uma interrupção entre a confirmação do broker e a atualização no banco pode causar republicação. A deduplicação do efeito no consumidor exige controle próprio.

**Evidências.** [Registro transacional](../../banking_api/database.py), [despachante](../../banking_api/outbox.py), [contrato](../../banking_api/contratos/transferencia.confirmada.v1.json) e [testes Kafka](../../banking_api/tests/test_eventos_kafka_bdd.py).

## ADR 03 · Identidade e segregação de contas na API de laboratório

**Contexto.** A API precisa exercitar isolamento por titular com configuração simples e determinística.

**Alternativas.** Usar uma credencial compartilhada, tokens distintos por conta ou integrar um provedor externo de identidade.

**Decisão e justificativa.** A API recebe dois tokens distintos pelas variáveis de ambiente e associa cada um a uma conta. A autorização filtra consultas e vincula a origem da transferência à conta autenticada. O teste de autorização usa diferentes identidades para verificar a segregação.

**Consequências e riscos.** A configuração permite validar acesso entre titulares. A gestão dos tokens depende do ambiente. OAuth 2.0, IdP, emissão e expiração de tokens são decisões futuras nesta base.

**Evidências.** [API](../../banking_api/main.py), [testes de autorização](../../banking_api/tests/test_autorizacao_de_contas.py) e [matriz OWASP](../qa/owasp-api-top-10-test-matrix.md).

## ADR 04 · Verificação de integração no GitHub Actions

**Contexto.** A validação da API precisa cobrir o comportamento real de PostgreSQL e Kafka e produzir evidências revisáveis.

**Alternativas.** Executar somente testes rápidos sem serviços ou incluir infraestrutura de teste na automação.

**Decisão e justificativa.** O workflow provisiona serviços de teste e executa regressão e performance com relatórios JUnit. As verificações de evidência ajudam a detectar execuções incompletas.

**Consequências e riscos.** O CI cobre as integrações da API no ambiente configurado. Desempenho depende da infraestrutura do runner. A validação da interface Android e do TalkBack tem evidências próprias.

**Evidências.** [Workflow](../../.github/workflows/banking-api-tests.yml) e [auditoria](../qa/auditoria-final.md).

## ADR 05 — OAuth 2.0 e vínculo de titular

**Contexto.** O ADR de tokens estáticos descreve o modo original de
laboratório. O P0-08 acrescenta um modo OIDC para verificar a emissão
e a validação de access tokens sem substituir os contratos dos demais testes.

**Decisão.** Usar Keycloak com Authorization Code e PKCE S256. A API valida
RS256 com JWKS do emissor configurado, audiência, expiração e tipo do token.
O `sub` é mapeado a uma conta por configuração da API. Cada operação exige
seu escopo e a regra de titular continua nas rotas. Os modos de autenticação
são selecionados na inicialização.

**Consequências.** O primeiro acesso depende da disponibilidade do JWKS.
As chaves são armazenadas temporariamente em cache. O modo de laboratório
continua disponível para a regressão existente. O realm local é descartável
e a API valida tokens localmente até a expiração. Consulte o
[guia de operação](../../banking_api/README.md#oauth-20-e-openid-connect-com-keycloak)
e os [testes com JWKS simulado](../../banking_api/tests/test_oidc.py).
