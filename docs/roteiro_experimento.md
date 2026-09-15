# Roteiro do experimento

## Preparação

1. Iniciar PostgreSQL, API e dashboard com Docker Compose.
2. Aplicar as migrações e cadastrar o cenário de demonstração.
3. Conferir o caminho físico `LOCAL -> AREA_ACESSO -> PONTO_ACESSO -> LEITOR_RFID`.
4. Conferir pessoa, cartão, vínculo vigente, perfil, permissão, dia e horário.
5. Gerar a base sintética com semente fixa.
6. Registrar quantidade total, taxa de anomalias e distribuição por tipo de cenário.

## Treinamento e comparação

1. Separar treino, validação e teste sem misturar as partições.
2. Treinar Isolation Forest e LOF somente com eventos normais do treino.
3. Escolher um limiar independente para cada algoritmo usando a validação.
4. Avaliar ambos no mesmo conjunto de teste.
5. Registrar precisão, recall, F1, matriz de confusão e latência p95.
6. Selecionar o modelo com maior F1 e usar recall como desempate.

## Validação integrada

Execute casos que diferenciem autorização de anomalia:

| Caso | Regra tradicional | Resultado esperado da IA |
|---|---|---|
| Cartão válido, área permitida, 14h | `PERMITIDO` | Tendência a `NORMAL` |
| Cartão válido, mesma área, 3h15 | `PERMITIDO` | Tendência a `ANOMALO` e alerta |
| Cartão válido, área sem permissão | `NEGADO` | Evento ainda pode ser analisado |
| TAG desconhecida | `NEGADO`, `id_cartao = NULL` | Tentativa preservada para análise |
| Vínculo encerrado | `NEGADO` | Histórico da pessoa permanece intacto |

O segundo caso é essencial para demonstrar a contribuição do TCC: possuir autorização não
significa que todo comportamento seja normal.

Depois dos casos, envie um lote de eventos à API, capture telas do dashboard e da
documentação OpenAPI e discuta falsos positivos, falsos negativos, limitações da base
sintética e trabalhos futuros.

## Evidências geradas

- `data/synthetic_accesses.csv`: base usada no treinamento;
- `artifacts/training_report.json`: métricas completas dos dois modelos;
- `artifacts/models/*.joblib`: pipelines treinados;
- banco PostgreSQL: registros, análises e alertas usados na demonstração;
- dashboard: visualização dos eventos e alertas.

Também devem ser preservados como evidência:

- versão do algoritmo e limiar usados em cada análise;
- resultado e motivo da regra tradicional;
- score e classificação produzidos pela IA;
- tempo de processamento;
- cenário e semente usados para reproduzir o experimento.

## Comandos

```powershell
docker compose up --build -d
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/demo/seed
docker compose run --rm api python -m ml.train --rows 15000 --register
docker compose run --rm api python -m simulator.generate_events --api-url http://api:8000/api/v1 --count 200 --seed 42
docker compose run --rm api python -m pytest
```

Ao terminar, `docker compose down` encerra os containers preservando os dados persistidos.
