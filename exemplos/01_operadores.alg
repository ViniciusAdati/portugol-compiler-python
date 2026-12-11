algoritmo "operadores"
// Operadores aritméticos, relacionais e lógicos
var
   a, b: inteiro
   media: real
   aprovado: logico
inicio
   a <- 17
   b <- 5
   escreval("a + b   = ", a + b)
   escreval("a - b   = ", a - b)
   escreval("a * b   = ", a * b)
   escreval("a / b   = ", a / b)
   escreval("a div b = ", a div b)
   escreval("a mod b = ", a mod b)
   escreval("a ^ 2   = ", a ^ 2)
   media <- (a + b) / 2
   escreval("média   = ", media:6:2)
   aprovado <- (media >= 6) e nao (a = b)
   escreval("aprovado? ", aprovado)
fimalgoritmo
