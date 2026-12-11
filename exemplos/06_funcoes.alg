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

funcao ehPrimo(n: inteiro): logico
var
   d: inteiro
inicio
   se n < 2 entao
      retorne falso
   fimse
   d <- 2
   enquanto d * d <= n faca
      se n mod d = 0 entao
         retorne falso
      fimse
      d <- d + 1
   fimenquanto
   retorne verdadeiro
fimfuncao

procedimento linha(tamanho: inteiro)
var
   i: inteiro
inicio
   para i de 1 ate tamanho faca
      escreva("-")
   fimpara
   escreval()
fimprocedimento

inicio
   linha(24)
   para x de 1 ate 10 faca
      escreva(x:2, "! = ", fatorial(x):8)
      se ehPrimo(x) entao
         escreva("   (primo)")
      fimse
      escreval()
   fimpara
   linha(24)
fimalgoritmo
