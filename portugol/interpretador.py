"""Execução: percorre a árvore sintática e roda o programa.

A entrada e a saída são funções recebidas de fora, então o mesmo interpretador
serve para o terminal (input/print) e para a IDE (caixa de diálogo e console).
"""

import math
import random
from collections.abc import Callable

from . import arvore as A
from .erros import ErroExecucao

LIMITE_PASSOS = 2_000_000
LIMITE_RECURSAO = 400

VALOR_PADRAO = {"inteiro": 0, "real": 0.0, "caractere": "", "logico": False}
NOME_TIPO = {int: "inteiro", float: "real", str: "caractere", bool: "logico"}


class _Retorno(Exception):
    def __init__(self, valor):
        self.valor = valor


class _Interrompa(Exception):
    pass


def tipo_de(valor) -> str:
    return NOME_TIPO[type(valor)]


def formatar(valor) -> str:
    """Como o Visualg mostra cada valor."""
    if isinstance(valor, bool):
        return "VERDADEIRO" if valor else "FALSO"
    if isinstance(valor, float):
        if valor == int(valor) and abs(valor) < 1e15:
            return str(int(valor))
        return f"{valor:.10g}"
    return str(valor)


class Ambiente:
    def __init__(self, valores: dict, tipos: dict[str, str], pai: "Ambiente | None" = None, nome="global"):
        self.valores = valores
        self.tipos = tipos
        self.pai = pai
        self.nome = nome

    def achar(self, nome: str) -> "Ambiente":
        amb = self
        while amb is not None:
            if nome in amb.valores:
                return amb
            amb = amb.pai
        raise KeyError(nome)


