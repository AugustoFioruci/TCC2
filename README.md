# Sistema inteligente para controle de acesso RFID e detecção de anomalias

Protótipo do TCC2 de Augusto Fioruci Pinto. O sistema aplica regras tradicionais de
autorização, registra cada tentativa de acesso RFID e, em uma etapa separada, compara
Isolation Forest e Local Outlier Factor (LOF) para identificar comportamentos anômalos.
O modelo de dados possui 15 entidades e representa ambientes físicos reais, como
faculdades, empresas, hospitais, indústrias e prédios corporativos.

## Escopo do protótipo

- simulador de eventos RFID, sem dependência de hardware físico;
- API REST em FastAPI;
- banco relacional PostgreSQL;
- cadastro de pessoas com vínculos históricos, perfis e cartões;
- representação de locais, áreas, portas, catracas e leitores físicos;
- regras de perfil, área, dia e faixa de horário;
- registro de TAG desconhecida, mesmo quando nenhum cartão é identificado;
- treinamento reproduzível de Isolation Forest e LOF;
- armazenamento separado das análises de cada modelo;
- alerta gerado a partir de uma análise anômala;
- dashboard em Streamlit;
- execução integrada com Docker Compose e PostgreSQL persistente.

## Conceito central

O controle de acesso e a inteligência artificial cumprem funções diferentes:

```text
Autorização tradicional: a pessoa pode entrar nesta área, neste dia e horário?
Detecção de anomalia: mesmo autorizado, esse comportamento é compatível com o histórico?
```

A autorização não depende da IA. O evento é sempre registrado primeiro; depois ele pode
ser analisado por um ou mais modelos. Se o modelo estiver indisponível, o controle básico
continua funcionando e o acesso permanece registrado para análise posterior.

## Modelo de dados

As 15 entidades estão divididas em quatro grupos:

- identidade e vínculo: `PESSOA`, `VINCULO`, `UNIDADE_ORGANIZACIONAL`,
  `PERFIL_ACESSO` e `CARTAO_RFID`;
- estrutura física: `LOCAL`, `AREA_ACESSO`, `PONTO_ACESSO` e `LEITOR_RFID`;
- autorização e evento: `PERMISSAO_ACESSO`, `PERMISSAO_DIA` e
  `REGISTRO_ACESSO`;
- inteligência artificial: `MODELO_DETECCAO`, `ANALISE_MODELO` e `ALERTA`.

O diagrama e sua explicação completa ficam em [`docs/mer`](docs/mer) e
[`docs/modelo_dados.md`](docs/modelo_dados.md).

## Projeto lógico e UML

A especificação lógica complementar ao MER está em
[docs/projeto-logico](docs/projeto-logico). Ela contém:

- [versão enxuta para mostrar ao professor](docs/projeto-logico/PROJETO_LOGICO_PARA_PROFESSOR.md);
- [explicação pronta para a apresentação](docs/projeto-logico/COMO_APRESENTAR_AO_ORIENTADOR.md);
- requisitos funcionais e não funcionais, regras de negócio e limites do protótipo;
- diagrama e especificação de casos de uso;
- diagrama UML de classes;
- diagramas de sequência do acesso e do tratamento de alerta;
- matriz de rastreabilidade entre requisitos, classes, casos de uso e código;
- roteiro detalhado para apresentação ao orientador e à banca.

Os documentos distinguem recursos implementados, parciais e planejados para uma implantação
real, evitando confundir o protótipo experimental com um produto institucional completo.

## Estrutura

```text
app/                 API, banco, entidades, contratos e regras de negócio
dashboard/           interface de monitoramento em Streamlit
ml/                  geração da base, treinamento e avaliação dos modelos
simulator/           envio de eventos normais e anômalos à API
tests/               testes automatizados do fluxo principal
alembic/             migrações do banco de dados
artifacts/models/    modelos treinados (gerados localmente)
data/                base sintética e dados locais (gerados localmente)
docs/                MER, decisões técnicas e roteiros de experimento/apresentação
```

## Execução recomendada com Docker

Abra o PowerShell nesta pasta e execute:

```powershell
docker compose up --build -d
```

Esse comando:

