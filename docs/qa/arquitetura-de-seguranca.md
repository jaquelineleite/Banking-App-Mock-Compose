# Arquitetura de segurança do Banking App

A base original auditada foi `8851dfb`. O P0-08 acrescenta autenticação OIDC à API de laboratório. O escopo inclui o app Android e contas e dados fictícios.

## Fronteiras e controles implementados

| Componente | Controle e evidência |
|---|---|
| Android | Os repositórios de login, cadastro e OTP são simulados. O bloqueio local utiliza PIN e oferece integração biométrica quando disponível. As preferências protegidas usam `EncryptedSharedPreferences`. [Módulo de dados](../../app/src/main/java/by/alexandr7035/banking/core/di/data/DataModule.kt) · [Bloqueio local](../../app/src/main/java/by/alexandr7035/banking/data/app_lock/AppLockRepositoryImpl.kt) |
| API FastAPI | No modo `lab`, o servidor associa dois tokens Bearer estáticos a duas contas fictícias. A inicialização exige valores distintos e com formato válido. A comparação usa `compare_digest`. Credenciais ausentes ou inválidas recebem `401` com desafio Bearer. No modo `oidc`, a API verifica JWT RS256, emissor, audiência e expiração e resolve o titular pelo `sub`. [Implementação](../../banking_api/auth.py) |
| Segregação de contas | A listagem retorna a conta autenticada. A consulta de outra conta recebe `404`. Numa transferência, a identidade autenticada deve corresponder à origem. O destino pode ser outra conta válida. O contrato rejeita propriedades extras na entrada. [Rotas e modelos](../../banking_api/main.py) · [Teste de segregação](../../banking_api/tests/test_autorizacao_de_contas.py) |
| PostgreSQL | A operação de transferência mantém débito, crédito e comprovante na mesma transação. A chave de idempotência é opcional e tem escopo por conta de origem. A API retorna erro genérico quando o armazenamento falha. [Persistência](../../banking_api/database.py) · [API](../../banking_api/main.py) |
| Kafka e outbox | Com o broker configurado, o registro de publicação é gravado na mesma transação da transferência. O evento contém ID, conta de origem, valor e moeda. A publicação pode repetir e exige deduplicação do efeito no consumidor. [Despacho](../../banking_api/outbox.py) · [Contrato](../../banking_api/contratos/transferencia.confirmada.v1.json) |

O bloqueio do Android protege a sessão local do demonstrador. A identidade da API é resolvida pelo token recebido em cada requisição. A revisão não encontrou vínculo entre o desbloqueio Android e a emissão de credenciais da API.

## Credenciais e evidências

- **API:** configure os tokens e o DSN por variáveis de ambiente, conforme o [guia técnico](../../banking_api/README.md). Restrinja o acesso ao ambiente do processo. Mantenha credenciais fora de logs, JUnit e capturas de tela.
- **Android:** o Gradle carrega a configuração de assinatura de `keystore.properties`. Esse arquivo e os arquivos locais de ambiente são ignorados pelo Git. Revise também os valores de demonstração usados pelos mocks em `src/main` ao definir a distribuição do APK. [Gradle](../../app/build.gradle.kts) · [Arquivos ignorados](../../.gitignore)
- **CI:** o workflow executa testes com serviços de laboratório e gera relatórios de evidência. A credencial derivada da execução serve ao PostgreSQL descartável do job. Evite reutilizá-la em outros ambientes. [Workflow](../../.github/workflows/banking-api-tests.yml)
- **Cobertura:** há testes de token inválido ou ausente e de configuração, isolamento entre titulares nos dois sentidos e rejeição de campo inesperado com saldos preservados. [Autenticação](../../banking_api/tests/test_api.py) · [Autorização](../../banking_api/tests/test_autorizacao_de_contas.py) · [Contrato de entrada](../../banking_api/tests/test_owasp_api_top10.py)

## Riscos residuais e evolução

| Risco ou limitação | Estado na base auditada | Melhoria futura |
|---|---|---|
| Ciclo de vida de credenciais | O Keycloak emite tokens com validade curta e escopos. A API valida localmente esses tokens até a expiração. O modo `lab` mantém tokens estáticos. | Definir políticas de concessão por perfil, revogação e provisionamento de identidades para produção. |
| Exposição de serviços e consumo de recursos | O ambiente é de laboratório. Os limites do modelo de entrada cobrem valor e comprimento de campos. Rate limiting, limite total de corpo e configuração de TLS de produção ficam fora das evidências atuais. | Definir controles de borda e testar seus limites em ambiente isolado. |
| Segurança de infraestrutura e dados | Os testes exercitam o comportamento da aplicação. As evidências atuais não demonstram isolamento de uma implantação real, segregação de papéis PostgreSQL nem controles de acesso do broker. | Revisar permissões de serviço, política de logs, configuração de rede e retenção antes de implantar. |
| Segurança mobile | PIN, biometria e preferências protegidas são controles locais de laboratório. A inspeção do APK release e a avaliação de segurança do dispositivo ficaram fora desta entrega. | Verificar o artefato de release, a presença de mocks e o comportamento dos controles no dispositivo. |

A [matriz OWASP da API](owasp-api-top-10-test-matrix.md) reúne a cobertura por risco. O [runbook](runbook.md) descreve diagnóstico e recuperação. Os [ADRs](../adr/README.md) registram as decisões de arquitetura.
