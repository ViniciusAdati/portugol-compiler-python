"""Análise semântica: confere nomes e chamadas antes de executar.

Verifica variáveis não declaradas, declarações repetidas, funções inexistentes,
número de argumentos e 'retorne' fora de função. Os tipos são conferidos na execução.
"""

from dataclasses import dataclass, field

from . import arvore as A
from .erros import ErroSemantico

# nome -> (mínimo, máximo) de argumentos
EMBUTIDAS = {
    "abs": (1, 1), "int": (1, 1), "raizq": (1, 1), "quad": (1, 1), "exp": (2, 2),
    "log": (1, 1), "logn": (1, 1), "sen": (1, 1), "cos": (1, 1), "tan": (1, 1),
    "pi": (0, 0), "aleatorio": (0, 2),
    "compr": (1, 1), "maiusc": (1, 1), "minusc": (1, 1), "copia": (3, 3), "pos": (2, 2),
    "numpcarac": (1, 1), "caracpnum": (1, 1),
}


@dataclass
class Simbolo:
    nome: str
    categoria: str  # variável, parâmetro, função, procedimento
    tipo: str
    escopo: str
    linha: int


@dataclass
class TabelaDeSimbolos:
    simbolos: list[Simbolo] = field(default_factory=list)


class AnalisadorSemantico:
    def __init__(self, programa: A.Programa):
        self.programa = programa
        self.tabela = TabelaDeSimbolos()
        self.globais: dict[str, str] = {}
        self.subprogramas: dict[str, A.Subprograma] = {}

    def declarar(self, escopo: dict[str, str], nome: str, tipo: str, linha: int,
                 categoria: str, nome_escopo: str) -> None:
        if nome in escopo:
            raise ErroSemantico(f"'{nome}' já foi declarada neste escopo", linha)
        escopo[nome] = tipo
        self.tabela.simbolos.append(Simbolo(nome, categoria, tipo, nome_escopo, linha))

    def analisar(self) -> TabelaDeSimbolos:
        p = self.programa
        for decl in p.variaveis:
            for nome in decl.nomes:
                self.declarar(self.globais, nome, decl.tipo, decl.linha, "variável", "global")

        for sub in p.subprogramas:
            if sub.nome in self.subprogramas or sub.nome in self.globais or sub.nome in EMBUTIDAS:
                raise ErroSemantico(f"o nome '{sub.nome}' já está em uso", sub.linha)
            self.subprogramas[sub.nome] = sub
            categoria = "função" if sub.tipo_retorno else "procedimento"
            self.tabela.simbolos.append(
                Simbolo(sub.nome, categoria, sub.tipo_retorno or "—", "global", sub.linha))

        for sub in p.subprogramas:
            locais: dict[str, str] = {}
            for par in sub.parametros:
                self.declarar(locais, par.nome, par.tipo, par.linha, "parâmetro", sub.nome)
            for decl in sub.variaveis:
                for nome in decl.nomes:
                    self.declarar(locais, nome, decl.tipo, decl.linha, "variável", sub.nome)
            self.bloco(sub.corpo, {**self.globais, **locais}, sub)

        self.bloco(p.corpo, self.globais, None)
        return self.tabela

    # ---------- comandos ----------

    def bloco(self, comandos: list[A.No], escopo: dict[str, str], sub: A.Subprograma | None) -> None:
        for cmd in comandos:
            self.comando(cmd, escopo, sub)

    def variavel(self, nome: str, linha: int, escopo: dict[str, str]) -> None:
        if nome not in escopo:
            if nome in self.subprogramas:
                raise ErroSemantico(f"'{nome}' é uma função; chame com parênteses: {nome}(...)", linha)
            raise ErroSemantico(f"a variável '{nome}' não foi declarada", linha)

    def comando(self, c: A.No, escopo: dict[str, str], sub: A.Subprograma | None) -> None:
        if isinstance(c, A.Atribuicao):
            if sub and sub.tipo_retorno and c.nome == sub.nome:
                pass  # estilo Pascal: nomeDaFuncao <- valor equivale a retorne
            else:
                self.variavel(c.nome, c.linha, escopo)
            self.expr(c.expressao, escopo)
        elif isinstance(c, A.Escreva):
            for arg in c.argumentos:
                self.expr(arg.expressao, escopo)
                if arg.largura:
                    self.expr(arg.largura, escopo)
                if arg.decimais:
                    self.expr(arg.decimais, escopo)
        elif isinstance(c, A.Leia):
            for nome in c.nomes:
                self.variavel(nome, c.linha, escopo)
        elif isinstance(c, A.Se):
            self.expr(c.condicao, escopo)
            self.bloco(c.entao, escopo, sub)
            if c.senao:
                self.bloco(c.senao, escopo, sub)
        elif isinstance(c, A.Escolha):
            if c.expressao:
                self.expr(c.expressao, escopo)
            for caso in c.casos:
                for valor, ate in caso.valores:
                    self.expr(valor, escopo)
                    if ate:
                        self.expr(ate, escopo)
                self.bloco(caso.corpo, escopo, sub)
            if c.outrocaso:
                self.bloco(c.outrocaso, escopo, sub)
        elif isinstance(c, A.Para):
            self.variavel(c.variavel, c.linha, escopo)
            for e in (c.inicio, c.fim, c.passo):
                if e:
                    self.expr(e, escopo)
            self.bloco(c.corpo, escopo, sub)
        elif isinstance(c, (A.Enquanto, A.Repita)):
            if c.condicao:
                self.expr(c.condicao, escopo)
            self.bloco(c.corpo, escopo, sub)
        elif isinstance(c, A.Retorne):
            if sub is None:
                raise ErroSemantico("'retorne' só pode ser usado dentro de uma função", c.linha)
            if sub.tipo_retorno and c.expressao is None:
                raise ErroSemantico(f"a função '{sub.nome}' precisa retornar um valor", c.linha)
            if not sub.tipo_retorno and c.expressao is not None:
                raise ErroSemantico(f"o procedimento '{sub.nome}' não retorna valor", c.linha)
            if c.expressao:
                self.expr(c.expressao, escopo)
        elif isinstance(c, A.ChamadaComando):
            self.chamada(c.chamada, escopo, como_comando=True)

    # ---------- expressões ----------

    def expr(self, e: A.No, escopo: dict[str, str]) -> None:
        if isinstance(e, A.Variavel):
            if e.nome == "pi" and e.nome not in escopo:
                return
            self.variavel(e.nome, e.linha, escopo)
        elif isinstance(e, A.Binaria):
            self.expr(e.esquerda, escopo)
            self.expr(e.direita, escopo)
        elif isinstance(e, A.Unaria):
            self.expr(e.operando, escopo)
        elif isinstance(e, A.Chamada):
            self.chamada(e, escopo, como_comando=False)

    def chamada(self, c: A.Chamada, escopo: dict[str, str], como_comando: bool) -> None:
        n = len(c.argumentos)
        if c.nome in self.subprogramas:
            sub = self.subprogramas[c.nome]
            esperado = len(sub.parametros)
            if n != esperado:
                raise ErroSemantico(
                    f"'{c.nome}' espera {esperado} argumento(s), mas recebeu {n}", c.linha)
            if not como_comando and not sub.tipo_retorno:
                raise ErroSemantico(
                    f"'{c.nome}' é um procedimento e não devolve valor para usar em expressão", c.linha)
        elif c.nome in EMBUTIDAS:
            minimo, maximo = EMBUTIDAS[c.nome]
            if not minimo <= n <= maximo:
                faixa = str(minimo) if minimo == maximo else f"{minimo} a {maximo}"
                raise ErroSemantico(f"'{c.nome}' espera {faixa} argumento(s), mas recebeu {n}", c.linha)
        else:
            raise ErroSemantico(f"a função '{c.nome}' não existe", c.linha)
        for arg in c.argumentos:
            self.expr(arg, escopo)


def analisar_semantico(programa: A.Programa) -> TabelaDeSimbolos:
    return AnalisadorSemantico(programa).analisar()
