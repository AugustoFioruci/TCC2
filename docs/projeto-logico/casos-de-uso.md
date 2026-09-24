# Casos de uso

![Diagrama UML de casos de uso](imagens/casos-de-uso.svg)

## 1. Atores

| Ator | Responsabilidade |
|---|---|
| Pessoa usuária | Apresenta a credencial. Representa estudante, funcionário, terceirizado ou visitante; não são necessários quatro atores distintos. |
| Leitor RFID | Captura a TAG e envia o identificador do ponto de leitura e o instante do evento. No protótipo, pode ser substituído pelo simulador ou por uma chamada à API. |
| Administrador de acesso | Mantém identidades, vínculos, cartões, estrutura física, perfis e permissões. O domínio suporta esses dados, mas o CRUD administrativo é planejado. |
| Operador de segurança | Consulta eventos e indicadores, investiga anomalias e altera o estado de um alerta. |
| Responsável pelos modelos | Gera a base experimental, treina, compara, registra e ativa modelos de detecção. |

O banco e o motor de IA não são atores: eles pertencem internamente ao sistema.

## 2. Catálogo dos casos de uso

| ID | Caso de uso | Ator principal | Resultado | Situação |
|---|---|---|---|---|
| UC01 | Manter pessoas, vínculos e cartões | Administrador | Identidade e credenciais ficam disponíveis com histórico. | Parcial |
| UC02 | Configurar estrutura física | Administrador | Local, áreas, pontos e leitores representam o ambiente. | Parcial |
| UC03 | Definir perfis e permissões | Administrador | Regras por área, dia e horário ficam configuradas. | Parcial |
| UC04 | Processar tentativa de acesso | Pessoa/Leitor | O sistema decide, registra e responde à leitura. | Implementado |
| UC05 | Validar autorização | Sistema | Produz resultado e motivo determinísticos. | Implementado |
| UC06 | Registrar tentativa | Sistema | Preserva o fato ocorrido antes da IA. | Implementado |
| UC07 | Analisar comportamento com IA | Sistema | Produz score e classificação para cada modelo ativo. | Implementado |
| UC08 | Gerar alerta de anomalia | Sistema | Cria alerta quando a classificação é `ANOMALO`. | Implementado |
| UC09 | Monitorar acessos e indicadores | Operador | Exibe eventos, regras, anomalias, alertas e totais. | Implementado |
| UC10 | Tratar alerta | Operador | Altera o estado para novo, em análise, confirmado ou descartado. | API implementada; ação ainda não está na tela Streamlit. |
| UC11 | Treinar e ativar modelo | Responsável pelos modelos | Compara algoritmos, salva métricas e ativa o vencedor. | Implementado por linha de comando. |

## 3. Relações entre os casos

- UC04 **inclui** UC05 porque toda tentativa precisa de uma decisão determinística;
- UC04 **inclui** UC06 porque toda leitura de um leitor cadastrado precisa ser persistida;
- UC07 **estende** UC04 quando já existe evento persistido e há modelo ativo;
- UC08 **estende** UC07 somente quando a classificação é `ANOMALO`;
- UC10 **estende** UC09 quando o operador seleciona um alerta para tratamento.

Essas relações evitam a interpretação incorreta de que a IA decide abrir a porta.

## 4. Especificação detalhada — UC04 Processar tentativa de acesso

| Item | Descrição |
|---|---|
| Objetivo | Autorizar ou negar uma tentativa, preservar o evento e executar a análise comportamental quando disponível. |
| Atores | Pessoa usuária e Leitor RFID/Simulador. |
| Gatilho | Apresentação de uma TAG em um leitor. |
| Pré-condição | API e banco acessíveis; leitor cadastrado para que o evento possa referenciar um ponto físico válido. |
| Pós-condição mínima | O evento está registrado com resultado e motivo. |
| Pós-condição opcional | Existem análises e, quando anômalas, alertas vinculados ao evento. |

### Fluxo principal

1. O leitor envia TAG, identificador, instante e origem.
2. O sistema localiza o leitor e resolve o deslocamento pelo ponto e pelo lado.
3. O sistema procura o cartão e a pessoa associados à TAG.
4. O sistema seleciona os vínculos ativos e dentro da vigência.
5. As regras verificam estados, sentido, repetição, horário da área e permissões.
6. O sistema produz `PERMITIDO` ou `NEGADO` e um motivo.
7. A tentativa recebe um `COMMIT` no banco.
8. Havendo modelo ativo, o sistema monta as características e executa a inferência.
9. Cada resultado é persistido como análise.
10. Se uma análise for anômala, o sistema cria o alerta correspondente.
11. A API devolve decisão, contexto, análises e alertas produzidos.

### Fluxos alternativos

| Código | Condição | Comportamento |
|---|---|---|
| A1 | Leitor não cadastrado | Retorna `404`; nenhum evento é criado porque não existe leitor válido para a chave estrangeira. |
| A2 | TAG desconhecida | Registra tentativa negada com TAG bruta e cartão nulo. |
| A3 | Cartão ou vínculo inválido | Registra negação e o motivo específico. |
| A4 | Acesso fora da permissão | Registra negação por regra; isso não cria alerta automaticamente. |
| A5 | Falha da IA | Mantém o evento já confirmado e responde sem análise. |
| A6 | Classificação anômala | Persiste análise e gera um alerta; a decisão tradicional não é reescrita. |

## 5. Especificação resumida — UC10 Tratar alerta

1. O operador consulta os alertas por estado.
2. O sistema exibe acesso, pessoa quando identificada, área, modelo, score, nível e horário.
3. O operador seleciona um alerta e um novo estado.
4. A API valida a existência do alerta, atualiza e confirma a transação.
5. O histórico de estados é uma evolução futura; hoje somente o estado atual é guardado.

## 6. Especificação resumida — UC11 Treinar e ativar modelo

1. O responsável informa volume de dados, taxa de anomalia e semente.
2. O sistema gera a base sintética reproduzível.
3. Separa treino, validação e teste.
4. Treina Isolation Forest e LOF com dados normais de treino.
5. Escolhe o limiar na validação.
6. Mede precisão, revocação, F1, matriz de confusão e latência no teste.
7. Salva os artefatos e registra ambos os resultados.
8. Ativa o modelo com melhor resultado segundo os critérios do experimento.

