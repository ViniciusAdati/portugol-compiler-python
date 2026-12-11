"""Análise sintática: monta a árvore (AST) a partir dos tokens.

Parser descendente recursivo. A precedência das expressões, da menor para a maior:
    ou, xou  >  e  >  nao  >  = <> < > <= >=  >  + -  >  * / div mod  >  - unário  >  ^
"""

from .lexer import Token
from .erros import ErroSintatico
from . import arvore as A

TIPO_CANONICO = {
    "inteiro": "inteiro",
    "real": "real",
    "caractere": "caractere",
    "literal": "caractere",
    "cadeia": "caractere",
    "logico": "logico",
}

FIM_DE_BLOCO = {
    "fimalgoritmo", "fimse", "senao", "fimescolha", "caso", "outrocaso",
    "fimpara", "fimenquanto", "ate", "fimrepita", "fimfuncao", "fimprocedimento",
}

OPS_RELACIONAIS = {"=", "==", "<>", "<", ">", "<=", ">="}


def descrever(token: Token) -> str:
    if token.tipo == "FIM":
        return "o fim do arquivo"
    return f"'{token.lexema}'"


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    # ---------- utilitários ----------

    @property
    def atual(self) -> Token:
        return self.tokens[self.pos]

    def espiar(self, deslocamento: int = 1) -> Token:
        return self.tokens[min(self.pos + deslocamento, len(self.tokens) - 1)]

    def avancar(self) -> Token:
        token = self.atual
        if token.tipo != "FIM":
            self.pos += 1
        return token

    def eh(self, tipo: str, valor=None, token: Token | None = None) -> bool:
        token = token or self.atual
        return token.tipo == tipo and (valor is None or token.valor == valor)

    def eh_palavra(self, *palavras: str) -> bool:
        return self.atual.tipo == "PALAVRA" and self.atual.valor in palavras

    def aceitar(self, tipo: str, valor=None) -> Token | None:
        if self.eh(tipo, valor):
            return self.avancar()
        return None

    def esperar(self, tipo: str, valor=None, descricao: str | None = None) -> Token:
        if self.eh(tipo, valor):
            return self.avancar()
        esperado = descricao or (f"'{valor}'" if valor else tipo.lower())
        raise ErroSintatico(
            f"esperava {esperado}, mas encontrou {descrever(self.atual)}",
            self.atual.linha, self.atual.coluna,
        )

    def esperar_palavra(self, palavra: str, contexto: str = "") -> Token:
        extra = f" {contexto}" if contexto else ""
        return self.esperar("PALAVRA", palavra, f"'{palavra}'{extra}")

    def esperar_tipo(self) -> str:
        token = self.esperar("TIPO", descricao="um tipo (inteiro, real, caractere ou logico)")
        return TIPO_CANONICO[token.valor]

    # ---------- programa e declarações ----------

    def programa(self) -> A.Programa:
        inicio = self.esperar_palavra("algoritmo", "no começo do programa")
        nome = "semnome"
        if self.eh("TEXTO"):
            nome = self.avancar().valor or "semnome"

        variaveis: list[A.DeclaracaoVar] = []
        subprogramas: list[A.Subprograma] = []
        while not self.eh_palavra("inicio"):
            if self.eh("FIM"):
                raise ErroSintatico("o programa precisa de um bloco 'inicio' ... 'fimalgoritmo'",
                                    self.atual.linha, self.atual.coluna)
            if self.aceitar("PALAVRA", "var"):
                continue
            if self.eh_palavra("funcao", "procedimento"):
                subprogramas.append(self.subprograma())
            elif self.inicio_declaracao():
                variaveis.append(self.declaracao())
            else:
                raise ErroSintatico(
                    f"antes de 'inicio' só podem vir declarações de variáveis e funções, "
                    f"mas encontrei {descrever(self.atual)}",
                    self.atual.linha, self.atual.coluna,
                )

        self.esperar_palavra("inicio")
        corpo = self.bloco()
        self.esperar_palavra("fimalgoritmo", "para fechar o algoritmo")
        if not self.eh("FIM"):
            raise ErroSintatico(f"código depois de 'fimalgoritmo': {descrever(self.atual)}",
                                self.atual.linha, self.atual.coluna)
        return A.Programa(inicio.linha, nome, variaveis, subprogramas, corpo)

    def inicio_declaracao(self) -> bool:
        """'inteiro a, b' ou 'a, b: inteiro'."""
        if self.eh("TIPO"):
            return True
        if not self.eh("ID"):
            return False
        k = 1
        while self.eh("DELIM", ",", self.espiar(k)) and self.eh("ID", token=self.espiar(k + 1)):
            k += 2
        return self.eh("DELIM", ":", self.espiar(k))

    def lista_ids(self) -> list[str]:
        nomes = [self.esperar("ID", descricao="o nome de uma variável").valor]
        while self.aceitar("DELIM", ","):
            nomes.append(self.esperar("ID", descricao="o nome de uma variável").valor)
        return nomes

    def declaracao(self) -> A.DeclaracaoVar:
        linha = self.atual.linha
        if self.eh("TIPO"):
            tipo = self.esperar_tipo()
            nomes = self.lista_ids()
        else:
            nomes = self.lista_ids()
            self.esperar("DELIM", ":")
            tipo = self.esperar_tipo()
        return A.DeclaracaoVar(linha, nomes, tipo)

    def subprograma(self) -> A.Subprograma:
        palavra = self.avancar()
        eh_funcao = palavra.valor == "funcao"
        fim = "fimfuncao" if eh_funcao else "fimprocedimento"
        nome = self.esperar("ID", descricao=f"o nome da {'função' if eh_funcao else 'procedimento'}").valor

        parametros: list[A.Parametro] = []
        if self.aceitar("DELIM", "("):
            if not self.eh("DELIM", ")"):
                while True:
                    self.aceitar("PALAVRA", "var")  # passagem por referência não é suportada; é ignorada
                    linha = self.atual.linha
                    nomes = self.lista_ids()
                    self.esperar("DELIM", ":")
                    tipo = self.esperar_tipo()
                    parametros += [A.Parametro(linha, n, tipo) for n in nomes]
                    if not (self.aceitar("DELIM", ",") or self.aceitar("DELIM", ";")):
                        break
            self.esperar("DELIM", ")")

        tipo_retorno = None
        if eh_funcao:
            self.esperar("DELIM", ":", "':' e o tipo de retorno da função")
            tipo_retorno = self.esperar_tipo()

        variaveis: list[A.DeclaracaoVar] = []
        while True:
            if self.aceitar("PALAVRA", "var"):
                continue
            if self.inicio_declaracao():
                variaveis.append(self.declaracao())
                continue
            break
        self.aceitar("PALAVRA", "inicio")  # opcional, como no Visualg
        corpo = self.bloco()
        self.esperar_palavra(fim, f"para fechar '{nome}'")
        return A.Subprograma(palavra.linha, nome, parametros, tipo_retorno, variaveis, corpo)

    # ---------- comandos ----------

    def bloco(self) -> list[A.No]:
        comandos = []
        while not self.eh("FIM") and not (self.atual.tipo == "PALAVRA" and self.atual.valor in FIM_DE_BLOCO):
            comandos.append(self.comando())
        return comandos

    def comando(self) -> A.No:
        t = self.atual
        if t.tipo == "PALAVRA":
            metodo = {
                "escreva": self.cmd_escreva,
                "escreval": self.cmd_escreva,
                "leia": self.cmd_leia,
                "se": self.cmd_se,
                "escolha": self.cmd_escolha,
                "para": self.cmd_para,
                "enquanto": self.cmd_enquanto,
                "repita": self.cmd_repita,
                "retorne": self.cmd_retorne,
                "retorno": self.cmd_retorne,
                "interrompa": self.cmd_interrompa,
            }.get(t.valor)
            if metodo:
                return metodo()
        if t.tipo == "ID":
            seguinte = self.espiar()
            if self.eh("OP", "<-", seguinte) or self.eh("OP", "=", seguinte):
                self.avancar()
                self.avancar()
                return A.Atribuicao(t.linha, t.valor, self.expressao())
            if self.eh("DELIM", "(", seguinte):
                return A.ChamadaComando(t.linha, self.chamada())
            raise ErroSintatico(
                f"depois de '{t.lexema}' esperava '<-' ou '=' (atribuição) ou '(' (chamada)",
                seguinte.linha, seguinte.coluna,
            )
        raise ErroSintatico(f"comando inesperado: {descrever(t)}", t.linha, t.coluna)

    def cmd_escreva(self) -> A.Escreva:
        t = self.avancar()
        argumentos: list[A.ArgEscrita] = []
        if self.aceitar("DELIM", "("):
            if not self.eh("DELIM", ")"):
                while True:
                    linha = self.atual.linha
                    expr = self.expressao()
                    largura = decimais = None
                    if self.aceitar("DELIM", ":"):
                        largura = self.expressao()
                        if self.aceitar("DELIM", ":"):
                            decimais = self.expressao()
                    argumentos.append(A.ArgEscrita(linha, expr, largura, decimais))
                    if not self.aceitar("DELIM", ","):
                        break
            self.esperar("DELIM", ")")
        return A.Escreva(t.linha, argumentos, t.valor == "escreval")

    def cmd_leia(self) -> A.Leia:
        t = self.avancar()
        self.esperar("DELIM", "(")
        nomes = self.lista_ids()
        self.esperar("DELIM", ")")
        return A.Leia(t.linha, nomes)

    def cmd_se(self) -> A.Se:
        t = self.avancar()
        condicao = self.expressao()
        self.esperar_palavra("entao", "depois da condição do 'se'")
        entao = self.bloco()
        senao = None
        if self.aceitar("PALAVRA", "senao"):
            senao = self.bloco()
        self.esperar_palavra("fimse", f"para fechar o 'se' da linha {t.linha}")
        return A.Se(t.linha, condicao, entao, senao)

    def cmd_escolha(self) -> A.Escolha:
        t = self.avancar()
        expressao = None
        if not self.eh_palavra("caso", "outrocaso", "fimescolha"):
            expressao = self.expressao()
        casos: list[A.Caso] = []
        outrocaso = None
        while self.eh_palavra("caso"):
            linha = self.avancar().linha
            valores = []
            while True:
                valor = self.expressao()
                ate = self.expressao() if self.aceitar("PALAVRA", "ate") else None
                valores.append((valor, ate))
                if not self.aceitar("DELIM", ","):
                    break
            self.aceitar("DELIM", ":")
            casos.append(A.Caso(linha, valores, self.bloco()))
        if self.aceitar("PALAVRA", "outrocaso"):
            self.aceitar("DELIM", ":")
            outrocaso = self.bloco()
        self.esperar_palavra("fimescolha", f"para fechar o 'escolha' da linha {t.linha}")
        return A.Escolha(t.linha, expressao, casos, outrocaso)

    def cmd_para(self) -> A.Para:
        t = self.avancar()
        variavel = self.esperar("ID", descricao="a variável de controle do 'para'").valor
        if not (self.aceitar("PALAVRA", "de") or self.aceitar("OP", "<-") or self.aceitar("OP", "=")):
            raise ErroSintatico(f"esperava 'de' depois de '{variavel}' no 'para'",
                                self.atual.linha, self.atual.coluna)
        inicio = self.expressao()
        self.esperar_palavra("ate", "no 'para'")
        fim = self.expressao()
        passo = self.expressao() if self.aceitar("PALAVRA", "passo") else None
        self.aceitar("PALAVRA", "faca")
        corpo = self.bloco()
        self.esperar_palavra("fimpara", f"para fechar o 'para' da linha {t.linha}")
        return A.Para(t.linha, variavel, inicio, fim, passo, corpo)

    def cmd_enquanto(self) -> A.Enquanto:
        t = self.avancar()
        condicao = self.expressao()
        self.aceitar("PALAVRA", "faca")
        corpo = self.bloco()
        self.esperar_palavra("fimenquanto", f"para fechar o 'enquanto' da linha {t.linha}")
        return A.Enquanto(t.linha, condicao, corpo)

    def cmd_repita(self) -> A.Repita:
        t = self.avancar()
        corpo = self.bloco()
        if self.aceitar("PALAVRA", "ate"):
            return A.Repita(t.linha, corpo, self.expressao())
        self.esperar_palavra("fimrepita", f"ou 'ate <condição>' para fechar o 'repita' da linha {t.linha}")
        return A.Repita(t.linha, corpo, None)

    def cmd_retorne(self) -> A.Retorne:
        t = self.avancar()
        termina = self.eh("FIM") or (self.atual.tipo == "PALAVRA" and self.atual.valor in FIM_DE_BLOCO) \
            or self.atual.linha != t.linha
        return A.Retorne(t.linha, None if termina else self.expressao())

    def cmd_interrompa(self) -> A.Interrompa:
        return A.Interrompa(self.avancar().linha)

    # ---------- expressões ----------

    def expressao(self) -> A.No:
        return self.ou()

    def ou(self) -> A.No:
        esquerda = self.e()
        while self.eh_palavra("ou", "xou"):
            op = self.avancar()
            esquerda = A.Binaria(op.linha, op.valor, esquerda, self.e())
        return esquerda

    def e(self) -> A.No:
        esquerda = self.nao()
        while self.eh_palavra("e"):
            op = self.avancar()
            esquerda = A.Binaria(op.linha, "e", esquerda, self.nao())
        return esquerda

    def nao(self) -> A.No:
        if self.eh_palavra("nao"):
            op = self.avancar()
            return A.Unaria(op.linha, "nao", self.nao())
        return self.relacional()

    def relacional(self) -> A.No:
        esquerda = self.soma()
        while self.atual.tipo == "OP" and self.atual.valor in OPS_RELACIONAIS:
            op = self.avancar()
            valor = "=" if op.valor == "==" else op.valor
            esquerda = A.Binaria(op.linha, valor, esquerda, self.soma())
        return esquerda

    def soma(self) -> A.No:
        esquerda = self.produto()
        while self.atual.tipo == "OP" and self.atual.valor in ("+", "-"):
            op = self.avancar()
            esquerda = A.Binaria(op.linha, op.valor, esquerda, self.produto())
        return esquerda

    def produto(self) -> A.No:
        esquerda = self.unario()
        while (self.atual.tipo == "OP" and self.atual.valor in ("*", "/", "\\", "%")) \
                or self.eh_palavra("div", "mod"):
            op = self.avancar()
            valor = {"\\": "div", "%": "mod"}.get(op.valor, op.valor)
            esquerda = A.Binaria(op.linha, valor, esquerda, self.unario())
        return esquerda

    def unario(self) -> A.No:
        if self.atual.tipo == "OP" and self.atual.valor in ("-", "+"):
            op = self.avancar()
            return A.Unaria(op.linha, op.valor, self.unario())
        return self.potencia()

    def potencia(self) -> A.No:
        base = self.primario()
        if self.aceitar("OP", "^"):
            # associativa à direita: 2 ^ 3 ^ 2 = 2 ^ 9
            return A.Binaria(base.linha, "^", base, self.unario())
        return base

    def primario(self) -> A.No:
        t = self.atual
        if t.tipo in ("INTEIRO", "REAL", "TEXTO"):
            self.avancar()
            return A.Literal(t.linha, t.valor)
        if self.eh_palavra("verdadeiro", "falso"):
            self.avancar()
            return A.Literal(t.linha, t.valor == "verdadeiro")
        if t.tipo == "ID":
            if self.eh("DELIM", "(", self.espiar()):
                return self.chamada()
            self.avancar()
            return A.Variavel(t.linha, t.valor)
        if self.aceitar("DELIM", "("):
            expr = self.expressao()
            self.esperar("DELIM", ")", "')' para fechar o parêntese")
            return expr
        raise ErroSintatico(f"esperava um valor ou expressão, mas encontrou {descrever(t)}",
                            t.linha, t.coluna)

    def chamada(self) -> A.Chamada:
        nome = self.avancar()
        self.esperar("DELIM", "(")
        argumentos = []
        if not self.eh("DELIM", ")"):
            argumentos.append(self.expressao())
            while self.aceitar("DELIM", ","):
                argumentos.append(self.expressao())
        self.esperar("DELIM", ")", f"')' para fechar a chamada de '{nome.lexema}'")
        return A.Chamada(nome.linha, nome.valor, argumentos)


def analisar_sintatico(tokens: list[Token]) -> A.Programa:
    return Parser(tokens).programa()
