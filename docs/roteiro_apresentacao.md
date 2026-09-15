# Roteiro de apresentação do sistema e do MER

## Abertura

> Este trabalho propõe um sistema de controle de acesso RFID que mantém as regras
> tradicionais de autorização e acrescenta uma etapa de inteligência artificial para
> detectar comportamentos anômalos. O modelo foi elaborado para representar situações de
> faculdade, empresa, hospital, indústria ou prédio corporativo.

Apresente primeiro a pergunta de cada camada:

```text
Autorização: esta pessoa pode acessar esta área agora?
Análise de anomalia: mesmo permitido, este acesso é compatível com o comportamento esperado?
```

## 1. Identidade e histórico

`PESSOA` representa a identidade permanente. O tipo de participação na instituição fica em
`VINCULO`, não na pessoa.

Isso permite representar:

- estudante, funcionário, terceirizado ou visitante; professor é um funcionário
  cujo `papel_funcao` identifica a docência;
- uma pessoa com dois papéis simultâneos;
- mudança de cargo, curso, setor ou função;
- desligamento sem apagar a pessoa nem seus acessos antigos.

Ao mudar de função, o vínculo anterior recebe data de fim e um novo é criado. O histórico
permanece auditável. `UNIDADE_ORGANIZACIONAL` indica departamento, curso ou setor, enquanto
`PERFIL_ACESSO` agrupa regras de acesso reutilizáveis.

## 2. Estrutura física

Explique a diferença entre três conceitos:

- `LOCAL`: instalação física completa, como Campus Central ou Unidade Industrial Norte;
- `AREA_ACESSO`: região controlada, como corredor, laboratório ou sala de servidores;
- `UNIDADE_ORGANIZACIONAL`: estrutura administrativa responsável, como Departamento de
  Computação ou Setor Financeiro.

`PONTO_ACESSO` é a passagem física entre áreas: porta, catraca, portão ou cancela. Ele pode
ligar duas áreas ou uma área ao ambiente externo. `LEITOR_RFID` pertence ao ponto e informa
de qual lado a TAG foi apresentada.

Use este exemplo:

```text
Campus Universitário
  -> Corredor do Bloco B
  -> Porta do Laboratório 203
  -> Laboratório de Redes
  -> Leitor externo da porta
```

## 3. Perfil e permissão

O vínculo recebe um perfil. O perfil possui permissões para áreas, horários e dias.
`PERMISSAO_DIA` evita armazenar vários dias em um único texto e usa a chave composta
`(id_permissao, dia_semana)`.

Quando a TAG é lida, o sistema:

1. identifica o cartão e a pessoa;
2. seleciona os vínculos ativos e dentro da vigência;
3. reúne os perfis válidos;
4. determina a área de destino pelo leitor e pelo ponto;
5. verifica permissão, dia e horário;
6. grava `PERMITIDO` ou `NEGADO` e o motivo.

Uma pessoa pode ter cartões bloqueados ou substituídos no histórico, mas somente um ativo.
Se a TAG não estiver cadastrada, o sistema ainda cria o evento: guarda o código lido,
mantém `id_cartao` nulo e registra a negação.

## 4. Evento e inteligência artificial

`REGISTRO_ACESSO` representa o fato ocorrido. Ele deve ser persistido mesmo que a IA esteja
fora do ar.

`MODELO_DETECCAO` identifica algoritmo, versão, hiperparâmetros, métricas e limiar.
`ANALISE_MODELO` guarda o resultado de aplicar uma versão do modelo a um acesso. A
combinação de acesso e modelo é única, impedindo processamento duplicado pela mesma versão.
Um acesso pode, entretanto, ser comparado pelo LOF e pelo Isolation Forest.

Quando a análise é considerada anômala, ela pode produzir um `ALERTA`. O alerta não é a
negação tradicional; ele indica um comportamento que precisa de atenção.

## 5. Exemplo completo

> João é estudante e possui perfil autorizado para acessar o Laboratório de Redes. Às 14h,
> ele apresenta seu cartão no leitor externo. O sistema identifica a área de destino,
> encontra uma permissão válida e grava o acesso como permitido. Depois, o modelo produz
> um score inferior ao limiar e classifica o evento como normal.

> Às 3h15, supondo que a regra tradicional ainda permita a entrada, o sistema novamente
> grava o acesso como permitido. A IA, entretanto, compara horário, área e histórico,
> produz um score igual ou superior ao limiar, classifica o evento como anômalo e gera
> um alerta.

Mostre a comparação:

| Horário | Resultado da regra | Comparação do score | IA | Alerta |
|---|---|---|---|---|
| 14h | Permitido | score menor que o limiar | Normal | Não |
| 3h15 | Permitido | score maior ou igual ao limiar | Anômalo | Sim |

Esclareça que o sistema persiste o score bruto produzido pela função de decisão. Os scores
de LOF e Isolation Forest não são probabilidades nem precisam ficar entre zero e um; a
classificação depende da comparação com o limiar salvo junto à versão do modelo.

## 6. Aplicação em diferentes ambientes

Na faculdade, os vínculos podem ser estudante, funcionário, terceirizado ou visitante.
Um professor usa o tipo `FUNCIONARIO` e registra a função docente em
`papel_funcao`; as unidades podem ser cursos e departamentos; e as áreas podem ser
laboratórios, biblioteca e blocos.

Na empresa, os vínculos podem registrar cargo e função; as unidades são setores ou
departamentos; e as áreas podem ser sala de servidores, produção, almoxarifado e financeiro.

O banco não muda entre os cenários. Mudam apenas os dados cadastrados.

## 7. Fechamento

> A contribuição do trabalho não é substituir a autorização tradicional. É manter esse
> controle independente e acrescentar uma segunda camada capaz de reconhecer acessos
> incomuns, inclusive quando a pessoa tinha permissão formal para entrar.

Finalize destacando:

- preservação de histórico de vínculos e cartões;
- representação real de locais, áreas, pontos e leitores;
- registro de TAG desconhecida;
- independência operacional entre autorização e IA;
- comparação reproduzível entre versões de modelos;
- rastreabilidade do acesso até a análise e o alerta.

## Perguntas prováveis da banca

**Por que não existe uma tabela para aluno e outra para funcionário?**

Porque ambos são papéis temporais de uma pessoa. `VINCULO` evita duplicar identidades e
permite papéis simultâneos.

**O que acontece quando alguém troca de setor ou cargo?**

O vínculo anterior é encerrado e um novo é criado, preservando o histórico.

**Por que o leitor não se liga diretamente à área?**

Porque o equipamento está instalado em uma passagem. O ponto conecta áreas e permite
determinar o sentido do deslocamento.

**A IA decide abrir a porta?**

Não. A autorização tradicional funciona independentemente. A IA analisa o evento e pode
gerar um alerta.

**Um acesso autorizado pode ser anômalo?**

Sim. Permissão responde se a pessoa pode entrar; anomalia avalia se aquele comportamento é
esperado.

**O que acontece se o modelo estiver indisponível?**

A tentativa continua sendo autorizada ou negada e registrada. A análise pode ocorrer
posteriormente.

**Como uma TAG desconhecida fica registrada?**

`codigo_tag_lido` recebe o valor capturado, `id_cartao` fica nulo e o motivo registra que a
TAG não estava cadastrada.
