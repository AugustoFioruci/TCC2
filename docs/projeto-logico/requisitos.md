# Especificação de requisitos

## 1. Objetivo do sistema

Controlar e auditar acessos físicos por RFID em ambientes como faculdades e empresas,
considerando diferentes vínculos institucionais, regras de área, dia e horário, e uma
camada independente de inteligência artificial para identificar comportamentos anômalos.

## 2. Partes interessadas

- pessoas que acessam o ambiente: estudantes, funcionários, terceirizados e visitantes;
- administradores responsáveis por identidades, vínculos, credenciais e permissões;
- operadores de segurança que acompanham eventos e tratam alertas;
- responsáveis pelo treinamento e pela avaliação dos modelos;
- instituição responsável pelo local físico e pelos dados pessoais tratados.

## 3. Requisitos funcionais

### 3.1 Cadastros e configuração

| ID | Requisito | Critério de aceitação | Situação |
|---|---|---|---|
| RF01 | Manter a identidade de uma pessoa sem confundi-la com seu papel institucional. | Uma pessoa pode continuar cadastrada mesmo depois do encerramento de todos os vínculos. | Parcial: entidade e persistência existem; não há CRUD administrativo. |
| RF02 | Manter vínculos temporais dos tipos funcionário, terceirizado, estudante e visitante. | Deve ser possível registrar função/cargo, unidade, perfil, organização de origem, início, fim e estado do vínculo. | Parcial: domínio, migração e cenário demonstrativo implementados. |
| RF03 | Preservar mudanças de cargo, curso, setor ou função como histórico de vínculos. | A mudança encerra o vínculo anterior e cria outro sem alterar acessos passados. | Parcial: estrutura suporta; operação administrativa ainda é manual. |
| RF04 | Manter cartões RFID e seu histórico por pessoa. | Uma pessoa pode ter cartões antigos, mas no máximo um cartão ativo. | Parcial: integridade implementada; não há tela de emissão/bloqueio. |
| RF05 | Manter a estrutura física composta por local, área, ponto de acesso e leitor. | O ponto deve ligar uma ou duas áreas e o lado do leitor deve permitir determinar o movimento. | Parcial: domínio e dados de demonstração implementados. |
| RF06 | Manter unidades organizacionais, perfis e permissões por área, dia e horário. | Uma permissão ativa associa um perfil a uma área e a pelo menos um dia válido. | Parcial: domínio e regras implementados; não há CRUD administrativo. |

### 3.2 Processamento do acesso

| ID | Requisito | Critério de aceitação | Situação |
|---|---|---|---|
| RF07 | Receber uma leitura contendo TAG, identificador do leitor, data/hora e origem. | Uma requisição válida em `POST /api/v1/accesses` retorna `201`. | Implementado. |
| RF08 | Validar o leitor e determinar origem, destino e sentido do movimento. | Leitor inexistente retorna `404`; o movimento deriva do ponto e do lado do leitor. | Implementado. |
| RF09 | Identificar cartão e pessoa pela TAG, quando cadastrada. | TAG conhecida associa o cartão; TAG desconhecida permanece sem cartão. | Implementado. |
| RF10 | Selecionar todos os vínculos válidos da pessoa no instante do evento. | Considera vigência, estado, perfil ativo e unidade ativa. | Implementado. |
| RF11 | Combinar as permissões dos vínculos válidos. | O acesso pode ser autorizado quando ao menos um perfil vigente cobre a área, o dia e o horário. | Implementado e testado. |
| RF12 | Aplicar regras determinísticas de autorização. | Verifica leitor, ponto, sentido, local, área, cartão, vínculo, repetição, operação da área e permissão. | Implementado e testado. |
| RF13 | Registrar toda tentativa recebida de um leitor cadastrado. | Persiste TAG bruta, cartão quando conhecido, instante, leitor, movimento, origem, resultado e motivo. | Implementado. |
| RF14 | Registrar TAG desconhecida sem fabricar uma pessoa ou cartão. | A tentativa fica `NEGADO`, com `id_cartao` nulo e motivo `TAG_NAO_CADASTRADA`. | Implementado e testado. |
| RF15 | Retornar o resultado da regra com justificativa rastreável. | A resposta informa `PERMITIDO` ou `NEGADO`, o motivo e o contexto físico do evento. | Implementado. |

### 3.3 Inteligência artificial e monitoramento

