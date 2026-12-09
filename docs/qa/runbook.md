# Runbook operacional do Banking App

## API, banco e mensageria

Na raiz do projeto, use Python 3.12 e um ambiente virtual. Siga a [configuração local da API](../../banking_api/README.md) para criar PostgreSQL de laboratório, aplicar migrações e configurar o broker. Aponte `BANKING_TEST_DATABASE_URL` para o banco de teste dedicado e confirme o endpoint anunciado pelo Kafka antes de configurar `BANKING_TEST_KAFKA_BOOTSTRAP_SERVERS`. O processo da API usa variáveis próprias para banco, broker e tokens.

```bash
python -m pip install -r banking_api/requirements-test.txt
python -m pytest banking_api/tests -q --junitxml=reports/banking-api-junit.xml
python -m pytest banking_api/tests/performance_api.py -q -s --junitxml=reports/banking-api-performance.xml
```

Execute cada comando em ambiente descartável de teste, com seus serviços disponíveis. Para os cenários Android, siga o [guia mobile](../../qa_mobile/README.md). No Windows, valide primeiro `adb devices`, o pacote do APK e o servidor Appium. Use o relatório HTML e o log do Appium para investigar sessão, foco ou sincronização da interface.

## Diagnosticar e recuperar

| Sintoma | Ação |
|---|---|
| Erro de conexão com PostgreSQL | Confirme porta, banco e credencial do DSN de teste sem imprimir o valor. Confira o estado e os logs do container antes de repetir a suíte. |
| Timeout com Kafka | Confira porta publicada e endpoint anunciado pelo broker. Compare o endpoint com o configurado no processo que falhou. |
| Transferência confirmada e evento pendente | Correlacione ID do comprovante e estado da outbox. Em ambiente de laboratório, com o DSN da API configurado, rode `python -m banking_api.outbox --status`. Depois de restabelecer Kafka, rode `python -m banking_api.outbox` para tentar publicar um lote pendente. Confira novamente o estado e o evento consumido. |
| Registro em DLQ | Preserve ID, logs e número de tentativas. O despachante normal seleciona registros pendentes. A recuperação de registros em DLQ exige análise e procedimento específico. |
| CI vermelho | Abra o primeiro passo com erro no [workflow](../../.github/workflows/banking-api-tests.yml). Consulte os artefatos JUnit, cobertura, performance ou mutação conforme a etapa. Confira o Quality Gate para o resultado do job dependente. |

Ao investigar evento atrasado, preserve a transferência original. Republicação pode produzir duplicatas Kafka e o consumidor precisa lidar com essa possibilidade. Para reverter código já integrado, proponha um PR de reversão e valide migrações e compatibilidade em banco isolado antes de reutilizar dados existentes. Registre commit, comprovante, estado e logs redigidos. Consulte os [ADRs](../adr/README.md) para o contexto da outbox.

## Inicialização e evidências locais

Consulte o [guia da API](../../banking_api/README.md) para provisionar PostgreSQL 16, configurar os tokens de laboratório e iniciar o Kafka quando o fluxo de eventos estiver em teste. Em um terminal com as variáveis da API já configuradas, aplique as migrações e inicie o serviço. O exemplo usa a porta 3000 para a execução no Codex.

```bash
python -m banking_api.database
python -m uvicorn banking_api.main:create_app --factory --host 127.0.0.1 --port 3000
```

Em outro terminal, confirme o contrato com `curl -fsS http://127.0.0.1:3000/openapi.json`. Para o mobile, registre a versão do APK, o dispositivo, os logs do Appium e o resultado da suíte. Nas execuções de API, relacione o JUnit da sessão ao SHA e ao log do serviço. O CI publica separadamente `banking-api-junit`, `banking-api-coverage`, `banking-api-performance` e `banking-api-mutation` quando as respectivas etapas os geram. Se o Quality Gate falhar, confira o job que executa o pytest e identifique se a falha ocorreu ao subir os serviços, executar os testes ou validar evidências.

## Rede do Codex e resposta a incidentes

No ambiente Codex, acessos públicos do laboratório de IA apresentaram `EAI_AGAIN` e HTTP 403 no CONNECT do proxy. Esses sinais descrevem uma limitação de rede observada naquele fluxo. Para diagnosticar este projeto, identifique o destino real da falha: registro Docker, distribuição Gradle, dependência Python ou serviço do laboratório. Na etapa de pull, confira o log do daemon. Para Postgres e Kafka, teste prontidão e conectividade a partir do processo que falhou. Quando os serviços responderem, examine o status HTTP da API, o erro de banco ou o estado da outbox.

Em incidente de transferência, registre SHA, horário, identificador da operação e impacto. Preserve os logs redigidos e confirme se o comprovante foi persistido antes de qualquer retentativa. Se o comprovante existir, investigue o estado do evento correspondente seguindo o procedimento da outbox. Após a recuperação, confirme o estado da transferência e do evento e verifique novamente a suíte afetada. Em rollback, teste a versão anterior contra uma cópia restaurada do banco e verifique a compatibilidade do schema antes de apontar a aplicação para dados persistidos.

Para validar a configuração do Appium sem abrir uma sessão Android, instale `python -m pip install -r qa_mobile/requirements.txt` no ambiente de teste e rode `python -m pytest qa_mobile/unit -q`. A execução da interface requer também `adb`, um dispositivo ou emulador e o servidor Appium com o driver UiAutomator2.

## Operar o modo OIDC

Siga o [guia da API](../../banking_api/README.md#oauth-20-e-openid-connect-com-keycloak)
para iniciar o Keycloak e configurar as contas fictícias. Consulte
`docker compose -f banking_api/keycloak/compose.yml logs --tail 80 keycloak`
na mesma sessão que definiu a senha efêmera. Confira o emissor anunciado no
documento de descoberta e o acesso ao JWKS pelo processo da API.

Em `401`, verifique emissor, audiência, validade, tipo do token e vínculo
do titular. Em `403`, confira o escopo emitido. Em `503` com
`provedor_identidade_indisponivel`, verifique a conectividade ao JWKS.
Registre SHA, horário, rota e código retornado. Remova tokens e senhas
dos logs e relatórios. Após recuperar o serviço, obtenha um novo token e
repita a consulta da conta própria e as verificações de escopo e titular.
Para reverter a configuração no laboratório, reinicie o processo no modo
anterior autorizado. As migrações de dados da API permanecem as mesmas.
