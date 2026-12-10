# Matriz de testes — OWASP API Security Top 10 (2023)

Esta matriz relaciona os dez riscos do OWASP API Security Top 10 com a API bancária de laboratório. Ela orienta a seleção de testes; não representa uma certificação nem uma auditoria de segurança completa.

## Escopo e evidência atual

A API de laboratório tem duas contas fictícias, autenticação Bearer vinculada a cada conta, consulta de saldo e transferência. Os testes usam PostgreSQL de teste com esquema isolado por caso.

| ID | Risco OWASP | Verificação de teste para este contexto | Situação e evidência |
| --- | --- | --- | --- |
| API1 | Broken Object Level Authorization (BOLA) | Com o token da conta A, tentar listar, consultar e movimentar a conta B; conferir resposta de acesso negado e ausência de mudança nos saldos. Repetir no sentido inverso. | **Coberto.** `test_autorizacao_de_contas.py` verifica as duas direções, resposta indistinguível para conta fora do escopo ou inexistente e saldos preservados. |
| API2 | Broken Authentication | Enviar requisições sem token e com token inválido; conferir `401`, desafio Bearer e ausência de movimentação. Recusar tokens ausentes, malformados ou repetidos na configuração. | **Coberto no laboratório.** `test_api.py::test_requer_token_valido` e `test_configuracao_recusa_tokens_ausentes_ou_iguais`. O modo OIDC cobre assinatura, expiração, emissor, audiência e tipo de token em `test_oidc.py`. Revogação imediata e gestão de sessões de produção permanecem fora da cobertura. |
| API3 | Broken Object Property Level Authorization | Tentar incluir campos extras no corpo, alterar propriedades de saldo/identidade e conferir que o contrato rejeita a entrada ou não expõe propriedades indevidas. | **Parcial.** `test_owasp_api_top10.py::test_rejeita_propriedade_de_saldo_no_corpo_sem_mover_dinheiro` verifica que `saldo_centavos` no payload recebe `422` e não movimenta valores. Ainda não há endpoint de atualização de conta para testar mass assignment nem teste de autorização de propriedades retornadas. |
| API4 | Unrestricted Resource Consumption | Verificar limites de tamanho de corpo e campos, limites de valor e comportamento sob carga; conferir que a API não degrada nem altera saldos indevidamente. | **Parcial.** O contrato limita valores e comprimentos de campos, e há teste de performance de laboratório. Não há limite de taxa ou de tamanho de requisição configurado; não afirmar proteção contra DoS. |
| API5 | Broken Function Level Authorization | Para cada função/rota, verificar que o token só aciona operações permitidas ao seu perfil e que funções administrativas não ficam disponíveis para titulares comuns. | **Cobertura parcial.** O modo OIDC diferencia leitura e transferência por escopo. `test_oidc.py` verifica a resposta `403` e o contrato OpenAPI. A API mantém apenas o perfil de titular e não oferece funções administrativas. |
| API6 | Unrestricted Access to Sensitive Business Flows | Exercitar transferências válidas, inválidas, concorrentes e repetidas; verificar limites de negócio e integridade financeira. Avaliar controles contra automação abusiva em um ambiente isolado. | **Parcial.** Existem testes de transferência, idempotência, concorrência e integridade financeira. Não há limite de frequência nem controle anti-automação; esses controles precisam ser definidos antes de alegar cobertura. |
| API7 | Server Side Request Forgery (SSRF) | Se a API passar a buscar URLs fornecidas pelo usuário, testar destinos internos, loopback, endereços link-local, redirects e resolução DNS; conferir bloqueio de destinos não permitidos. | **Não aplicável.** Não há rota que aceite URL nem cliente HTTP de saída no fluxo bancário atual. Reavaliar se surgir integração ou importação por URL. |
| API8 | Security Misconfiguration | Conferir configuração de produção, CORS, headers, TLS no proxy, exposição de erros, segredos, modo debug e dependências. | **Parcial.** A inicialização exige tokens distintos e com formato válido, e erros do banco não expõem detalhes internos na resposta. CORS, TLS e headers de produção dependem da infraestrutura e ainda não são verificados aqui. |
| API9 | Improper Inventory Management | Comparar rotas e versões implantadas com o OpenAPI; procurar endpoints de debug ou versões obsoletas expostas. | **Parcial.** `test_api.py::test_openapi_documenta_seguranca_limites_e_respostas` confere o contrato das rotas atuais. Não existe inventário de hosts, versões implantadas ou ambientes neste repositório. |
| API10 | Unsafe Consumption of APIs | Para cada integração externa, simular respostas inválidas, lentas, inesperadas ou maliciosas; verificar validação, timeout e tratamento sem comprometer dados ou segredos. | **Não aplicável ao fluxo HTTP da API.** O serviço não consome APIs HTTP de terceiros. Kafka é uma integração de mensageria; seus testes de contrato e recuperação não substituem testes de consumo seguro de APIs externas. |

## Critério de leitura

- **Coberto** significa que há teste automatizado identificável para o comportamento descrito no escopo do laboratório.
- **Parcial** indica que existem controles ou testes relacionados, mas falta parte do cenário ou a verificação depende de infraestrutura.
- **Não aplicável** descreve uma funcionalidade ausente no serviço atual; não significa que o risco foi testado e eliminado.

A matriz deve ser revisada quando rotas, perfis, integrações ou ambientes implantados mudarem. Casos não aplicáveis podem virar testes quando o produto passar a ter a funcionalidade correspondente.

## Referência

- [OWASP API Security Top 10 — edição 2023](https://api-security.owasp.org/editions/2023/en/0x11-t10/)
