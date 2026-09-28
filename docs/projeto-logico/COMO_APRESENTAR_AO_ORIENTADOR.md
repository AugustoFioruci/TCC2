# Como apresentar ao orientador

## Fala de abertura

> Professor, o MER apresenta a estrutura dos dados. Para complementar, eu desenvolvi o
> projeto lógico com requisitos, casos de uso, classes e sequência. Eu separei os desenhos
> em partes para manter a leitura simples, mas todos representam o mesmo sistema.

## Explicação dos requisitos

> O sistema deve identificar a pessoa pelo cartão, verificar seus vínculos e permissões,
> decidir o acesso e registrar a tentativa. Depois do registro, a IA analisa o
> comportamento. O alerta depende da classificação da IA e não apenas de o acesso ter sido
> negado.

Explique que alguns requisitos administrativos são parcialmente atendidos: as entidades e
o banco existem, mas ainda não há uma tela completa para cadastrar tudo.

## Explicação do caso de uso

> A pessoa apresenta o cartão e o leitor envia a TAG. Processar o acesso inclui verificar
> a autorização e registrar o evento. Se houver modelo ativo, o sistema estende esse fluxo
> com a análise da IA. Se o resultado for anômalo, ele gera o alerta.

`include` significa que o comportamento sempre faz parte do caso principal.
`extend` significa que o comportamento acontece somente sob determinada condição.

## Explicação das classes

> Eu dividi o diagrama de classes em três imagens para não poluir. A primeira mostra
> pessoas e vínculos; a segunda mostra as permissões; e a terceira mostra o ambiente
> físico, o evento e a IA.

Na primeira imagem, siga esta ordem:

1. a pessoa possui vínculos e cartões;
2. o vínculo informa o papel, a unidade e o perfil;

Na segunda imagem:

1. o perfil possui permissões;
2. a permissão define área, dia e horário.

Na terceira imagem, siga esta ordem:

1. o local contém áreas;
2. as áreas são conectadas por pontos;
3. o ponto possui leitores;
4. o leitor produz registros de acesso;
5. o modelo produz uma análise;
6. a análise anômala pode gerar alerta.

## Explicação das cardinalidades

> Os números nas pontas das linhas são cardinalidades. O primeiro número representa o
> mínimo e o segundo representa o máximo. Zero indica que a relação é opcional e N indica
> que podem existir vários registros.

Use estes exemplos:

- `1`: exatamente um;
- `0..1`: nenhum ou um;
- `1..N`: pelo menos um, podendo haver vários;
- `0..N`: nenhum ou vários.

Depois aponte para `Pessoa 1 — 0..N Vinculo`:

> Uma pessoa pode ter nenhum ou vários vínculos ao longo do tempo, mas cada vínculo
> pertence a uma única pessoa.

Se ele perguntar por que os números parecem invertidos, responda:

> O valor perto de uma entidade indica quantas ocorrências daquela entidade podem existir
> para uma ocorrência do outro lado. Por isso eu leio o relacionamento nos dois sentidos.

## Explicação da sequência

> Primeiro acontece a autorização tradicional. Depois o registro é salvo no banco e recebe
> um commit. Só depois a IA é chamada. Isso garante que uma falha do modelo não apague o
> evento e não impeça a decisão tradicional.

Apresente três situações:

1. **permitido e normal:** possui permissão e o comportamento é habitual;
2. **permitido e anômalo:** possui permissão, mas o comportamento é incomum e gera alerta;
3. **negado:** não possui permissão; a negação não gera alerta automaticamente.

## Resposta curta para “isso funciona em faculdade e empresa?”

> Sim. A pessoa é a identidade permanente e o vínculo descreve o papel temporário. Na
> faculdade o vínculo pode ser estudante, professor, terceirizado ou visitante. Na empresa
> pode ser funcionário com cargo, terceirizado ou visitante. A estrutura do sistema não
> muda; mudam os dados cadastrados.

## Resposta curta para “a IA abre a porta?”

> Não. A autorização é baseada nas regras de cartão, vínculo, perfil, área, dia e horário.
> A IA é uma segunda camada de monitoramento e pode gerar um alerta para investigação.

## Fechamento

> A principal contribuição é unir controle tradicional e detecção de anomalias sem tornar
> a autorização dependente da IA, preservando o histórico de pessoas, vínculos, cartões,
> eventos, análises e alertas.
