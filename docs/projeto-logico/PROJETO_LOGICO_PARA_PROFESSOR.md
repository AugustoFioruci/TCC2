# Projeto lógico — versão enxuta para apresentação

## 1. Objetivo

O sistema controla acessos físicos por RFID em faculdades ou empresas. Ele verifica se a
pessoa possui autorização para entrar em determinada área e, depois de registrar o evento,
usa inteligência artificial para detectar comportamentos incomuns.

As duas decisões são independentes:

- **autorização:** a pessoa pode acessar esta área agora?
- **análise da IA:** mesmo autorizado, esse comportamento parece incomum?

## 2. Requisitos funcionais principais

| ID | O sistema deve |
|---|---|
| RF01 | Manter pessoas, seus vínculos temporais e cartões RFID. |
| RF02 | Representar funcionário, estudante, terceirizado e visitante sem duplicar a pessoa. |
| RF03 | Manter locais, áreas, pontos de passagem e leitores RFID. |
| RF04 | Definir perfis e permissões por área, dia e horário. |
| RF05 | Receber a leitura de uma TAG e identificar leitor, cartão e pessoa. |
| RF06 | Autorizar ou negar o acesso pelas regras cadastradas. |
| RF07 | Registrar toda tentativa feita em um leitor conhecido, inclusive TAG desconhecida. |
| RF08 | Analisar o evento com os modelos de IA ativos somente depois do registro. |
| RF09 | Gerar alerta somente quando a IA classificar o evento como anômalo. |
| RF10 | Consultar acessos, alertas e indicadores. |
| RF11 | Permitir que o operador atualize a situação do alerta. |
| RF12 | Treinar, comparar e ativar modelos de detecção. |

## 3. Requisitos não funcionais principais

| ID | Requisito |
|---|---|
| RNF01 | O acesso deve ser persistido antes da execução da IA. |
| RNF02 | Uma falha da IA não pode apagar o evento nem impedir a autorização tradicional. |
| RNF03 | O sistema deve manter integridade por chaves, restrições e validações. |
| RNF04 | A meta de processamento por evento é inferior a 2 segundos no ambiente de teste. |
| RNF05 | Dados pessoais devem ter acesso restrito e tratamento compatível com a LGPD. |
| RNF06 | A solução deve executar localmente com Docker, PostgreSQL e Python. |
| RNF07 | O treinamento deve ser reproduzível por semente e registrar suas métricas. |
| RNF08 | O código deve permanecer separado em domínio, regras, API, IA e interface. |

## 4. Casos de uso

![Casos de uso simplificados](imagens/casos-de-uso-simplificado.svg)

O caso central é **Processar tentativa de acesso**. Ele sempre inclui:

1. verificar a autorização;
2. registrar o evento.

A análise por IA é uma extensão executada quando existe modelo ativo. O alerta é outra
extensão, criada somente quando a classificação é anômala.

## 5. Diagramas de classes — identidade e autorização

![Classes de pessoas e vínculos](imagens/classes-pessoas-vinculos.svg)

Esta primeira visão responde **quem é a pessoa e qual é o seu papel**:

- `Pessoa` mantém a identidade;
- `Vinculo` informa se ela é estudante, funcionário, terceirizado ou visitante;
- `UnidadeOrganizacional` representa curso, departamento ou setor;
- `PerfilAcesso` é aplicado ao vínculo;
- `CartaoRFID` representa a credencial.

Se alguém mudar de cargo, setor ou curso, o vínculo anterior é encerrado e outro é criado.
A pessoa e seu histórico não são apagados.

![Classes de perfis e permissões](imagens/classes-permissoes.svg)

Esta segunda visão responde **onde e quando o perfil pode acessar**:

- `PerfilAcesso` agrupa as regras;
- `PermissaoAcesso` liga o perfil à área e ao horário;
- `PermissaoDia` informa os dias válidos;
- `AreaAcesso` representa a área autorizada.

