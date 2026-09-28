# Projeto lógico do sistema RFID com análise de anomalias

Este diretório transforma os objetivos do TCC2 e o MER em uma especificação lógica
rastreável. O material descreve **o que o sistema deve fazer**, **quem participa de cada
função**, **quais classes colaboram** e **em que ordem ocorre o processamento**.

O projeto lógico foi separado do MER porque os dois artefatos respondem perguntas
diferentes:

| Artefato | Pergunta respondida |
|---|---|
| MER | Quais dados precisam ser persistidos e como se relacionam? |
| Requisitos | O que o sistema deve fazer e com quais qualidades? |
| Casos de uso | Quem interage com cada função do sistema? |
| Diagrama de classes | Quais conceitos formam o domínio e quais responsabilidades possuem? |
| Diagramas de sequência | Como os participantes colaboram em um cenário específico? |

## Para mostrar ao professor

Use primeiro estes dois arquivos:

- [Projeto lógico — versão enxuta para apresentação](PROJETO_LOGICO_PARA_PROFESSOR.md)
- [Como apresentar ao orientador](COMO_APRESENTAR_AO_ORIENTADOR.md)

Essa versão possui um caso de uso menor, o diagrama de classes separado em três partes e
uma sequência simplificada. A explicação das cardinalidades do MER também está incluída.

## Material detalhado

- [Requisitos funcionais, não funcionais e regras de negócio](requisitos.md)
- [Diagrama e especificação dos casos de uso](casos-de-uso.md)
- [Diagrama de classes](diagrama-classes.md)
- [Diagramas de sequência](diagramas-sequencia.md)
- [Matriz de rastreabilidade](matriz-rastreabilidade.md)
- [Roteiro detalhado para apresentação](roteiro-apresentacao.md)

As fontes editáveis dos diagramas estão em [fontes](fontes). As versões renderizadas em
SVG e PNG ficam em [imagens](imagens).

## Escopo e honestidade acadêmica

O documento diferencia três situações:

- **implementado**: existe no protótipo e possui evidência no código ou nos testes;
- **parcial**: o domínio e o banco suportam a função, porém falta uma interface
  administrativa completa;
- **planejado**: necessário para uma implantação institucional, mas fora do protótipo
  experimental.

Essa distinção permite apresentar uma solução aplicável a faculdade ou empresa sem afirmar
que autenticação corporativa, hardware físico ou rotinas administrativas já estão prontas.

## Princípio central

O sistema mantém duas decisões independentes:

1. a autorização determinística responde se a pessoa pode acessar a área naquele momento;
2. a IA responde se o comportamento observado é compatível com o padrão aprendido.

O acesso é persistido antes da análise de IA. Portanto, uma falha do modelo não apaga a
tentativa nem impede a decisão tradicional.
