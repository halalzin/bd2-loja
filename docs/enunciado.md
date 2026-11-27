# Atividade Final - Banco de Dados II

## Objetivo

Desenvolver uma aplica├º├úo simples que utilize **dois bancos de dados**:

-   **MySQL ou PostgreSQL** como banco relacional;
-   **MongoDB** como banco n├úo relacional.

A aplica├º├úo pode ser desenvolvida em **Python ou JavaScript**.

O objetivo principal ├® aplicar os conte├║dos estudados na disciplina.
**N├úo ├® necess├írio desenvolver uma interface gr├ífica ou web.** Uma
aplica├º├úo executada pelo terminal ├® suficiente.

## Grupos

At├® **4 alunos**.

## Tema

O grupo poder├í escolher o tema da aplica├º├úo.

Exemplos: loja, biblioteca, cursos, eventos, cl├¡nica, oficina etc.

O tema escolhido deve permitir utilizar os dois bancos de forma
coerente.

## Parte 1 - Banco relacional

Utilize **MySQL ou PostgreSQL**.

A aplica├º├úo dever├í possuir:

-   no m├¡nimo 3 tabelas relacionadas;
-   chaves prim├írias e estrangeiras;
-   inclus├úo, consulta, altera├º├úo e exclus├úo de dados;
-   pelo menos uma consulta utilizando `JOIN`.

## Parte 2 - MongoDB

O MongoDB dever├í ser realmente utilizado pela aplica├º├úo.

Dever├í existir:

-   inclus├úo, consulta, altera├º├úo e exclus├úo de documentos;
-   valida├º├úo utilizando `$jsonSchema`;
-   campos obrigat├│rios;
-   valida├º├úo de tipos;
-   pelo menos uma regra como `minimum`, `maximum`, `minLength`,
    `maxLength` ou `enum`;
-   pelo menos uma valida├º├úo utilizando `pattern` e express├úo regular;
-   pelo menos um ├¡ndice.

O grupo dever├í saber explicar **por que o ├¡ndice foi criado naquele
campo**.

## Parte 3 - Integra├º├úo

A aplica├º├úo dever├í possuir pelo menos uma funcionalidade que utilize
**dados dos dois bancos**.

Exemplo:

``` text
PostgreSQL/MySQL
Produto, pre├ºo, estoque
        +
MongoDB
Avalia├º├Áes do produto
        Ôåô
Aplica├º├úo
        Ôåô
Produto + pre├ºo + avalia├º├úo m├®dia
```

N├úo basta criar dois bancos independentes. **A aplica├º├úo dever├í utilizar
os dois.**

## Parte 4 - Entrega
Entrega e apresenta├º├úo ir├úo ocorrer na Aula18

Entregar:

-   c├│digo-fonte da aplica├º├úo;
-   script SQL para cria├º├úo do banco relacional;
-   script MongoDB com cria├º├úo da cole├º├úo, valida├º├úo e ├¡ndice;
-   modelo ER do banco relacional;
-   arquivo `README.md`.

O README dever├í informar:

-   integrantes;
-   tema da aplica├º├úo;
-   linguagem utilizada;
-   SGBD relacional escolhido;
-   como executar a aplica├º├úo;
-   como os dois bancos s├úo utilizados;
-   por que determinados dados foram armazenados no banco relacional e
    outros no MongoDB.

## Parte 5 - Apresenta├º├úo

Cada grupo dever├í demonstrar a aplica├º├úo funcionando.

Durante a apresenta├º├úo dever├úo ser mostrados:

-   acesso ao banco relacional;
-   acesso ao MongoDB;
-   opera├º├Áes realizadas nos dois bancos;
-   integra├º├úo entre os bancos;
-   valida├º├úo `$jsonSchema`;
-   tentativa de inserir um documento inv├ílido;
-   express├úo regular utilizada;
-   ├¡ndice criado e sua finalidade.

Todos os integrantes devem conhecer o funcionamento geral do projeto.

Durante a apresenta├º├úo poder├úo ser solicitadas **pequenas explica├º├Áes ou
altera├º├Áes** no c├│digo, nas consultas ou nas regras dos bancos.

## Uso de Intelig├¬ncia Artificial

**├ë permitido utilizar ferramentas de Intelig├¬ncia Artificial como
apoio.**

O grupo, entretanto, ├® respons├ível por tudo o que entregar.

Todos os integrantes dever├úo ser capazes de **explicar e demonstrar a
solu├º├úo desenvolvida**, mesmo que tenham utilizado IA durante o
desenvolvimento.

## Itens avaliados

  Item                                
  ------------------------------------
  Banco relacional                    
  MongoDB, valida├º├úo, regex e ├¡ndice  
  Integra├º├úo dos dois bancos          
  Aplica├º├úo funcionando               
  Organiza├º├úo da entrega              
  Apresenta├º├úo e dom├¡nio individual   

## Checklist antes de entregar

-   [ ] A aplica├º├úo conecta ao MySQL ou PostgreSQL.
-   [ ] A aplica├º├úo conecta ao MongoDB.
-   [ ] O banco relacional possui pelo menos 3 tabelas relacionadas.
-   [ ] A aplica├º├úo realiza inclus├úo, consulta, altera├º├úo e exclus├úo.
-   [ ] Existe pelo menos uma consulta com `JOIN`.
-   [ ] O MongoDB possui valida├º├úo com `$jsonSchema`.
-   [ ] Existe valida├º├úo utilizando express├úo regular (`pattern`).
-   [ ] Existe pelo menos um ├¡ndice no MongoDB.
-   [ ] Existe uma funcionalidade que utiliza dados dos dois bancos.
-   [ ] O modelo ER foi inclu├¡do.
-   [ ] Os scripts SQL e MongoDB foram inclu├¡dos.
-   [ ] O README explica como executar o projeto.
-   [ ] Todos os integrantes conseguem explicar e demonstrar a
    aplica├º├úo.
