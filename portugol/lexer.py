"""Análise léxica: transforma o texto do algoritmo em uma lista de tokens."""

from dataclasses import dataclass
import unicodedata

from .erros import ErroLexico

PALAVRAS_RESERVADAS = {
    "algoritmo", "var", "inicio", "fimalgoritmo",
    "verdadeiro", "falso", "e", "ou", "nao", "xou", "div", "mod",
    "se", "entao", "senao", "fimse",
    "escolha", "caso", "outrocaso", "fimescolha",
    "para", "de", "ate", "passo", "faca", "fimpara",
    "enquanto", "fimenquanto", "repita", "fimrepita",
    "funcao", "fimfuncao", "procedimento", "fimprocedimento",
    "retorne", "retorno", "interrompa",
    "escreva", "escreval", "leia",
}

TIPOS = {"inteiro", "real", "caractere", "literal", "cadeia", "logico"}

# Operadores com dois caracteres vêm antes dos de um, para "<=" não virar "<" e "=".
OPERADORES = ["<-", "<=", ">=", "<>", "==", "=", "<", ">", "+", "-", "*", "/", "\\", "%", "^"]
DELIMITADORES = ["(", ")", ",", ";", ":"]


@dataclass
class Token:
    tipo: str  # PALAVRA, TIPO, ID, INTEIRO, REAL, TEXTO, OP, DELIM, FIM
    valor: object  # texto normalizado (minúsculo, sem acento) ou o número/texto já convertido
    lexema: str  # como estava escrito no código
    linha: int
    coluna: int

    @property
    def categoria(self) -> str:
        """Nome em português, usado na aba de tokens da IDE."""
        return {
            "PALAVRA": "palavra reservada",
            "TIPO": "tipo",
            "ID": "identificador",
            "INTEIRO": "número inteiro",
            "REAL": "número real",
            "TEXTO": "texto",
            "OP": "operador",
            "DELIM": "delimitador",
            "FIM": "fim do arquivo",
        }[self.tipo]


def normalizar(palavra: str) -> str:
    """Visualg não diferencia maiúsculas nem acentos em palavras-chave: 'Senão' == 'senao'."""
    sem_acento = unicodedata.normalize("NFKD", palavra)
    return "".join(c for c in sem_acento if not unicodedata.combining(c)).lower()


def analisar_lexico(codigo: str) -> list[Token]:
    tokens: list[Token] = []
    i, linha, inicio_linha = 0, 1, 0
    n = len(codigo)

    while i < n:
        c = codigo[i]
        coluna = i - inicio_linha + 1

        if c == "\n":
            linha += 1
            i += 1
            inicio_linha = i
            continue
        if c in " \t\r":
            i += 1
            continue

        # Comentário de linha: // ...
        if codigo.startswith("//", i):
            while i < n and codigo[i] != "\n":
                i += 1
            continue

        # Comentário de bloco: { ... }
        if c == "{":
            fim = codigo.find("}", i)
            if fim == -1:
                raise ErroLexico("comentário aberto com '{' e nunca fechado com '}'", linha, coluna)
            trecho = codigo[i:fim + 1]
            linha += trecho.count("\n")
            if "\n" in trecho:
                inicio_linha = i + trecho.rfind("\n") + 1
            i = fim + 1
            continue

        # Texto entre aspas
        if c == '"':
            j = i + 1
            while j < n and codigo[j] != '"' and codigo[j] != "\n":
                j += 1
            if j >= n or codigo[j] != '"':
                raise ErroLexico("texto aberto com aspas e não fechado na mesma linha", linha, coluna)
            lexema = codigo[i:j + 1]
            tokens.append(Token("TEXTO", lexema[1:-1], lexema, linha, coluna))
            i = j + 1
            continue

        # Números: 10, 3.14 (vírgula não é aceita como separador decimal)
        if c.isdigit():
            j = i
            while j < n and codigo[j].isdigit():
                j += 1
            eh_real = j + 1 < n and codigo[j] == "." and codigo[j + 1].isdigit()
            if eh_real:
                j += 1
                while j < n and codigo[j].isdigit():
                    j += 1
            lexema = codigo[i:j]
            if j < n and (codigo[j].isalpha() or codigo[j] == "_"):
                raise ErroLexico(f"número mal formado '{lexema}{codigo[j]}'", linha, coluna)
            if eh_real:
                tokens.append(Token("REAL", float(lexema), lexema, linha, coluna))
            else:
                tokens.append(Token("INTEIRO", int(lexema), lexema, linha, coluna))
            i = j
            continue

        # Palavras: identificadores, palavras reservadas e tipos
        if c.isalpha() or c == "_":
            j = i
            while j < n and (codigo[j].isalnum() or codigo[j] == "_"):
                j += 1
            lexema = codigo[i:j]
            palavra = normalizar(lexema)
            if palavra in TIPOS:
                tipo = "TIPO"
            elif palavra in PALAVRAS_RESERVADAS:
                tipo = "PALAVRA"
            else:
                tipo = "ID"
            tokens.append(Token(tipo, palavra, lexema, linha, coluna))
            i = j
            continue

        op = next((o for o in OPERADORES if codigo.startswith(o, i)), None)
        if op:
            tokens.append(Token("OP", op, op, linha, coluna))
            i += len(op)
            continue
        if c in DELIMITADORES:
            tokens.append(Token("DELIM", c, c, linha, coluna))
            i += 1
            continue

        raise ErroLexico(f"caractere inválido '{c}'", linha, coluna)

    tokens.append(Token("FIM", None, "", linha, i - inicio_linha + 1))
    return tokens
