# Diagrama de classes

![Diagrama UML de classes do domínio](imagens/diagrama-classes.svg)

## 1. Como ler o diagrama

O MER descreve tabelas, chaves e persistência. Este diagrama apresenta classes de domínio,
atributos relevantes, responsabilidades e multiplicidades. Por isso, chaves primárias e
estrangeiras foram omitidas: as associações UML já expressam essas ligações.

As mesmas 15 classes do MER foram mantidas e organizadas em quatro blocos:

- identidade e vínculo;
- estrutura física;
- autorização e evento;
- inteligência artificial.

Não existem classes separadas para aluno, professor, funcionário ou visitante. Esses
papéis são valores temporais de `Vinculo.tipo`. Professor, por exemplo, é um vínculo do
tipo funcionário com a função “Professor”.

## 2. Responsabilidades das classes

| Bloco | Classe | Responsabilidade lógica |
|---|---|---|
| Identidade | `Pessoa` | Manter a identidade estável e localizar vínculos vigentes. |
| Identidade | `Vinculo` | Representar papel, função/cargo, unidade, perfil e vigência. |
| Identidade | `UnidadeOrganizacional` | Representar curso, departamento, setor ou divisão. |
| Identidade | `PerfilAcesso` | Agrupar permissões reutilizáveis. |
| Identidade | `CartaoRFID` | Representar a credencial e seu estado, preservando cartões históricos. |
| Estrutura | `Local` | Representar campus, prédio, fábrica ou outra instalação. |
| Estrutura | `AreaAcesso` | Representar a região controlada e seu nível de restrição. |
| Estrutura | `PontoAcesso` | Representar a passagem física e resolver o deslocamento. |
| Estrutura | `LeitorRFID` | Identificar o equipamento e o lado da passagem. |
| Autorização | `PermissaoAcesso` | Verificar se um perfil cobre área, dia e horário. |
| Autorização | `PermissaoDia` | Normalizar os dias válidos da permissão. |
| Evento | `RegistroAcesso` | Preservar a leitura, a decisão determinística e sua justificativa. |
| IA | `ModeloDeteccao` | Versionar algoritmo, limiar, métricas e artefato. |
| IA | `AnaliseModelo` | Registrar score, classificação e latência de um modelo para um evento. |
| IA | `Alerta` | Sinalizar e acompanhar uma análise anômala. |

## 3. Multiplicidades importantes

- uma pessoa possui zero ou vários vínculos, inclusive simultâneos;
- uma pessoa possui zero ou vários cartões históricos, com no máximo um ativo;
- cada vínculo usa exatamente um perfil e pode pertencer a uma unidade;
- um local contém áreas; uma área pode ser administrada por uma unidade;
- um ponto pode ter origem ou destino externo, mas precisa de pelo menos uma área;
- cada leitor pertence exatamente a um ponto;
- permissão liga um perfil a uma área e deve possuir de um a sete dias;
- cada registro pertence a um leitor e pode não possuir cartão quando a TAG é desconhecida;
- um evento pode receber análises de vários modelos;
- o par evento/modelo é único;
- cada análise gera zero ou um alerta.

## 4. Invariantes que complementam o desenho

O diagrama mantém-se legível deixando algumas restrições em texto:

1. origem e destino de um ponto, quando ambas existirem, devem ser áreas diferentes do
   mesmo local;
2. somente um cartão por pessoa pode estar ativo;
3. mudança de cargo, curso ou setor encerra o vínculo anterior e cria outro;
4. a permissão só é válida se perfil, vínculo, unidade, área, ponto e leitor estiverem em
   estados compatíveis;
5. `RegistroAcesso.cartao` é opcional para permitir auditoria de TAG desconhecida;
6. o registro do evento antecede qualquer criação de `AnaliseModelo`;
7. `Alerta` depende de análise anômala, não diretamente de uma negação de acesso.

## 5. Diferença entre faculdade e empresa

A estrutura de classes não muda; somente os dados:

| Cenário | Exemplo de vínculo | Unidade | Local/área |
|---|---|---|---|
| Faculdade | Estudante de Engenharia | Curso ou departamento | Campus / laboratório |
| Faculdade | Funcionário, função Professor | Departamento | Campus / sala docente |
| Faculdade | Terceirizado de manutenção | Prestadora + unidade responsável | Campus / área técnica |
| Faculdade | Visitante temporário | Unidade anfitriã | Recepção / área permitida |
| Empresa | Funcionário, cargo Analista | Setor Financeiro | Prédio / sala de arquivos |
| Empresa | Terceirizado de suporte | Prestadora | Unidade / datacenter |
| Empresa | Visitante | Setor anfitrião | Recepção / sala de reunião |

Essa solução evita duplicar pessoas quando alguém muda de função ou acumula papéis.

