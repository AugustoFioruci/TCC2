# Modelo de dados implementado

O banco segue o MER de 15 entidades do TCC2. O desenho atende ambientes físicos reais e
separa quatro responsabilidades: identidade institucional, estrutura física, autorização
tradicional e detecção de anomalias.

O diagrama oficial está disponível em:

- [`mer/MER_TCC2_Augusto_Fioruci_Pinto_AMBIENTES_REAIS.png`](mer/MER_TCC2_Augusto_Fioruci_Pinto_AMBIENTES_REAIS.png);
- [`mer/MER_TCC2_Augusto_Fioruci_Pinto_AMBIENTES_REAIS.svg`](mer/MER_TCC2_Augusto_Fioruci_Pinto_AMBIENTES_REAIS.svg).

## Relacionamentos

```mermaid
erDiagram
    PESSOA ||--o{ VINCULO : possui
    PESSOA ||--o{ CARTAO_RFID : recebe
    UNIDADE_ORGANIZACIONAL o|--o{ VINCULO : aloca
    PERFIL_ACESSO ||--o{ VINCULO : classifica
    UNIDADE_ORGANIZACIONAL o|--o{ AREA_ACESSO : administra
    LOCAL ||--o{ AREA_ACESSO : contem
    PERFIL_ACESSO ||--o{ PERMISSAO_ACESSO : define
    AREA_ACESSO ||--o{ PERMISSAO_ACESSO : autoriza
    PERMISSAO_ACESSO ||--|{ PERMISSAO_DIA : ocorre_em
    AREA_ACESSO o|--o{ PONTO_ACESSO : origem
    AREA_ACESSO o|--o{ PONTO_ACESSO : destino
    PONTO_ACESSO ||--o{ LEITOR_RFID : possui
    CARTAO_RFID o|--o{ REGISTRO_ACESSO : identifica
    LEITOR_RFID ||--o{ REGISTRO_ACESSO : registra
    REGISTRO_ACESSO ||--o{ ANALISE_MODELO : analisado_por
    MODELO_DETECCAO ||--o{ ANALISE_MODELO : processa
    ANALISE_MODELO ||--o| ALERTA : pode_gerar
```

As duas relações entre `AREA_ACESSO` e `PONTO_ACESSO` têm papéis diferentes. Para cada
ponto, origem e destino são opcionais isoladamente porque um lado pode ser o ambiente
externo. Entretanto, pelo menos um dos lados deve existir.

## Dicionário resumido das entidades

| Grupo | Entidade | Responsabilidade |
|---|---|---|
| Identidade | `PESSOA` | Identidade permanente, documento, nome e contato |
| Identidade | `VINCULO` | Papel institucional, função, organização, vigência, unidade e perfil |
| Identidade | `UNIDADE_ORGANIZACIONAL` | Departamento, curso, setor ou outra estrutura administrativa |
| Identidade | `PERFIL_ACESSO` | Agrupamento reutilizável de regras, como estudante, professor ou segurança |
| Identidade | `CARTAO_RFID` | Credencial física e seu histórico de emissão/bloqueio |
| Espaço | `LOCAL` | Campus, hospital, prédio, fábrica ou outra instalação física |
| Espaço | `AREA_ACESSO` | Laboratório, corredor, recepção, sala ou área restrita dentro do local |
| Espaço | `PONTO_ACESSO` | Porta, catraca, portão ou cancela que conecta áreas |
| Espaço | `LEITOR_RFID` | Equipamento instalado em um lado do ponto de acesso |
| Regra | `PERMISSAO_ACESSO` | Perfil, área e intervalo de horário autorizado |
| Regra | `PERMISSAO_DIA` | Dias válidos de uma permissão, com chave primária composta |
| Evento | `REGISTRO_ACESSO` | Leitura real, resultado da regra e motivo da decisão |
| IA | `MODELO_DETECCAO` | Algoritmo, versão, limiar, hiperparâmetros e métricas |
| IA | `ANALISE_MODELO` | Score, classificação e latência de um modelo para um evento |
| IA | `ALERTA` | Notificação produzida por uma análise classificada como anômala |

