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
