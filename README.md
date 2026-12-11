# Compilador de Visualg (Portugol) em Python

Projeto acadêmico da disciplina de **Compiladores** (Engenharia da Computação, IFSP): um analisador e interpretador de códigos em **Visualg (Portugol)**, a linguagem usada para ensinar lógica de programação, feito em Python com interface gráfica.

![Interface do analisador](assets/image.png)

## O que ele faz

Você digita o algoritmo em Visualg na janela e escolhe o que analisar. O programa valida a estrutura (`algoritmo`, `inicio`, `fimalgoritmo`), lê as declarações de variáveis, executa os comandos e mostra o resultado ou o erro encontrado.

Construções suportadas, cada uma com seu botão:

| Botão | Construção |
|---|---|
| Operadores | declarações (`inteiro`, `real`, `caractere`, `logico`), atribuições, operações aritméticas, `escreva` e `leia` |
| Se senão | `se ... entao ... senão ... fimse` |
| caso de uso | `escolha ... caso ... outrocaso ... fimescolha` |
| funcao | `funcao ... retorno ... fimfuncao` |
| para_ate | laço `para ... fimpara` |

## Exemplo

```
algoritmo "soma_simples"
// Função: soma dois números inteiros
inteiro resultado

funcao soma(a: inteiro, b: inteiro): inteiro
    retorno a + b
fimfuncao

inicio
    resultado = soma(7, 5)
    escreva("Resultado da soma: ", resultado)
fimalgoritmo
```

## Tecnologias

Python · Tkinter (interface) · expressões regulares (`re`) para a análise léxica

## Como rodar

Precisa só do Python 3 (o Tkinter já vem junto):

```bash
python Segunda-versao-compiladores-visualg.py
```
