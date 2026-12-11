algoritmo "textos"
var
   nome, inicial: caractere
   tamanho: inteiro
inicio
   nome <- "Visualg em Python"
   tamanho <- compr(nome)
   inicial <- copia(nome, 1, 1)
   escreval("Texto:      ", nome)
   escreval("Tamanho:    ", tamanho)
   escreval("Maiúsculas: ", maiusc(nome))
   escreval("Inicial:    ", inicial)
   escreval("'Python' começa na posição ", pos("Python", nome))
   escreval("Raiz de 2:  ", raizq(2):8:4)
fimalgoritmo