| ID | Requisito | Critério de aceitação | Situação |
|---|---|---|---|
| RF16 | Analisar o evento com cada modelo ativo somente depois de persistir o acesso. | Falha de inferência não remove nem altera o registro da tentativa. | Implementado e testado. |
| RF17 | Construir características comportamentais sem usar o rótulo esperado. | Usa hora e dia cíclicos, área habitual, restrição, intervalo anterior e sentido; `anomalia_esperada` não é entrada. | Implementado. |
| RF18 | Registrar uma análise por evento e versão de modelo. | Guarda algoritmo, versão, score, classificação, latência e data; o par acesso/modelo é único. | Implementado. |
| RF19 | Gerar alerta somente quando uma análise for classificada como anômala. | Análise `NORMAL` não gera alerta; análise `ANOMALO` gera no máximo um. | Implementado e testado. |
| RF20 | Consultar acessos recentes e filtrar anomalias. | A consulta aceita limite de 1 a 1.000 eventos e filtro de somente anômalos. | Implementado. |
| RF21 | Consultar alertas e controlar seu ciclo de vida. | Permite os estados `NOVO`, `EM_ANALISE`, `CONFIRMADO` e `DESCARTADO`. | Implementado. |
| RF22 | Apresentar indicadores operacionais. | Exibe totais, permitidos, negados, alertas, anomalias, latência média e modelos ativos. | Implementado. |
| RF23 | Gerar base sintética, treinar, comparar e registrar modelos. | Treino reproduzível compara Isolation Forest e LOF e registra métricas, limiar e artefato. | Implementado. |
| RF24 | Disponibilizar cenário de demonstração para faculdade e adaptação para empresa. | O cenário inclui estudante, funcionário/professor, terceirizado e visitante, sem duplicar a identidade. | Implementado. |
| RF25 | Informar a saúde da API e do banco. | `GET /health` confirma a comunicação com o banco. | Implementado. |

### 3.4 Requisitos para implantação institucional

Estes itens completam o cenário real, mas **não devem ser apresentados como prontos no
protótipo**.

| ID | Requisito | Critério de aceitação proposto | Situação |
|---|---|---|---|
| RF26 | Autenticar administradores, operadores e responsáveis pelos modelos. | Toda operação administrativa identifica o usuário e aplica seu papel. | Planejado. |
| RF27 | Auditar alterações administrativas. | Cada inclusão, mudança, bloqueio ou encerramento registra autor, data e valores alterados. | Planejado. |
| RF28 | Gerenciar a visita temporária. | O vínculo visitante pode registrar responsável interno, finalidade, validade e credencial temporária. | Planejado. |
| RF29 | Gerenciar organizações terceirizadas. | Prestadora e vigência contratual podem ser verificadas antes de ativar o vínculo. | Planejado. |
| RF30 | Reprocessar eventos que ficaram sem análise de IA. | Um processo idempotente encontra eventos pendentes e cria somente as análises ausentes. | Planejado. |
| RF31 | Integrar o resultado de autorização ao controlador físico. | O comando de abertura usa a decisão determinística e registra confirmação ou falha do equipamento. | Planejado. |

## 4. Requisitos não funcionais

Os números abaixo são **metas de aceitação**. Quando não existe teste correspondente, o
texto deixa isso explícito.

