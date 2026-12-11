"""Nós da árvore sintática (AST) gerada pelo parser."""

from dataclasses import dataclass, field


@dataclass
class No:
    linha: int


# ---------- Expressões ----------

@dataclass
class Literal(No):
    valor: object  # int, float, str ou bool


@dataclass
class Variavel(No):
    nome: str


@dataclass
class Binaria(No):
    op: str
    esquerda: No
    direita: No


@dataclass
class Unaria(No):
    op: str  # "-", "+" ou "nao"
    operando: No


@dataclass
class Chamada(No):
    nome: str
    argumentos: list[No]


# ---------- Comandos ----------

@dataclass
class Atribuicao(No):
    nome: str
    expressao: No


@dataclass
class ArgEscrita(No):
    expressao: No
    largura: No | None = None
    decimais: No | None = None


@dataclass
class Escreva(No):
    argumentos: list[ArgEscrita]
    quebra_linha: bool  # escreval


@dataclass
class Leia(No):
    nomes: list[str]


@dataclass
class Se(No):
    condicao: No
    entao: list[No]
    senao: list[No] | None


@dataclass
class Caso(No):
    valores: list[tuple[No, No | None]]  # (valor, ate) -> "caso 1, 3 ate 5"
    corpo: list[No]


@dataclass
class Escolha(No):
    expressao: No | None  # None: cada caso é uma condição ("caso x > 5")
    casos: list[Caso]
    outrocaso: list[No] | None


@dataclass
class Para(No):
    variavel: str
    inicio: No
    fim: No
    passo: No | None
    corpo: list[No]


@dataclass
class Enquanto(No):
    condicao: No
    corpo: list[No]


@dataclass
class Repita(No):
    corpo: list[No]
    condicao: No | None  # repita ... ate <condicao>; None em "fimrepita"


@dataclass
class Retorne(No):
    expressao: No | None


@dataclass
class Interrompa(No):
    pass


@dataclass
class ChamadaComando(No):
    chamada: Chamada


# ---------- Declarações ----------

@dataclass
class DeclaracaoVar(No):
    nomes: list[str]
    tipo: str  # inteiro, real, caractere ou logico


@dataclass
class Parametro(No):
    nome: str
    tipo: str


@dataclass
class Subprograma(No):
    nome: str
    parametros: list[Parametro]
    tipo_retorno: str | None  # None para procedimento
    variaveis: list[DeclaracaoVar]
    corpo: list[No]


@dataclass
class Programa(No):
    nome: str
    variaveis: list[DeclaracaoVar]
    subprogramas: list[Subprograma]
    corpo: list[No] = field(default_factory=list)