class Interpretador:
    def __init__(self, programa: A.Programa,
                 saida: Callable[[str], None] = lambda s: print(s, end=""),
                 entrada: Callable[[str], str | None] = input):
        self.programa = programa
        self.saida = saida
        self.entrada = entrada
        self.subprogramas = {s.nome: s for s in programa.subprogramas}
        self.passos = 0
        self.profundidade = 0
        tipos = {}
        for decl in programa.variaveis:
            for nome in decl.nomes:
                tipos[nome] = decl.tipo
        self.globais = Ambiente({n: VALOR_PADRAO[t] for n, t in tipos.items()}, tipos)

    # ---------- utilitários ----------

    def passo(self, linha: int) -> None:
        self.passos += 1
        if self.passos > LIMITE_PASSOS:
            raise ErroExecucao(
                "o programa passou de 2 milhões de passos; pode ser um laço infinito", linha)

    def converter(self, valor, tipo: str, nome: str, linha: int):
        """Regras de atribuição: inteiro vira real, o resto precisa ser do tipo certo."""
        atual = tipo_de(valor)
        if atual == tipo:
            return valor
        if tipo == "real" and atual == "inteiro":
            return float(valor)
        if tipo == "inteiro" and atual == "real":
            if valor == int(valor):
                return int(valor)
            raise ErroExecucao(
                f"'{nome}' é inteiro e não pode receber o real {formatar(valor)}; "
                f"use int(...) ou a divisão inteira 'div'", linha)
        raise ErroExecucao(f"'{nome}' é {tipo} e não pode receber um valor {atual} ({formatar(valor)})", linha)

    def atribuir(self, amb: Ambiente, nome: str, valor, linha: int) -> None:
        dono = amb.achar(nome)
        dono.valores[nome] = self.converter(valor, dono.tipos[nome], nome, linha)

    # ---------- execução ----------

    def executar(self) -> dict:
        try:
            self.bloco(self.programa.corpo, self.globais)
        except _Interrompa:
            pass
        return self.globais.valores

    def bloco(self, comandos: list[A.No], amb: Ambiente) -> None:
        for cmd in comandos:
            self.comando(cmd, amb)

    def comando(self, c: A.No, amb: Ambiente) -> None:
        self.passo(c.linha)
        metodo = getattr(self, "cmd_" + type(c).__name__)
        metodo(c, amb)

    def cmd_Atribuicao(self, c: A.Atribuicao, amb: Ambiente) -> None:
        valor = self.avaliar(c.expressao, amb)
        if amb.nome == c.nome and "$retorno" in amb.valores:
            # estilo Pascal: nomeDaFuncao <- valor
            amb.valores["$retorno"] = self.converter(valor, amb.tipos["$retorno"], c.nome, c.linha)
            return
        self.atribuir(amb, c.nome, valor, c.linha)

    def cmd_Escreva(self, c: A.Escreva, amb: Ambiente) -> None:
        partes = []
        for arg in c.argumentos:
            valor = self.avaliar(arg.expressao, amb)
            if arg.largura is not None:
                largura = self.inteiro(self.avaliar(arg.largura, amb), arg.linha, "a largura")
                if arg.decimais is not None and isinstance(valor, (int, float)) and not isinstance(valor, bool):
                    decimais = self.inteiro(self.avaliar(arg.decimais, amb), arg.linha, "as casas decimais")
                    texto = f"{float(valor):.{decimais}f}"
                else:
                    texto = formatar(valor)
                partes.append(texto.rjust(largura))
            else:
                partes.append(formatar(valor))
        self.saida("".join(partes) + ("\n" if c.quebra_linha else ""))

    def cmd_Leia(self, c: A.Leia, amb: Ambiente) -> None:
        for nome in c.nomes:
            dono = amb.achar(nome)
            tipo = dono.tipos[nome]
            texto = self.entrada(f"Digite um valor {tipo} para '{nome}':")
            if texto is None:
                raise ErroExecucao(f"leitura de '{nome}' cancelada", c.linha)
            texto = texto.strip()
            try:
                if tipo == "inteiro":
                    valor = int(texto)
                elif tipo == "real":
                    valor = float(texto.replace(",", "."))
                elif tipo == "logico":
                    t = texto.lower()
                    if t not in ("verdadeiro", "falso", "v", "f"):
                        raise ValueError
                    valor = t.startswith("v")
                else:
                    valor = texto
            except ValueError:
                raise ErroExecucao(f"'{texto}' não é um valor {tipo} válido para '{nome}'", c.linha) from None
            dono.valores[nome] = valor
            self.saida(formatar(valor) + "\n")  # eco, como no console do Visualg

    def cmd_Se(self, c: A.Se, amb: Ambiente) -> None:
        if self.logico(self.avaliar(c.condicao, amb), c.linha, "a condição do 'se'"):
            self.bloco(c.entao, amb)
        elif c.senao is not None:
            self.bloco(c.senao, amb)

    def cmd_Escolha(self, c: A.Escolha, amb: Ambiente) -> None:
        alvo = self.avaliar(c.expressao, amb) if c.expressao else None
        for caso in c.casos:
            for valor_no, ate_no in caso.valores:
                valor = self.avaliar(valor_no, amb)
                if c.expressao is None:
                    casou = self.logico(valor, caso.linha, "a condição do 'caso'")
                elif ate_no is not None:
                    casou = self.comparar("<=", valor, alvo, caso.linha) and \
                        self.comparar("<=", alvo, self.avaliar(ate_no, amb), caso.linha)
                else:
                    casou = self.comparar("=", alvo, valor, caso.linha)
                if casou:
                    self.bloco(caso.corpo, amb)
                    return
        if c.outrocaso is not None:
            self.bloco(c.outrocaso, amb)

    def cmd_Para(self, c: A.Para, amb: Ambiente) -> None:
        inicio = self.avaliar(c.inicio, amb)
        fim = self.avaliar(c.fim, amb)
        passo = self.avaliar(c.passo, amb) if c.passo else 1
        for v, nome in ((inicio, "o início"), (fim, "o fim"), (passo, "o passo")):
            self.inteiro(v, c.linha, f"{nome} do 'para'")
        if passo == 0:
            raise ErroExecucao("o passo do 'para' não pode ser 0", c.linha)
        i = inicio
        try:
            while (i <= fim) if passo > 0 else (i >= fim):
                self.atribuir(amb, c.variavel, i, c.linha)
                self.bloco(c.corpo, amb)
                self.passo(c.linha)
                i += passo
        except _Interrompa:
            return
        self.atribuir(amb, c.variavel, i, c.linha)

    def cmd_Enquanto(self, c: A.Enquanto, amb: Ambiente) -> None:
        try:
            while self.logico(self.avaliar(c.condicao, amb), c.linha, "a condição do 'enquanto'"):
                self.bloco(c.corpo, amb)
                self.passo(c.linha)
        except _Interrompa:
            pass

    def cmd_Repita(self, c: A.Repita, amb: Ambiente) -> None:
        try:
            while True:
                self.bloco(c.corpo, amb)
                self.passo(c.linha)
                if c.condicao is not None and \
                        self.logico(self.avaliar(c.condicao, amb), c.linha, "a condição do 'ate'"):
                    break
        except _Interrompa:
            pass

    def cmd_Retorne(self, c: A.Retorne, amb: Ambiente) -> None:
        raise _Retorno(self.avaliar(c.expressao, amb) if c.expressao else None)

    def cmd_Interrompa(self, c: A.Interrompa, amb: Ambiente) -> None:
        raise _Interrompa()

    def cmd_ChamadaComando(self, c: A.ChamadaComando, amb: Ambiente) -> None:
        self.avaliar(c.chamada, amb)

    # ---------- expressões ----------

    def inteiro(self, valor, linha: int, oque: str) -> int:
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise ErroExecucao(f"{oque} precisa ser inteiro, mas é {tipo_de(valor)}", linha)
        return valor

    def logico(self, valor, linha: int, oque: str) -> bool:
        if not isinstance(valor, bool):
            raise ErroExecucao(f"{oque} precisa ser lógica (verdadeiro/falso), mas é {tipo_de(valor)}", linha)
        return valor

    def numero(self, valor, linha: int, op: str):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ErroExecucao(f"o operador '{op}' precisa de números, mas recebeu {tipo_de(valor)}", linha)
        return valor

    def comparar(self, op: str, a, b, linha: int) -> bool:
        numericos = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b))
        if not numericos and type(a) is not type(b):
            raise ErroExecucao(f"não dá para comparar {tipo_de(a)} com {tipo_de(b)}", linha)
        if op in ("<", ">", "<=", ">=") and isinstance(a, bool):
            raise ErroExecucao(f"o operador '{op}' não se aplica a valores lógicos", linha)
        if isinstance(a, str):
            a, b = a.lower(), b.lower()  # o Visualg compara textos sem diferenciar maiúsculas
        return {
            "=": a == b, "<>": a != b, "<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b,
        }[op]

    def avaliar(self, e: A.No, amb: Ambiente):
        if isinstance(e, A.Literal):
            return e.valor
        if isinstance(e, A.Variavel):
            try:
                return amb.achar(e.nome).valores[e.nome]
            except KeyError:
                if e.nome == "pi":
                    return math.pi
                raise ErroExecucao(f"a variável '{e.nome}' não existe", e.linha) from None
        if isinstance(e, A.Unaria):
            v = self.avaliar(e.operando, amb)
            if e.op == "nao":
                return not self.logico(v, e.linha, "o operando de 'nao'")
            v = self.numero(v, e.linha, e.op)
            return -v if e.op == "-" else v
        if isinstance(e, A.Binaria):
            return self.binaria(e, amb)
        if isinstance(e, A.Chamada):
            return self.chamar(e, amb)
        raise ErroExecucao(f"expressão desconhecida {type(e).__name__}", e.linha)

    def binaria(self, e: A.Binaria, amb: Ambiente):
        op = e.op
        if op in ("e", "ou"):
            a = self.logico(self.avaliar(e.esquerda, amb), e.linha, f"o lado esquerdo de '{op}'")
            if op == "e" and not a:
                return False
            if op == "ou" and a:
                return True
            return self.logico(self.avaliar(e.direita, amb), e.linha, f"o lado direito de '{op}'")
        a = self.avaliar(e.esquerda, amb)
        b = self.avaliar(e.direita, amb)
        if op == "xou":
            return self.logico(a, e.linha, "'xou'") != self.logico(b, e.linha, "'xou'")
        if op in ("=", "<>", "<", ">", "<=", ">="):
            return self.comparar(op, a, b, e.linha)
        if op == "+" and isinstance(a, str) and isinstance(b, str):
            return a + b
        if op == "+" and (isinstance(a, str) or isinstance(b, str)):
            raise ErroExecucao(
                f"não dá para somar {tipo_de(a)} com {tipo_de(b)}; para juntar textos, os dois lados "
                f"precisam ser caractere", e.linha)
        a = self.numero(a, e.linha, op)
        b = self.numero(b, e.linha, op)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "^":
            if isinstance(a, int) and isinstance(b, int) and b >= 0:
                return a ** b
            if a < 0 and b != int(b):
                raise ErroExecucao("potência de número negativo com expoente fracionário", e.linha)
            return float(a) ** b
        if op in ("/", "div", "mod") and b == 0:
            raise ErroExecucao("divisão por zero", e.linha)
        if op == "/":
            return a / b
        a = self.inteiro(a, e.linha, f"o lado esquerdo de '{op}'")
        b = self.inteiro(b, e.linha, f"o lado direito de '{op}'")
        if op == "div":
            return int(a / b)  # trunca em direção a zero, como o Visualg
        return a - b * int(a / b)  # mod com o mesmo sinal do dividendo

    # ---------- funções ----------

    def chamar(self, c: A.Chamada, amb: Ambiente):
        args = [self.avaliar(a, amb) for a in c.argumentos]
        if c.nome in self.subprogramas:
            return self.chamar_subprograma(self.subprogramas[c.nome], args, c.linha)
        return self.embutida(c.nome, args, c.linha)

    def chamar_subprograma(self, sub: A.Subprograma, args: list, linha: int):
        self.profundidade += 1
        if self.profundidade > LIMITE_RECURSAO:
            raise ErroExecucao(f"recursão profunda demais em '{sub.nome}' (mais de {LIMITE_RECURSAO} chamadas)",
                               linha)
        try:
            tipos, valores = {}, {}
            for par, valor in zip(sub.parametros, args):
                tipos[par.nome] = par.tipo
                valores[par.nome] = self.converter(valor, par.tipo, par.nome, linha)
            for decl in sub.variaveis:
                for nome in decl.nomes:
                    tipos[nome] = decl.tipo
                    valores[nome] = VALOR_PADRAO[decl.tipo]
            if sub.tipo_retorno:
                tipos["$retorno"] = sub.tipo_retorno
                valores["$retorno"] = VALOR_PADRAO[sub.tipo_retorno]
            local = Ambiente(valores, tipos, self.globais, sub.nome)
            try:
                self.bloco(sub.corpo, local)
            except _Retorno as r:
                if sub.tipo_retorno:
                    return self.converter(r.valor, sub.tipo_retorno, f"retorno de {sub.nome}", linha)
                return None
            return valores.get("$retorno")
        finally:
            self.profundidade -= 1

    def embutida(self, nome: str, args: list, linha: int):
        def num(i=0):
            return self.numero(args[i], linha, nome)

        def texto(i=0):
            if not isinstance(args[i], str):
                raise ErroExecucao(f"'{nome}' precisa de um texto, mas recebeu {tipo_de(args[i])}", linha)
            return args[i]

        try:
            match nome:
                case "abs":
                    return abs(num())
                case "int":
                    return int(num())
                case "raizq":
                    if num() < 0:
                        raise ErroExecucao("raiz quadrada de número negativo", linha)
                    return math.sqrt(num())
                case "quad":
                    return num() ** 2
                case "exp":
                    return float(num(0) ** num(1))
                case "log":
                    return math.log10(num())
                case "logn":
                    return math.log(num())
                case "sen":
                    return math.sin(num())
                case "cos":
                    return math.cos(num())
                case "tan":
                    return math.tan(num())
                case "pi":
                    return math.pi
                case "aleatorio":
                    if not args:
                        return random.random()
                    if len(args) == 1:
                        return random.randint(0, self.inteiro(args[0], linha, "o limite"))
                    return random.randint(self.inteiro(args[0], linha, "o mínimo"),
                                          self.inteiro(args[1], linha, "o máximo"))
                case "compr":
                    return len(texto())
                case "maiusc":
                    return texto().upper()
                case "minusc":
                    return texto().lower()
                case "copia":
                    s = texto()
                    ini = self.inteiro(args[1], linha, "a posição")
                    n = self.inteiro(args[2], linha, "a quantidade")
                    return s[max(ini - 1, 0):max(ini - 1, 0) + max(n, 0)]
                case "pos":
                    return texto(1).find(texto(0)) + 1
                case "numpcarac":
                    return formatar(num())
                case "caracpnum":
                    s = texto().strip().replace(",", ".")
                    return int(s) if s.lstrip("-").isdigit() else float(s)
        except (ValueError, OverflowError) as erro:
            raise ErroExecucao(f"erro em '{nome}': {erro}", linha) from None
        raise ErroExecucao(f"a função '{nome}' não existe", linha)


def executar(programa: A.Programa, saida=None, entrada=None) -> dict:
    kwargs = {}
    if saida:
        kwargs["saida"] = saida
    if entrada:
        kwargs["entrada"] = entrada
    return Interpretador(programa, **kwargs).executar()
