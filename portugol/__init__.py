"""Compilador/interpretador de Visualg (Portugol) em Python.

Fases: análise léxica -> sintática -> semântica -> execução.
"""

from dataclasses import dataclass, field

from .erros import ErroPortugol, ErroLexico, ErroSintatico, ErroSemantico, ErroExecucao
from .lexer import Token, analisar_lexico
from .parser import analisar_sintatico
from .semantico import TabelaDeSimbolos, analisar_semantico
from .interpretador import Interpretador, formatar, executar
from . import arvore

__all__ = [
    "compilar", "Compilacao", "executar", "formatar", "Interpretador", "Token", "arvore",
    "ErroPortugol", "ErroLexico", "ErroSintatico", "ErroSemantico", "ErroExecucao",
]


@dataclass
class Compilacao:
    """Resultado das três fases de análise. Se 'erro' não for None, a fase que falhou parou ali."""
    tokens: list[Token] = field(default_factory=list)
    programa: arvore.Programa | None = None
    tabela: TabelaDeSimbolos | None = None
    erro: ErroPortugol | None = None

    @property
    def ok(self) -> bool:
        return self.erro is None


def compilar(codigo: str) -> Compilacao:
    resultado = Compilacao()
    try:
        resultado.tokens = analisar_lexico(codigo)
        resultado.programa = analisar_sintatico(resultado.tokens)
        resultado.tabela = analisar_semantico(resultado.programa)
    except ErroPortugol as erro:
        resultado.erro = erro
    return resultado
