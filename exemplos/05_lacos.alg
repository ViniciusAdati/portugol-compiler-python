algoritmo "lacos"
var
   i, soma: inteiro
inicio
   // enquanto: soma dos números de 1 a 100
   i <- 1
   soma <- 0
   enquanto i <= 100 faca
      soma <- soma + i
      i <- i + 1
   fimenquanto
   escreval("Soma de 1 a 100: ", soma)

   // repita ... ate: contagem regressiva
   i <- 5
   repita
      escreva(i, " ")
      i <- i - 1
   ate i = 0
   escreval("fogo!")

   // para com passo negativo
   para i de 10 ate 0 passo -2 faca
      escreva(i, " ")
   fimpara
   escreval()
fimalgoritmo