- cria uma imagem Python com todas as dependências;
- inicia o PostgreSQL 18 em um volume persistente;
- aplica automaticamente as migrações Alembic e inicia a API;
- inicia o dashboard e aguarda a API ficar saudável;
- publica somente no próprio computador as portas `5434`, `8000` e `8501`.

Nenhuma senha antiga do PostgreSQL é necessária.

Na primeira execução, cadastre o cenário de demonstração:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/demo/seed
```

O cenário demonstra uma faculdade e também pode ser adaptado para uma empresa:

- faculdade: campus, departamento, corredor, laboratório, estudante, funcionário
  (incluindo professor), terceirizado e visitante;
- empresa: unidade industrial ou prédio, setor, área restrita, funcionário,
  terceirizado e visitante.

Nos dois casos, o tipo da pessoa é representado por `VINCULO`. A identidade permanece em
`PESSOA`, permitindo que alguém tenha mais de um vínculo ou mude de função sem perder o
histórico.

Treine os modelos e registre o vencedor:

```powershell
docker compose run --rm api python -m ml.train --rows 15000 --register
```

Envie 200 eventos simulados:

```powershell
docker compose run --rm api python -m simulator.generate_events --api-url http://api:8000/api/v1 --count 200 --seed 42
```

Endereços:

- documentação da API: <http://localhost:8000/docs>
- dashboard: <http://localhost:8501>
- verificação de saúde: <http://localhost:8000/health>

Para encerrar os containers e preservar o banco no volume Docker:

```powershell
docker compose down
```

## Testes

Os testes usam SQLite somente em memória e não alteram o PostgreSQL:

```powershell
docker compose run --rm api python -m pytest
```

## Alternativa sem Docker

Os scripts em `scripts/` continuam disponíveis. Eles criam uma instância PostgreSQL
privada na porta `55432`, sem usar nem precisar descobrir a senha de outra instalação:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_local.ps1
powershell -ExecutionPolicy Bypass -File scripts\run_api.ps1
```

Em outro PowerShell, execute `scripts\run_dashboard.ps1`. Essa alternativa foi mantida
para desenvolvimento e não interfere no fluxo recomendado com Docker.

## Experimento do TCC2

O comando de treinamento:

1. gera uma base sintética reproduzível com semente 42;
2. separa treino, validação e teste;
3. treina somente com os registros normais do conjunto de treino;
4. escolhe o limiar no conjunto de validação;
5. mede precisão, recall, F1, matriz de confusão e latência no teste;
6. salva os modelos em `artifacts/models`;
7. salva a base em `data/synthetic_accesses.csv`;
8. salva o relatório em `artifacts/training_report.json`;
9. registra os dois resultados no banco e ativa o modelo com melhor F1 e recall.

## Demonstração sugerida

1. Abra o dashboard e a documentação da API.
2. Mostre uma pessoa, seu vínculo ativo, perfil e cartão.
3. Explique o caminho físico `LOCAL -> AREA_ACESSO -> PONTO_ACESSO -> LEITOR_RFID`.
4. Envie um acesso em condição permitida e mostre `PERMITIDO` no registro.
5. Mostre que a análise da IA é outro registro, ligado ao acesso e à versão do modelo.
6. Compare um acesso normal às 14h com outro incomum às 3h15.
7. Mostre que somente a análise classificada como anômala gera `ALERTA`.

O roteiro detalhado está em [`docs/roteiro_apresentacao.md`](docs/roteiro_apresentacao.md).

## Atualização de uma instalação antiga

A migração `20260915_0002` converte setor, funcionário, locais, cartões, permissões,
leitores, registros e análises para o novo modelo. Quando existe conteúdo anterior, as
tabelas originais permanecem no próprio banco com o sufixo `_legado`. Alertas antigos
sem análise de IA ficam somente nesse snapshot, pois criar uma análise artificial
prejudicaria a rastreabilidade. Modelos treinados com os atributos antigos são desativados
e devem ser treinados novamente.

## Limites declarados

O protótipo não pretende substituir um sistema físico de controle de acesso. O leitor e os
eventos são simulados, embora o banco represente os componentes físicos necessários para
uma implantação real. Autenticação corporativa, integração elétrica com portas e catracas,
mensageria, nuvem e aplicativo móvel ficam fora do escopo experimental e podem ser tratados
como trabalhos futuros.
