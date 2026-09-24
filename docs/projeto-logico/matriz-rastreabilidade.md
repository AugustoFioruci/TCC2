# Matriz de rastreabilidade

A matriz liga requisitos, casos de uso, classes e evidências. Ela permite demonstrar que os
diagramas não foram criados de forma isolada.

## 1. Núcleo operacional implementado

| Requisito | Caso de uso | Classes principais | Evidência no protótipo |
|---|---|---|---|
| RF07–RF08 | UC04, UC05 | `LeitorRFID`, `PontoAcesso`, `AreaAcesso` | `app/schemas/contracts.py`, `app/services/rules.py` |
| RF09–RF11 | UC05 | `CartaoRFID`, `Pessoa`, `Vinculo`, `PerfilAcesso` | `app/services/rules.py`, testes de múltiplos vínculos |
| RF12 | UC05 | `PermissaoAcesso`, `PermissaoDia`, estrutura física | `app/services/rules.py`, `tests/test_access_rules.py` |
| RF13–RF15 | UC06 | `RegistroAcesso`, `CartaoRFID`, `LeitorRFID` | `app/services/access_service.py`, teste de TAG desconhecida |
| RF16–RF18 | UC07 | `RegistroAcesso`, `ModeloDeteccao`, `AnaliseModelo` | `app/services/features.py`, `app/services/model_registry.py` |
| RF19 | UC08 | `AnaliseModelo`, `Alerta` | `app/services/access_service.py`, teste de alerta anômalo |
| RF20 | UC09 | `RegistroAcesso`, `AnaliseModelo` | `GET /api/v1/accesses` |
| RF21 | UC09, UC10 | `Alerta`, `AnaliseModelo` | `GET /api/v1/alerts`, `PATCH /api/v1/alerts/{id}/status` |
| RF22 | UC09 | Classes de evento e IA | `GET /api/v1/stats`, `dashboard/app.py` |
| RF23 | UC11 | `ModeloDeteccao` | `ml/dataset.py`, `ml/train.py` |
| RF24–RF25 | UC04, UC09 | Domínio completo | `app/services/seed.py`, `GET /health` |

## 2. Cadastros suportados pelo domínio

| Requisito | Caso de uso | Classes | Limite atual |
|---|---|---|---|
| RF01–RF04 | UC01 | `Pessoa`, `Vinculo`, `CartaoRFID`, `UnidadeOrganizacional` | Persistência existe, mas não há CRUD administrativo. |
| RF05 | UC02 | `Local`, `AreaAcesso`, `PontoAcesso`, `LeitorRFID` | Configuração ocorre por seed ou banco. |
| RF06 | UC03 | `PerfilAcesso`, `PermissaoAcesso`, `PermissaoDia` | Configuração ocorre por seed ou banco. |

## 3. Extensões para implantação

| Requisito | Caso relacionado | Situação |
|---|---|---|
| RF26–RF27 | UC01–UC03, UC09–UC11 | Autenticação, papéis e auditoria administrativa planejados. |
| RF28–RF29 | UC01 | Detalhamento de visita e prestadora planejado. |
| RF30 | UC07 | Fila ou comando idempotente de reprocessamento planejado. |
| RF31 | UC04 | Integração com porta/catraca física planejada. |

## 4. Lacunas de consistência identificadas

Estas lacunas não impedem o experimento, mas devem ser tratadas antes de uma implantação:

- a classe lógica exige de um a sete dias por permissão, enquanto o banco atual ainda
  permite uma permissão sem dias;
- a regra de áreas do mesmo ponto pertencerem ao mesmo local é verificada durante o acesso,
  não por uma restrição do banco;
- a janela de repetição é configurável, mas o texto do motivo menciona “60 segundos”;
- o filtro de estado do alerta aceita texto livre na consulta;
- mais de um modelo pode ser marcado ativo manualmente, embora o treinamento ative somente
  o vencedor;
- não há reprocessamento automático de eventos que ficaram sem análise.

## 5. Testes de aceitação recomendados

| Teste | Requisito validado |
|---|---|
| TAG conhecida, vínculo e permissão válidos | RF07–RF15 |
| TAG desconhecida preservada com cartão nulo | RF13–RF14 |
| Dois vínculos ativos com permissões diferentes | RF10–RF12 |
| Troca de cartão mantendo histórico | RF04 |
| Horário diurno, turno noturno e área fechada | RF12 |
| Saída para ambiente externo | RN15 |
| Modelo normal e modelo anômalo | RF16–RF19 |
| Falha do artefato de IA após o primeiro `COMMIT` | RF16, RNF02–RNF03 |
| Consulta, filtro e mudança de estado do alerta | RF20–RF22 |
| Treinamento repetido com a mesma semente | RF23, RNF10 |