## 6. Diagrama de classes — evento e inteligência artificial

![Classes do evento e da IA](imagens/classes-evento-ia.svg)

Esta segunda visão responde **onde ocorreu o acesso e como a IA o analisou**:

- `Local`, `AreaAcesso`, `PontoAcesso` e `LeitorRFID` representam o ambiente físico;
- `RegistroAcesso` guarda o fato ocorrido, o resultado e o motivo;
- `ModeloDeteccao` representa uma versão treinada;
- `AnaliseModelo` guarda score e classificação;
- `Alerta` existe somente quando a análise é anômala.

Os três desenhos formam um único diagrama de classes. Eles foram separados apenas para a
apresentação não ficar poluída.

## 7. Diagrama de sequência

![Sequência simplificada do acesso](imagens/sequencia-acesso-simplificada.svg)

O ponto mais importante está no meio do diagrama: o sistema salva o acesso e executa o
`COMMIT` antes de chamar a IA. Se o modelo falhar, o resultado tradicional permanece
válido e o evento continua no banco.

## 8. O que significam 1, 0..1, 1..N e 0..N

Esses valores são as **cardinalidades** do relacionamento. Eles informam a quantidade
mínima e máxima de ocorrências permitidas.

| Símbolo | Leitura | Significado |
|---|---|---|
| `1` | um | Deve existir exatamente um. |
| `0..1` | zero ou um | A relação é opcional, mas não pode haver mais de um. |
| `1..N` | um ou muitos | Deve existir pelo menos um e podem existir vários. |
| `0..N` | zero ou muitos | Pode não existir nenhum ou podem existir vários. |

`N` significa “muitos”. Não representa um número fixo.

Para ler sem se confundir, escolha uma entidade e faça a pergunta em voz alta:

> Para uma ocorrência desta entidade, quantas ocorrências da entidade do outro lado podem
> existir?

A cardinalidade escrita perto de uma classe informa quantas ocorrências **daquela classe**
podem se relacionar com uma ocorrência do outro lado. Alguns programas usam `*` no lugar
de `N`; ambos significam “muitos”.

### Exemplos deste projeto

**Pessoa 1 — 0..N Vínculos**

- uma pessoa pode ainda não possuir vínculo ou pode possuir vários vínculos históricos;
- cada vínculo pertence a exatamente uma pessoa.

Leitura completa: “Para uma Pessoa podem existir de zero a muitos Vínculos; para um
Vínculo existe exatamente uma Pessoa”.

**Pessoa 1 — 0..N Cartões**

- uma pessoa pode não ter cartão ou manter vários cartões no histórico;
- pela regra de negócio, somente um deles pode estar ativo.

**Cartão 0..1 — 0..N Registros de acesso**

- um registro pode ter zero cartão quando a TAG é desconhecida;
- um cartão conhecido pode aparecer em vários registros.

**Análise 1 — 0..1 Alerta**

- toda análise pertence a um evento;
- uma análise normal não gera alerta;
- uma análise anômala pode gerar no máximo um alerta.

**Permissão 1 — 1..N Dias**

- uma permissão deve valer em pelo menos um dia;
- a mesma permissão pode valer em vários dias da semana.

## 9. Aplicação em faculdade e empresa

O modelo não muda entre os ambientes.

| Faculdade | Empresa |
|---|---|
| Estudante | Funcionário |
| Professor como funcionário | Funcionário com cargo |
| Curso ou departamento | Setor ou departamento |
| Campus e laboratório | Prédio e sala restrita |
| Visitante da instituição | Visitante de uma empresa |
| Empresa terceirizada de manutenção | Prestadora de serviços |

O que muda são os dados do vínculo, da unidade, do perfil e das áreas.

## 10. Limites que devem ser declarados

O protótipo implementa o núcleo de autorização, registro, IA e alertas. Para produção ainda
seriam necessários login, auditoria administrativa, política de backup, adequação
institucional à LGPD e integração elétrica com portas ou catracas.
