# Compilador de Visualg (Portugol) em Python

Projeto da disciplina de **Compiladores** (Engenharia da Computação, IFSP): um compilador e interpretador de **Visualg (Portugol)**, a linguagem usada para ensinar lógica de programação, com uma IDE própria em Tkinter.

O código passa pelas quatro fases de um compilador, e a IDE mostra o resultado de cada uma: os **tokens** da análise léxica, a **árvore sintática**, a **tabela de símbolos** da análise semântica e a **saída** da execução.

![Execução de um programa com funções na IDE](assets/01-execucao.png)

## Funcionalidades

- **Editor** com realce de sintaxe, números de linha e destaque da linha atual.
- **Executar (F5)** roda o programa; **Analisar (F6)** faz só as três fases de análise.
- **Erros com a linha exata**, separados por fase (léxico, sintático, semântico ou de execução), com a linha marcada em vermelho no editor.
- **Painéis** de saída, tokens, árvore sintática e tabela de símbolos com o valor final de cada variável.
- `leia` abre uma caixa de diálogo e confere o tipo digitado.
- **8 exemplos** prontos no menu *Exemplos* e abrir/salvar arquivos `.alg`.
- Proteção contra **laço infinito** (limite de passos) e recursão sem fim.

| Tabela de símbolos | Tokens |
|:---:|:---:|
| ![Tabela de símbolos com escopo e valor final](assets/02-tabela-de-simbolos.png) | ![Lista de tokens com linha, coluna e categoria](assets/03-tokens.png) |
| **Árvore sintática** | **Erro com a linha destacada** |
| ![Árvore sintática de um se/senão](assets/04-arvore-sintatica.png) | ![Erro semântico de variável não declarada](assets/05-erro.png) |

## Como funciona

```
código .alg ──► léxico ──► sintático ──► semântico ──► interpretador ──► saída
               tokens      árvore        tabela de       percorre a
                           (AST)         símbolos        árvore
```

| Fase | Arquivo | O que faz |
|---|---|---|
| Léxica | `portugol/lexer.py` | Separa o texto em tokens (palavras reservadas, tipos, identificadores, números, textos, operadores). Ignora comentários `//` e `{ }` e não diferencia maiúsculas nem acentos (`Senão` = `senao`). |
| Sintática | `portugol/parser.py` | Parser descendente recursivo que monta a árvore sintática, respeitando a precedência dos operadores. |
| Semântica | `portugol/semantico.py` | Monta a tabela de símbolos por escopo e acusa variável não declarada, nome repetido, função inexistente e número errado de argumentos. |
| Execução | `portugol/interpretador.py` | Percorre a árvore com escopo global e local, recursão e conferência de tipos na atribuição (por exemplo, `inteiro` não recebe `real`). |

## Linguagem suportada

| Recurso | Sintaxe |
|---|---|
| Tipos | `inteiro`, `real`, `caractere` (ou `literal`), `logico` |
| Declaração | `a, b: inteiro` ou `inteiro a, b` |
| Atribuição | `x <- 10` ou `x = 10` |
| Aritméticos | `+ - * /`, `div`, `mod`, `^` |
| Relacionais e lógicos | `= <> < > <= >=`, `e`, `ou`, `nao`, `xou` |
| Saída e entrada | `escreva(...)`, `escreval(...)` com formatação `valor:largura:decimais`, `leia(...)` |
| Condição | `se ... entao ... senao ... fimse` |
| Escolha | `escolha x` / `caso 1, 2` / `caso 3 ate 5` / `outrocaso` / `fimescolha` (ou `caso` com condição) |
| Laços | `para i de 1 ate 10 [passo 2] faca ... fimpara`, `enquanto ... fimenquanto`, `repita ... ate`, `interrompa` |
| Subprogramas | `funcao nome(p: tipo): tipo ... retorne ... fimfuncao`, `procedimento ... fimprocedimento`, com variáveis locais e recursão |
| Funções prontas | `abs`, `int`, `raizq`, `quad`, `exp`, `log`, `logn`, `sen`, `cos`, `tan`, `pi`, `aleatorio`, `compr`, `maiusc`, `minusc`, `copia`, `pos`, `numpcarac`, `caracpnum` |

## Exemplo

```
algoritmo "funcoes"
var
   x: inteiro

funcao fatorial(n: inteiro): inteiro
inicio
   se n <= 1 entao
      retorne 1
   fimse
   retorne n * fatorial(n - 1)
fimfuncao

inicio
   para x de 1 ate 5 faca
      escreval(x, "! = ", fatorial(x))
   fimpara
fimalgoritmo
```

Outros exemplos ficam em [`exemplos/`](exemplos): operadores, se/senão, escolha, tabuada, laços, funções e procedimentos, textos e um com erro de propósito.

## Como rodar

Precisa só do **Python 3.10 ou mais novo** (o Tkinter já vem junto). Não há dependências externas.

```bash
python main.py                         # abre a IDE
python main.py exemplos/04_tabuada.alg # executa no terminal
python -m unittest                     # roda os testes
```

## Estrutura

```
main.py                 # abre a IDE ou executa um .alg no terminal
portugol/
  lexer.py              # análise léxica
  parser.py             # análise sintática
  arvore.py             # nós da árvore sintática
  semantico.py          # análise semântica e tabela de símbolos
  interpretador.py      # execução
  ide.py                # interface em Tkinter
  erros.py              # erros por fase, com linha
exemplos/               # programas .alg de exemplo
tests/                  # testes de cada fase (unittest)
assets/                 # prints da IDE
```

## Tecnologias

Python · Tkinter · só a biblioteca padrão

## Histórico

A primeira versão, entregue na disciplina, era um único arquivo com um botão para cada construção (`Operadores`, `Se senão`, `caso de uso`, `funcao`, `para_ate`) e usava `eval` para calcular as expressões. Ela continua no histórico do repositório. Esta versão reescreve o projeto com as fases separadas, uma árvore sintática de verdade, um interpretador sem `eval` e a IDE nova.
