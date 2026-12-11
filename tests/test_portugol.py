import unittest
from pathlib import Path

from portugol import compilar, executar, ErroLexico, ErroSintatico, ErroSemantico, ErroExecucao
from portugol.lexer import analisar_lexico

EXEMPLOS = Path(__file__).resolve().parent.parent / "exemplos"


def rodar(codigo: str, entradas=()):
    resultado = compilar(codigo)
    if resultado.erro:
        raise resultado.erro
    saida = []
    fila = list(entradas)
    executar(resultado.programa, saida=saida.append, entrada=lambda _: fila.pop(0))
    return "".join(saida)


def programa(corpo: str, var: str = "") -> str:
    return f'algoritmo "teste"\nvar\n{var}\ninicio\n{corpo}\nfimalgoritmo\n'


class TestLexico(unittest.TestCase):
    def test_categorias_e_acentos(self):
        tokens = analisar_lexico('Senão x <- 3.5 // comentário\n"oi"')
        tipos = [(t.tipo, t.valor) for t in tokens]
        self.assertEqual(tipos[0], ("PALAVRA", "senao"))
        self.assertIn(("OP", "<-"), tipos)
        self.assertIn(("REAL", 3.5), tipos)
        self.assertIn(("TEXTO", "oi"), tipos)
        self.assertEqual(tokens[-2].linha, 2)

    def test_caractere_invalido(self):
        with self.assertRaises(ErroLexico) as ctx:
            analisar_lexico("x <- 2 @ 3")
        self.assertEqual(ctx.exception.linha, 1)

    def test_texto_sem_fechar(self):
        with self.assertRaises(ErroLexico):
            analisar_lexico('escreva("oi)')


class TestSintatico(unittest.TestCase):
    def test_fimse_faltando_aponta_linha(self):
        r = compilar(programa("se verdadeiro entao\n  escreval(1)"))
        self.assertIsInstance(r.erro, ErroSintatico)

    def test_precedencia(self):
        self.assertEqual(rodar(programa("escreval(2 + 3 * 4 ^ 2)")), "50\n")
        self.assertEqual(rodar(programa("escreval(-2 ^ 2)")), "-4\n")
        self.assertEqual(rodar(programa("escreval(nao falso e falso)")), "FALSO\n")


class TestSemantico(unittest.TestCase):
    def test_variavel_nao_declarada(self):
        r = compilar(programa("x <- 1"))
        self.assertIsInstance(r.erro, ErroSemantico)
        self.assertEqual(r.erro.linha, 5)

    def test_declaracao_repetida(self):
        r = compilar(programa("", "a: inteiro\na: real"))
        self.assertIsInstance(r.erro, ErroSemantico)

    def test_numero_de_argumentos(self):
        codigo = ('algoritmo "t"\nfuncao f(a: inteiro): inteiro\ninicio\nretorne a\nfimfuncao\n'
                  'inicio\nescreval(f(1, 2))\nfimalgoritmo')
        self.assertIsInstance(compilar(codigo).erro, ErroSemantico)

    def test_tabela_de_simbolos(self):
        r = compilar((EXEMPLOS / "06_funcoes.alg").read_text(encoding="utf-8"))
        nomes = {(s.nome, s.escopo) for s in r.tabela.simbolos}
        self.assertIn(("fatorial", "global"), nomes)
        self.assertIn(("d", "ehprimo"), nomes)


class TestExecucao(unittest.TestCase):
    def test_tipos_e_divisao(self):
        var = "a, b: inteiro\nr: real"
        self.assertEqual(rodar(programa("a <- 7\nb <- 2\nr <- a / b\nescreval(r, ' ', a div b, ' ', a mod b)"
                                        .replace("'", '"'), var)), "3.5 3 1\n")

    def test_inteiro_nao_recebe_real(self):
        with self.assertRaises(ErroExecucao) as ctx:
            rodar(programa("a <- 7 / 2", "a: inteiro"))
        self.assertIn("int(", str(ctx.exception))

    def test_divisao_por_zero(self):
        with self.assertRaises(ErroExecucao) as ctx:
            rodar(programa("a <- 0\nescreval(1 div a)", "a: inteiro"))
        self.assertEqual(ctx.exception.linha, 6)

    def test_leia(self):
        saida = rodar(programa('leia(n)\nescreval("dobro: ", n * 2)', "n: inteiro"), ["21"])
        self.assertEqual(saida, "21\ndobro: 42\n")

    def test_laco_infinito_e_interrompido(self):
        with self.assertRaises(ErroExecucao):
            rodar(programa("enquanto verdadeiro faca\nfimenquanto"))

    def test_interrompa(self):
        saida = rodar(programa("para i de 1 ate 10 faca\nse i = 4 entao\ninterrompa\nfimse\nescreva(i)\nfimpara",
                               "i: inteiro"))
        self.assertEqual(saida, "123")

    def test_escolha_sem_expressao(self):
        saida = rodar(programa('x <- 15\nescolha\ncaso x < 10\nescreval("baixo")\ncaso x < 20\n'
                               'escreval("médio")\noutrocaso\nescreval("alto")\nfimescolha', "x: inteiro"))
        self.assertEqual(saida, "médio\n")

    def test_retorno_estilo_pascal(self):
        codigo = ('algoritmo "t"\nfuncao dobro(n: inteiro): inteiro\ninicio\ndobro <- n * 2\nfimfuncao\n'
                  'inicio\nescreval(dobro(4))\nfimalgoritmo')
        self.assertEqual(rodar(codigo), "8\n")


class TestExemplos(unittest.TestCase):
    ESPERADO = {
        "01_operadores.alg": "a mod b = 2",
        "02_se_senao.alg": "Conceito B",
        "03_escolha.alg": "8 - dia inválido",
        "04_tabuada.alg": " 7 x 10 =  70",
        "05_lacos.alg": "Soma de 1 a 100: 5050",
        "06_funcoes.alg": "10! =  3628800",
        "07_textos.alg": "'Python' começa na posição 12",
    }

    def test_exemplos_rodam(self):
        for nome, trecho in self.ESPERADO.items():
            with self.subTest(nome):
                self.assertIn(trecho, rodar((EXEMPLOS / nome).read_text(encoding="utf-8")))

    def test_exemplo_com_erro(self):
        r = compilar((EXEMPLOS / "08_erro.alg").read_text(encoding="utf-8"))
        self.assertIsInstance(r.erro, ErroSemantico)
        self.assertEqual(r.erro.linha, 8)


if __name__ == "__main__":
    unittest.main()
