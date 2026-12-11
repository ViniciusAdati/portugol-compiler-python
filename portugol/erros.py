"""Erros do compilador, separados pela fase em que acontecem."""


class ErroPortugol(Exception):
    """Erro com a fase da compilação e a posição no código-fonte."""

    fase = "erro"

    def __init__(self, mensagem: str, linha: int | None = None, coluna: int | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.linha = linha
        self.coluna = coluna

    def __str__(self) -> str:
        onde = f" na linha {self.linha}" if self.linha else ""
        return f"Erro {self.fase}{onde}: {self.mensagem}"


class ErroLexico(ErroPortugol):
    fase = "léxico"


class ErroSintatico(ErroPortugol):
    fase = "sintático"


class ErroSemantico(ErroPortugol):
    fase = "semântico"


class ErroExecucao(ErroPortugol):
    fase = "de execução"
