"""Ponto de entrada.

    python main.py                  abre a IDE
    python main.py programa.alg     executa no terminal
"""

import sys
from pathlib import Path

from portugol import compilar, executar, ErroPortugol


def rodar_no_terminal(caminho: str) -> int:
    resultado = compilar(Path(caminho).read_text(encoding="utf-8"))
    if resultado.erro:
        print(resultado.erro, file=sys.stderr)
        return 1
    try:
        executar(resultado.programa, saida=lambda s: print(s, end=""), entrada=lambda p: input(p + " "))
    except ErroPortugol as erro:
        print(f"\n{erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1:
        sys.exit(rodar_no_terminal(sys.argv[1]))
    from portugol.ide import main
    main()
