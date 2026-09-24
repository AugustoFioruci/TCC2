# Roteiro para apresentar o projeto lógico

## 1. Abertura

> O MER mostra quais dados o sistema persiste. O projeto lógico complementa esse modelo ao
> definir os requisitos, os usuários do sistema, as responsabilidades das classes e a
> ordem das interações. Assim, cada parte do software pode ser rastreada desde uma
> necessidade até o código.

Explique as quatro camadas:

~~~text
Requisitos   -> o que precisa ser atendido
Casos de uso -> quem usa cada função
Classes      -> quais conceitos colaboram
Sequência    -> como ocorre um cenário no tempo
~~~

## 2. Requisitos e aplicação em ambientes reais

> A pessoa é a identidade permanente. O vínculo informa como ela participa da instituição.
> Por isso, o mesmo modelo atende estudante, funcionário, professor, terceirizado e
> visitante, tanto em faculdade quanto em empresa.

Use dois exemplos:

- na faculdade, Ana pode ter vínculo de estudante com o curso e, depois, também vínculo de
  estagiária;
- na empresa, Bruno pode encerrar o vínculo de analista do Financeiro e iniciar outro como
  coordenador de TI.

Em ambos os casos, a pessoa, os cartões antigos e os acessos anteriores não são apagados.

Mostre que os requisitos estão classificados:

- implementado no protótipo;
- parcial, quando o domínio existe sem tela administrativa;
- planejado para implantação real.

> Essa separação evita apresentar como pronto aquilo que ainda depende de autenticação,
> hardware, auditoria administrativa ou política institucional.

## 3. Casos de uso

Comece pelos atores. Não apresente estudante, visitante e funcionário como atores
separados; todos desempenham o mesmo papel de portador da credencial.

Explique o fluxo central:

> Processar uma tentativa inclui validar a autorização e registrar o evento. A análise por
> IA é uma extensão executada depois do registro e quando existe modelo ativo. Gerar alerta
> é outra extensão, condicionada à classificação anômala.

Isso demonstra que a IA não abre a porta.

## 4. Diagrama de classes

Percorra o desenho da esquerda para a direita:

1. `Pessoa` recebe cartões e possui vínculos;
2. `Vinculo` associa papel, unidade e perfil ao período;
3. `Local`, `AreaAcesso`, `PontoAcesso` e `LeitorRFID` descrevem o caminho físico;
4. `PermissaoAcesso` liga perfil e área;
5. `RegistroAcesso` preserva o fato;
6. `ModeloDeteccao` produz `AnaliseModelo`;
7. uma análise anômala pode gerar `Alerta`.

Frase útil:

> O diagrama de classes não repete PKs e FKs do MER; ele mostra responsabilidades,
> operações e multiplicidades do domínio.

## 5. Diagrama de sequência principal

Mostre o ponto mais importante do desenho:

> Depois da decisão tradicional, a API cria o registro e executa o primeiro commit. Só
> então monta as características e chama os modelos. Se a IA falhar, a tentativa continua
> preservada.

Explique as duas respostas:

~~~text
Regra tradicional: pode entrar agora?
IA: este comportamento parece habitual?
~~~

Use três exemplos:

| Situação | Regra | IA | Consequência |
|---|---|---|---|
| Aluno no laboratório às 14h | Permitido | Normal | Apenas registro |
| Aluno autorizado em horário incomum | Permitido | Anômalo | Registro e alerta |
| Cartão sem permissão | Negado | Normal | Negação, sem alerta de IA |

## 6. Por que a solução atende faculdade e empresa

> O banco e as classes não mudam. Mudam os valores do vínculo, da unidade organizacional,
> do perfil e das áreas.

Na faculdade:

- vínculos: estudante, professor/funcionário, terceirizado e visitante;
- unidades: curso, departamento, biblioteca e administração;
- áreas: laboratório, bloco, sala, arquivo e datacenter.

Na empresa:

- vínculos: funcionário com cargo, terceirizado e visitante;
- unidades: setor, departamento, filial ou diretoria;
- áreas: recepção, produção, financeiro, estoque e sala de servidores.

## 7. Limites declarados

> O núcleo de autorização, persistência, IA, alertas e monitoramento está implementado. Os
> cadastros administrativos completos, login, trilha de auditoria, backup institucional e
> acionamento elétrico da porta são requisitos de implantação, não resultados já entregues
> pelo protótipo.

Declarar limites fortalece o trabalho porque separa experimento científico de produto
corporativo final.

## 8. Fechamento

> O projeto lógico demonstra coerência entre requisitos, atores, classes e execução. A
> principal decisão arquitetural é preservar todo evento antes da IA e manter a autorização
> determinística independente. Com isso, o sistema é auditável, tolera falhas do modelo e
> pode ser configurado para diferentes instituições sem duplicar pessoas.

## 9. Perguntas prováveis do orientador

**Por que estudante, funcionário e visitante não viraram classes?**

Porque são papéis temporais. Separá-los duplicaria a identidade e dificultaria mudanças ou
papéis simultâneos.

**Como representar troca de cargo ou setor?**

Encerra-se o vínculo anterior e cria-se outro com nova função, unidade e perfil.

**Como representar troca de cartão?**

Bloqueia-se ou inativa-se o cartão anterior e emite-se outro; o histórico permanece ligado
à mesma pessoa.

**A IA decide a entrada?**

Não. A regra determinística decide e registra. A IA analisa o comportamento depois.

**Um acesso permitido pode gerar alerta?**

Sim. Havia autorização formal, mas o horário, a área ou o padrão de deslocamento pode ser
incomum.

**Uma negação gera alerta?**

Não automaticamente. Só existe alerta quando um modelo produz uma análise anômala.

**O que acontece se a IA estiver fora do ar?**

O resultado tradicional e o registro permanecem. A análise ausente pode ser reprocessada
em uma evolução futura.

**O sistema já está pronto para produção?**

Não. O protótipo valida o núcleo técnico; produção exige autenticação, auditoria
administrativa, LGPD, backup, teste de carga e integração com hardware.

