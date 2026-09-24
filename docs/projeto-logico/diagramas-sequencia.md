# Diagramas de sequência

## 1. Fluxo principal — processar tentativa de acesso

![Diagrama de sequência do processamento de acesso](imagens/sequencia-processar-acesso.svg)

Este é o diagrama de sequência principal do trabalho. Ele explicita quatro decisões de
projeto:

1. o leitor precisa existir para que o evento tenha referência física válida;
2. a autorização é calculada por regras determinísticas;
3. o registro recebe `COMMIT` antes da execução da IA;
4. somente uma análise `ANOMALO` cria alerta.

### Leitura passo a passo

1. A pessoa aproxima a TAG e o leitor envia os dados.
2. A API busca o leitor e o cartão.
3. As regras consultam vínculos, perfis, permissões e eventos anteriores.
4. A decisão é devolvida com um motivo.
5. A API grava e confirma `REGISTRO_ACESSO`.
6. O vetor de características é enviado aos modelos ativos.
7. Falha operacional da IA é isolada; o evento continua preservado.
8. Em caso de sucesso, a API grava `ANALISE_MODELO`.
9. Se a classificação for anômala, grava também `ALERTA`.
10. A resposta reúne decisão, análises e alertas gerados.

A ramificação de TAG desconhecida é proposital: ela mostra que `id_cartao` pode ficar
nulo, mas a leitura é preservada e negada.

## 2. Fluxo complementar — tratar alerta

![Diagrama de sequência do tratamento de alerta](imagens/sequencia-tratar-alerta.svg)

O segundo diagrama representa a validação humana da saída da IA:

1. o operador solicita alertas pendentes;
2. o cliente operacional consulta a API;
3. a API reúne alerta, análise, acesso e contexto;
4. o operador escolhe um estado;
5. a API valida o identificador e confirma a atualização.

A API já implementa consulta e mudança de estado. O dashboard Streamlit atual exibe os
alertas, porém ainda não possui o controle visual para disparar a alteração; essa ação pode
ser feita diretamente pela API e permanece como melhoria de interface.

## 3. Cenários que devem ser explicados à banca

| Cenário | Regra tradicional | IA | Resultado |
|---|---|---|---|
| Entrada habitual autorizada | Permitido | Normal | Evento sem alerta |
| Entrada autorizada em padrão incomum | Permitido | Anômalo | Evento permitido e alerta para investigação |
| Cartão sem permissão | Negado | Pode ser normal ou anômalo | A negação não cria alerta sozinha |
| TAG desconhecida | Negado | Pode ser analisada se houver modelo aplicável | Evento com cartão nulo |
| IA indisponível | Permitido ou negado | Sem resultado | Evento preservado e resposta da regra mantida |

O caso “permitido e anômalo” não é contradição. A regra responde se havia autorização; a
IA avalia se o comportamento parece incomum.

