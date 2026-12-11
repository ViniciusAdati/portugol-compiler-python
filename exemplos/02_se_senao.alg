algoritmo "classifica_nota"
var
   nota: real
inicio
   nota <- 7.5
   se nota >= 9 entao
      escreval("Conceito A")
   senão
      se nota >= 7 entao
         escreval("Conceito B")
      senao
         escreval("Conceito C")
      fimse
   fimse
fimalgoritmo
