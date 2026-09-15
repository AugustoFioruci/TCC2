# Decisões técnicas do TCC2

## Arquitetura escolhida

O projeto usa um monólito modular em Python. Essa decisão reduz a complexidade operacional
e mantém o foco acadêmico na detecção de anomalias. A separação em módulos permite trocar o
simulador por leitores reais no futuro sem reescrever o restante da aplicação.

```text
Simulador RFID
      |
      v
API FastAPI -> autorização por regras -> REGISTRO_ACESSO
                                         |
                                         v
                                  ANALISE_MODELO -> ALERTA
                                         |
                                         v
                                     Streamlit
```

A autorização determinística e a análise comportamental são etapas independentes. A API
primeiro identifica a TAG, determina a área alcançada pelo leitor, verifica vínculos,
perfis, dias e horários e registra o resultado. A IA consome o evento já persistido e não
participa da decisão básica de abrir ou negar a passagem.

## Tecnologias

| Camada | Escolha | Justificativa |
|---|---|---|
| Linguagem | Python 3.11 | Versão já disponível no computador e compatível com o ecossistema científico |
| API | FastAPI + Pydantic | Validação tipada e documentação OpenAPI automática |
| Persistência | PostgreSQL 18 | Integridade relacional, índices e consultas analíticas |
| ORM | SQLAlchemy 2 | Mapeamento explícito do MER e compatibilidade com testes SQLite |
| Migrações | Alembic | Histórico reproduzível da estrutura do banco |
| Dados | NumPy + pandas | Geração, preparação e exportação da base sintética |
| Modelos | scikit-learn | Implementações consolidadas de Isolation Forest e LOF |
| Serialização | Joblib | Persistência dos pipelines treinados |
| Dashboard | Streamlit + Plotly | Demonstração rápida, filtros e gráficos interativos |
| Testes | pytest | Verificação automatizada da API e do gerador de dados |
| Ambiente | Docker Compose no Windows | Execução reproduzível de API, dashboard e PostgreSQL no computador usado no TCC |

## Decisões do modelo físico e institucional

- `PESSOA` guarda a identidade e não um papel fixo.
- `VINCULO` representa funcionário, terceirizado, estudante ou visitante, além de cargo,
  função, organização de origem, datas de vigência, unidade e perfil.
- Uma mudança de cargo, função, curso ou unidade cria um novo vínculo. O anterior é
  encerrado, preservando a auditoria.
- `UNIDADE_ORGANIZACIONAL` representa a estrutura administrativa, como departamento,
  curso ou setor.
- `LOCAL` representa a instalação física, como campus, hospital, prédio ou unidade
  industrial.
- `AREA_ACESSO` é uma região controlada dentro de um local e pode estar associada a uma
  unidade administrativa.
- `PONTO_ACESSO` representa porta, catraca, portão ou cancela entre duas áreas, ou entre
  uma área e o ambiente externo.
- `LEITOR_RFID` pertence ao ponto físico. Sua posição permite determinar o sentido do
  deslocamento sem gravar `id_area` novamente no evento.

Essa separação permite utilizar o mesmo modelo em uma faculdade ou em uma empresa sem
criar tabelas específicas para aluno, professor ou funcionário.

## Integridade e histórico

- Cada área pertence obrigatoriamente a um local físico.
- Um ponto de acesso precisa possuir ao menos área de origem ou de destino; quando ambas
  existirem, elas devem ser diferentes e pertencer ao mesmo local.
- Uma pessoa pode ter vários cartões históricos, mas no máximo um cartão ativo.
- O código da TAG e o identificador físico do leitor são únicos.
- `REGISTRO_ACESSO.id_cartao` aceita `NULL` para preservar tentativas feitas por TAGs
  desconhecidas; `codigo_tag_lido` guarda o valor efetivamente capturado.
- Os dias da permissão são normalizados em `PERMISSAO_DIA`, cuja chave primária é
  composta por `id_permissao` e `dia_semana`.
- A combinação `ANALISE_MODELO(id_acesso, id_modelo)` é única. Assim, um acesso pode ser
  comparado por vários modelos, mas não duas vezes pela mesma versão.
- Cada análise pode gerar no máximo um alerta.

## Decisões metodológicas

- base padrão: 15 mil eventos sintéticos;
- taxa inicial de anomalias: 8%;
- semente aleatória: 42;
- divisão: 60% treino, 20% validação e 20% teste;
- treino não supervisionado somente com a parcela normal do treino;
- seleção do limiar na validação;
- atributos comportamentais: horário, dia da semana, local/área habitual, nível de
  restrição e intervalo desde o acesso anterior;
- comparação no mesmo conjunto de teste;
- métricas: precisão, recall, F1, matriz de confusão e latência p95;
- critério de seleção: maior F1, usando recall como desempate, para equilibrar detecção e
  quantidade de falsos alertas;
- requisito operacional: processamento individual inferior a 2 segundos.

## Decisões de escopo

- O TCC2 usa um simulador; RFID físico fica como trabalho futuro.
- REST/JSON é suficiente para o protótipo; MQTT fica como evolução para hardware real.
- O modelo relacional representa pessoas, vínculos e permissões reais, mas o dashboard não
  pretende substituir um sistema corporativo completo de gestão de identidades.
- React, Kafka, Kubernetes e microsserviços não fazem parte do escopo.
- Somente o modelo selecionado fica ativo no processamento em tempo real, mas os resultados
  dos dois modelos permanecem registrados para a discussão acadêmica.
- A indisponibilidade do modelo ativo não pode impedir a autorização, negação ou gravação
  do evento; a análise pode ser retomada posteriormente.