## Faculdade e empresa no mesmo modelo

Não existem tabelas separadas para aluno, professor ou funcionário. Estudante é um tipo de
vínculo; professor é representado por vínculo `FUNCIONARIO` com
`papel_funcao = Professor`. Assim, os papéis continuam temporais e não duplicam a
identidade da pessoa.

Exemplo de faculdade:

```text
PESSOA: Joao
VINCULO: ESTUDANTE, curso de Engenharia, 2025 a 2028
LOCAL: Campus Universitario
UNIDADE_ORGANIZACIONAL: Departamento de Computacao
AREA_ACESSO: Laboratorio de Redes
```

Exemplo de empresa:

```text
PESSOA: Maria
VINCULO: FUNCIONARIO, cargo Analista, unidade Financeiro
LOCAL: Predio Administrativo
UNIDADE_ORGANIZACIONAL: Setor Financeiro
AREA_ACESSO: Sala de Arquivos
```

Se João também for estagiário da faculdade, a mesma pessoa recebe outro vínculo. Se Maria
mudar de cargo ou setor, o vínculo anterior é encerrado e um novo é criado. Nenhum evento
histórico precisa ser apagado ou reescrito.

## Fluxo tradicional de autorização

1. O leitor captura `codigo_tag_lido`.
2. O ponto e o lado do leitor determinam o deslocamento e a área de destino.
3. O sistema procura um cartão ativo com aquele código.
4. Obtém a pessoa e todos os vínculos ativos dentro da vigência.
5. Reúne os perfis dos vínculos e procura permissão para a área de destino.
6. Confere o dia em `PERMISSAO_DIA`, a faixa de horário e o status.
7. Grava `PERMITIDO` ou `NEGADO`, juntamente com `motivo_regra`, em
   `REGISTRO_ACESSO`.

Quando a TAG não é conhecida, `id_cartao` fica nulo, mas o código capturado e a negação
continuam registrados. Isso preserva a tentativa para auditoria e análise.

## Fluxo de inteligência artificial

Depois da gravação do evento, cada versão aplicável de `MODELO_DETECCAO` pode produzir uma
`ANALISE_MODELO`. A análise guarda o score, a classificação, o tempo de processamento e a
data. Uma classificação anômala pode gerar um `ALERTA`.

```text
REGISTRO_ACESSO -> ANALISE_MODELO -> ALERTA
                         ^
                         |
                 MODELO_DETECCAO
```

Portanto, `resultado_leitura = PERMITIDO` e `classificacao = ANOMALO` não são
contraditórios. O primeiro indica que havia permissão; o segundo indica que o comportamento
foi incomum.

## Regras de integridade

- documento da pessoa, código da TAG e identificador do leitor são únicos;
- uma pessoa pode ter vários cartões históricos, porém no máximo um cartão ativo;
- uma área pertence a exatamente um local e pode ter uma unidade administrativa;
- um ponto possui ao menos origem ou destino; se houver duas áreas, elas são diferentes e
  pertencem ao mesmo local;
- cada leitor pertence obrigatoriamente a um ponto;
- `PERMISSAO_DIA` usa `PK(id_permissao, dia_semana)`;
- `REGISTRO_ACESSO.id_cartao` é opcional para TAG desconhecida;
- `ANALISE_MODELO` usa unicidade em `(id_acesso, id_modelo)`;
- uma análise pode gerar no máximo um alerta;
- o controle tradicional continua operando se o modelo de IA estiver indisponível.

O campo experimental `anomalia_esperada`, quando presente na base sintética, não é entrada
do modelo. Ele existe somente para comparar a classificação prevista com o rótulo conhecido
e calcular as métricas do experimento.