| ID | Categoria | Requisito e critério |
|---|---|---|
| RNF01 | Integridade | Chaves estrangeiras, restrições, unicidade e migrações devem impedir estados incompatíveis com o domínio. |
| RNF02 | Durabilidade | O evento deve receber confirmação no banco antes do início da IA. Esse comportamento está implementado e testado. |
| RNF03 | Disponibilidade funcional | Falha de um artefato ou modelo não pode interromper a autorização tradicional nem apagar o evento. |
| RNF04 | Desempenho | A resposta completa deve ter meta inferior a 2 segundos no ambiente de referência. A latência da IA é medida, mas a meta ainda precisa de teste de carga. |
| RNF05 | Rastreabilidade | Cada decisão deve conservar TAG lida, leitor, instante, resultado, motivo, modelo, versão, score e alerta relacionado. |
| RNF06 | Segurança | Em implantação real, tráfego deve usar TLS, segredos não podem ficar no repositório e operações administrativas exigem autenticação e autorização por papel. |
| RNF07 | Privacidade | O tratamento de documento, nome e histórico deve seguir minimização, prazo de retenção, controle de acesso e procedimento de atendimento à LGPD. |
| RNF08 | Portabilidade | O protótipo deve executar com Python 3.11, PostgreSQL 18 e Docker Compose, sem depender de uma senha PostgreSQL já existente na máquina. |
| RNF09 | Manutenibilidade | API, regras, domínio, IA, migrações e interface devem permanecer separados; alterações devem passar por Ruff e testes automatizados. |
| RNF10 | Reprodutibilidade | Geração de dados e treinamento devem aceitar semente, separar treino/validação/teste e salvar métricas, limiar e versão do artefato. |
| RNF11 | Observabilidade | API e banco devem possuir verificação de saúde; falhas de IA devem ser registradas sem expor dados sensíveis. |
| RNF12 | Usabilidade | O painel deve diferenciar visualmente negação por regra, classificação anômala e estado do alerta. |
| RNF13 | Persistência | O banco deve sobreviver à parada dos contêineres por volume persistente. Volume não substitui backup. |
| RNF14 | Recuperação | Uma implantação real deve definir backup, teste de restauração e objetivos de perda e tempo de recuperação. Ainda não implementado. |

## 5. Regras de negócio

| ID | Regra |
|---|---|
| RN01 | `PESSOA` representa a identidade permanente; estudante, funcionário, terceirizado e visitante são tipos temporais de `VINCULO`. |
| RN02 | Professor é um vínculo `FUNCIONARIO` cuja função identifica a docência. |
| RN03 | Uma pessoa pode possuir vínculos simultâneos e históricos. |
| RN04 | Mudança de cargo, curso, setor ou função encerra o vínculo anterior e cria outro. |
| RN05 | Um vínculo participa da autorização somente se estiver ativo e dentro da vigência, com perfil e unidade ativos. |
| RN06 | Uma pessoa pode possuir vários cartões históricos, porém no máximo um cartão ativo. |
| RN07 | Um ponto liga duas áreas distintas ou uma área ao ambiente externo e deve possuir pelo menos um dos lados. |
| RN08 | Quando houver duas áreas, ambas devem pertencer ao mesmo local. |
| RN09 | O lado do leitor determina o sentido; um leitor no lado contrário de ponto unidirecional não autoriza a passagem. |
| RN10 | Leitor, ponto, local e área de referência devem estar ativos. |
| RN11 | As permissões de vínculos simultâneos são combinadas; basta uma permissão válida. |
| RN12 | A permissão deve cobrir a área, o dia e a faixa horária; turno noturno pertence ao dia em que começou. |
| RN13 | A área de destino também deve estar dentro de seu próprio horário operacional. |
| RN14 | Uma nova tentativa dentro da janela configurada é negada como repetição, considerando todos os cartões da pessoa. |
| RN15 | Saída para o ambiente externo é permitida a cartão ativo com vínculo vigente, sem uma área de destino a autorizar. |
| RN16 | TAG desconhecida é negada, mas o código capturado e a tentativa permanecem registrados. |
| RN17 | Autorização tradicional e classificação da IA são decisões independentes. |
| RN18 | Uma negação por regra, isoladamente, não cria alerta de IA. |
| RN19 | Score igual ou superior ao limiar da versão classifica a análise como `ANOMALO`. |
| RN20 | Cada evento pode ser analisado uma vez por versão de modelo; cada análise gera no máximo um alerta. |
| RN21 | Alerta anômalo recebe nível `MEDIO` quando a regra permitiu e `ALTO` quando a regra negou. |
| RN22 | A contagem de anomalias considera acessos distintos para não duplicar eventos avaliados por mais de um modelo. |

## 6. Premissas e limites

- o protótipo usa leitor e abertura de porta simulados;
- cadastros administrativos são representados no domínio, mas ainda não possuem telas ou
  endpoints CRUD;
- não há autenticação corporativa nem trilha de auditoria administrativa;
- o vínculo básico representa visitante e terceirizado, mas responsável por visita e
  contrato da prestadora são extensões planejadas;
- o volume do PostgreSQL preserva dados, porém ainda não há rotina de backup;
- não existe fila de reprocessamento para eventos que ficaram sem análise;
- a meta de desempenho precisa ser confirmada por benchmark;
- o fuso horário institucional deve ser configurado explicitamente em uma implantação real.

