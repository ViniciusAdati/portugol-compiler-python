"""IDE em Tkinter: editor com realce de sintaxe, console e painéis de cada fase do compilador."""

import ctypes
import re
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
import tkinter.font as tkfont

from . import arvore as A
from . import compilar, formatar, Interpretador, ErroPortugol
from .lexer import PALAVRAS_RESERVADAS, TIPOS, normalizar
from .semantico import EMBUTIDAS

PASTA_EXEMPLOS = Path(__file__).resolve().parent.parent / "exemplos"

# Paleta inspirada no One Dark
COR = {
    "fundo": "#1e2127", "editor": "#282c34", "painel": "#21252b", "borda": "#181a1f",
    "texto": "#abb2bf", "fraco": "#5c6370", "linha_atual": "#2c313a", "selecao": "#3e4451",
    "palavra": "#c678dd", "tipo": "#e5c07b", "textoliteral": "#98c379", "numero": "#d19a66",
    "comentario": "#7f848e", "embutida": "#61afef", "operador": "#56b6c2",
    "erro": "#e06c75", "erro_fundo": "#3b2227", "ok": "#98c379", "destaque": "#61afef",
    "botao": "#2c313a", "botao_hover": "#3a404b", "primario": "#3d8fd1", "primario_hover": "#4ea1e4",
}

CODIGO_INICIAL = '''algoritmo "ola_mundo"
var
   nome: caractere
inicio
   nome <- "Visualg"
   escreval("Olá, ", nome, "!")
fimalgoritmo
'''

RE_TOKEN = re.compile(
    r'(?P<comentario>//[^\n]*|\{[^}]*\})|(?P<texto>"[^"\n]*"?)|(?P<numero>\b\d+(?:\.\d+)?\b)'
    r'|(?P<palavra>[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*)|(?P<operador><-|<=|>=|<>|[-+*/\\^=<>%])'
)


def ativar_dpi() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass


def barra_de_titulo_escura(janela: tk.Tk) -> None:
    if sys.platform != "win32":
        return
    try:
        janela.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(janela.winfo_id())
        valor = ctypes.c_int(1)
        for atributo in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (Win10 20H1+ e versões anteriores)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, atributo, ctypes.byref(valor), 4) == 0:
                break
        # força o Windows a redesenhar a moldura com a cor nova
        largura, altura = janela.winfo_width(), janela.winfo_height()
        janela.geometry(f"{largura + 1}x{altura}")
        janela.update_idletasks()
        janela.geometry(f"{largura}x{altura}")
    except Exception:
        pass


class Botao(tk.Label):
    """Botão plano com hover, que combina com o tema escuro."""

    def __init__(self, pai, texto, comando, primario=False, dica=""):
        self.cor = COR["primario"] if primario else COR["botao"]
        self.cor_hover = COR["primario_hover"] if primario else COR["botao_hover"]
        super().__init__(pai, text=texto, bg=self.cor, fg="#ffffff" if primario else COR["texto"],
                         padx=14, pady=6, cursor="hand2", font=("Segoe UI", 10, "bold" if primario else "normal"))
        self.comando = comando
        self.bind("<Button-1>", lambda e: self.comando())
        self.bind("<Enter>", lambda e: self.config(bg=self.cor_hover))
        self.bind("<Leave>", lambda e: self.config(bg=self.cor))
        if dica:
            Dica(self, dica)


class Dica:
    def __init__(self, widget, texto):
        self.widget, self.texto, self.janela = widget, texto, None
        widget.bind("<Enter>", self.mostrar, add="+")
        widget.bind("<Leave>", self.esconder, add="+")

    def mostrar(self, _):
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.janela = tk.Toplevel(self.widget)
        self.janela.wm_overrideredirect(True)
        self.janela.wm_geometry(f"+{x}+{y}")
        tk.Label(self.janela, text=self.texto, bg="#3a404b", fg=COR["texto"], padx=8, pady=3,
                 font=("Segoe UI", 9)).pack()

    def esconder(self, _):
        if self.janela:
            self.janela.destroy()
            self.janela = None


class Editor(tk.Frame):
    """Text com números de linha, realce de sintaxe e marcação da linha com erro."""

    def __init__(self, pai, fonte):
        super().__init__(pai, bg=COR["editor"])
        self.fonte = fonte
        self.numeros = tk.Text(self, width=4, padx=8, takefocus=0, border=0, bg=COR["editor"],
                               fg=COR["fraco"], font=fonte, state="disabled", cursor="arrow")
        self.texto = tk.Text(self, wrap="none", undo=True, border=0, padx=10, pady=0,
                             bg=COR["editor"], fg=COR["texto"], insertbackground="#ffffff",
                             selectbackground=COR["selecao"], font=fonte, tabs=fonte.measure("   "))
        barra = ttk.Scrollbar(self, orient="vertical", command=self._rolar)
        self.texto.configure(yscrollcommand=lambda *a: (barra.set(*a), self._sincronizar()))
        self.numeros.pack(side="left", fill="y")
        tk.Frame(self, width=1, bg=COR["selecao"]).pack(side="left", fill="y")
        barra.pack(side="right", fill="y")
        self.texto.pack(side="left", fill="both", expand=True)

        for nome in ("palavra", "tipo", "textoliteral", "numero", "comentario", "embutida", "operador"):
            italico = ("italic",) if nome == "comentario" else ()
            self.texto.tag_configure(nome, foreground=COR[nome],
                                     font=(fonte.actual("family"), fonte.actual("size"), *italico))
        self.texto.tag_configure("linha_atual", background=COR["linha_atual"])
        self.texto.tag_configure("erro", background=COR["erro_fundo"], underline=False)
        self.texto.tag_raise("sel")
        self.numeros.tag_configure("erro", foreground=COR["erro"])
        self.numeros.tag_configure("direita", justify="right")

        self._agendado = None
        self._original = ""
        self._texto_do_erro = None
        self.texto.bind("<<Modified>>", self._modificado)
        self.texto.bind("<KeyRelease>", lambda e: self._marcar_linha_atual())
        self.texto.bind("<ButtonRelease-1>", lambda e: self._marcar_linha_atual())
        self.texto.bind("<Tab>", self._tab)

    def _tab(self, _):
        self.texto.insert("insert", "   ")
        return "break"

    def _rolar(self, *args):
        self.texto.yview(*args)
        self._sincronizar()

    def _sincronizar(self):
        self.numeros.yview_moveto(self.texto.yview()[0])

    def _modificado(self, _):
        if self.texto.edit_modified():
            self.texto.edit_modified(False)
            if self._agendado:
                self.after_cancel(self._agendado)
            self._agendado = self.after(120, self.atualizar)
            self.event_generate("<<Alterado>>")

    @property
    def alterado(self) -> bool:
        return self.obter() != self._original

    def marcar_salvo(self) -> None:
        self._original = self.obter()

    def obter(self) -> str:
        return self.texto.get("1.0", "end-1c")

    def definir(self, codigo: str) -> None:
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", codigo)
        self.texto.edit_reset()
        self._original = self.obter()
        self.texto.mark_set("insert", "1.0")
        self.atualizar()

    def atualizar(self):
        self._agendado = None
        if self.obter() != self._texto_do_erro:  # só some quando o código muda
            self.limpar_erro()
        self._numerar()
        self._realcar()
        self._marcar_linha_atual()

    def _numerar(self):
        total = int(self.texto.index("end-1c").split(".")[0])
        self.numeros.configure(state="normal", width=max(3, len(str(total))) + 1)
        self.numeros.delete("1.0", "end")
        self.numeros.insert("1.0", "\n".join(str(i) for i in range(1, total + 1)), "direita")
        self.numeros.configure(state="disabled")
        self._sincronizar()

    def _realcar(self):
        codigo = self.obter()
        for nome in ("palavra", "tipo", "textoliteral", "numero", "comentario", "embutida", "operador"):
            self.texto.tag_remove(nome, "1.0", "end")
        for m in RE_TOKEN.finditer(codigo):
            tipo = m.lastgroup
            if tipo == "palavra":
                p = normalizar(m.group())
                tipo = ("tipo" if p in TIPOS else "palavra" if p in PALAVRAS_RESERVADAS
                        else "embutida" if p in EMBUTIDAS else None)
            elif tipo == "texto":
                tipo = "textoliteral"
            if tipo:
                self.texto.tag_add(tipo, f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def _marcar_linha_atual(self):
        self.texto.tag_remove("linha_atual", "1.0", "end")
        self.texto.tag_add("linha_atual", "insert linestart", "insert lineend+1c")
        self.event_generate("<<Cursor>>")

    def marcar_erro(self, linha: int):
        self._texto_do_erro = self.obter()
        self.texto.tag_add("erro", f"{linha}.0", f"{linha}.0 lineend+1c")
        self.numeros.tag_add("erro", f"{linha}.0", f"{linha}.0 lineend")
        self.texto.see(f"{linha}.0")

    def limpar_erro(self):
        self.texto.tag_remove("erro", "1.0", "end")
        self.numeros.tag_remove("erro", "1.0", "end")


class IDE:
    def __init__(self, raiz: tk.Tk):
        self.raiz = raiz
        self.arquivo: Path | None = None
        self.nome_exibido = "sem título.alg"
        raiz.title("Visualg IDE · Compilador de Portugol")
        raiz.configure(bg=COR["fundo"])
        raiz.geometry("1180x780")
        raiz.minsize(860, 560)

        familia = "Cascadia Mono" if "Cascadia Mono" in tkfont.families() else "Consolas"
        self.fonte = tkfont.Font(family=familia, size=11)
        self.fonte_ui = ("Segoe UI", 10)
        self._estilos()
        self._barra_superior()
        self._barra_de_status()
        self._area_principal()
        self._atalhos()

        self.editor.definir(CODIGO_INICIAL)
        self._titulo()

    # ---------- montagem ----------

    def _estilos(self):
        s = ttk.Style(self.raiz)
        s.theme_use("clam")
        s.configure(".", background=COR["painel"], foreground=COR["texto"], fieldbackground=COR["painel"],
                    bordercolor=COR["borda"], font=self.fonte_ui)
        s.configure("TNotebook", background=COR["painel"], borderwidth=0, tabmargins=(8, 6, 0, 0))
        s.configure("TNotebook.Tab", background=COR["painel"], foreground=COR["fraco"], padding=(14, 6),
                    borderwidth=0, font=("Segoe UI", 10))
        s.map("TNotebook.Tab", background=[("selected", COR["fundo"])],
              foreground=[("selected", "#ffffff")])
        s.configure("Treeview", background=COR["fundo"], fieldbackground=COR["fundo"], foreground=COR["texto"],
                    rowheight=26, borderwidth=0, font=("Segoe UI", 10))
        s.map("Treeview", background=[("selected", COR["selecao"])], foreground=[("selected", "#ffffff")])
        s.configure("Treeview.Heading", background=COR["painel"], foreground=COR["fraco"], borderwidth=0,
                    relief="flat", font=("Segoe UI", 9, "bold"), padding=(6, 5))
        s.map("Treeview.Heading", background=[("active", COR["botao_hover"])])
        s.configure("TScrollbar", background=COR["botao"], troughcolor=COR["fundo"], bordercolor=COR["fundo"],
                    arrowcolor=COR["fraco"], lightcolor=COR["botao"], darkcolor=COR["botao"], gripcount=0)
        s.configure("Vertical.TScrollbar", background=COR["botao"], troughcolor=COR["editor"],
                    bordercolor=COR["editor"], arrowcolor=COR["fraco"], lightcolor=COR["botao"],
                    darkcolor=COR["botao"], gripcount=0)
        s.configure("TPanedwindow", background=COR["borda"])

    def _barra_superior(self):
        barra = tk.Frame(self.raiz, bg=COR["painel"], padx=12, pady=9)
        barra.pack(fill="x")
        tk.Label(barra, text="◆", fg=COR["destaque"], bg=COR["painel"], font=("Segoe UI", 15)).pack(side="left")
        tk.Label(barra, text=" Visualg IDE", fg="#ffffff", bg=COR["painel"],
                 font=("Segoe UI Semibold", 12)).pack(side="left", padx=(0, 18))

        for texto, cmd, dica in (("Novo", self.novo, "Ctrl+N"), ("Abrir", self.abrir, "Ctrl+O"),
                                 ("Salvar", self.salvar, "Ctrl+S")):
            Botao(barra, texto, cmd, dica=dica).pack(side="left", padx=3)

        self.menu_exemplos = tk.Menu(self.raiz, tearoff=0, bg=COR["painel"], fg=COR["texto"],
                                     activebackground=COR["selecao"], activeforeground="#ffffff",
                                     font=self.fonte_ui, bd=0)
        for caminho in sorted(PASTA_EXEMPLOS.glob("*.alg")):
            nome = caminho.stem.split("_", 1)[-1].replace("_", " ").capitalize()
            self.menu_exemplos.add_command(label=nome, command=lambda c=caminho: self.carregar(c))
        exemplos = Botao(barra, "Exemplos ▾", lambda: None)
        exemplos.comando = lambda: self.menu_exemplos.tk_popup(
            exemplos.winfo_rootx(), exemplos.winfo_rooty() + exemplos.winfo_height())
        exemplos.pack(side="left", padx=(14, 3))

        Botao(barra, "▶  Executar", self.executar, primario=True, dica="F5").pack(side="right", padx=3)
        Botao(barra, "✓  Analisar", self.analisar, dica="F6 · só as fases de análise").pack(side="right", padx=3)
        Botao(barra, "Limpar console", self.limpar_console).pack(side="right", padx=(3, 12))

    def _area_principal(self):
        paineis = ttk.PanedWindow(self.raiz, orient="vertical")
        paineis.pack(fill="both", expand=True)

        topo = tk.Frame(paineis, bg=COR["editor"])
        self.aba_arquivo = tk.Label(topo, text="", bg=COR["editor"], fg=COR["texto"], anchor="w",
                                    padx=14, pady=6, font=("Segoe UI", 9))
        self.aba_arquivo.pack(fill="x")
        self.editor = Editor(topo, self.fonte)
        self.editor.pack(fill="both", expand=True)
        self.editor.bind("<<Alterado>>", self._ao_alterar)
        self.editor.bind("<<Cursor>>", lambda e: self._posicao())
        paineis.add(topo, weight=3)

        self.abas = ttk.Notebook(paineis)
        paineis.add(self.abas, weight=2)

        self.console = tk.Text(self.abas, bg=COR["fundo"], fg=COR["texto"], border=0, padx=14, pady=10,
                               font=self.fonte, state="disabled", wrap="word", insertbackground="#fff")
        for nome, cor in (("info", COR["fraco"]), ("erro", COR["erro"]), ("ok", COR["ok"]),
                          ("saida", "#e6e6e6")):
            self.console.tag_configure(nome, foreground=cor)
        self.abas.add(self.console, text="  Saída  ")

        self.arvore_tokens = self._tabela(("linha", "coluna", "categoria", "lexema"),
                                          ("Linha", "Coluna", "Categoria", "Lexema"), (70, 70, 200, 420))
        self.abas.add(self.arvore_tokens.master, text="  Tokens  ")

        quadro = tk.Frame(self.abas, bg=COR["fundo"])
        self.arvore_ast = ttk.Treeview(quadro, show="tree")
        self.arvore_ast.tag_configure("cmd", foreground=COR["palavra"])
        self.arvore_ast.tag_configure("expr", foreground=COR["embutida"])
        self.arvore_ast.tag_configure("valor", foreground=COR["numero"])
        self.arvore_ast.tag_configure("decl", foreground=COR["tipo"])
        rolagem = ttk.Scrollbar(quadro, orient="vertical", command=self.arvore_ast.yview)
        self.arvore_ast.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        self.arvore_ast.pack(fill="both", expand=True, padx=(10, 0), pady=6)
        self.abas.add(quadro, text="  Árvore sintática  ")

        self.arvore_simbolos = self._tabela(("nome", "categoria", "tipo", "escopo", "linha", "valor"),
                                            ("Nome", "Categoria", "Tipo", "Escopo", "Linha", "Valor final"),
                                            (150, 120, 110, 120, 60, 260))
        self.abas.add(self.arvore_simbolos.master, text="  Tabela de símbolos  ")

    def _tabela(self, colunas, titulos, larguras):
        quadro = tk.Frame(self.abas, bg=COR["fundo"])
        arvore = ttk.Treeview(quadro, columns=colunas, show="headings")
        for col, titulo, largura in zip(colunas, titulos, larguras):
            arvore.heading(col, text=titulo, anchor="w")
            arvore.column(col, width=largura, anchor="w", stretch=col == colunas[-1])
        arvore.tag_configure("par", background="#23272e")
        rolagem = ttk.Scrollbar(quadro, orient="vertical", command=arvore.yview)
        arvore.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        arvore.pack(fill="both", expand=True, padx=(10, 0), pady=6)
        return arvore

    def _barra_de_status(self):
        barra = tk.Frame(self.raiz, bg=COR["primario"], height=26)
        barra.pack(fill="x", side="bottom")
        self.status = tk.Label(barra, text="Pronto", bg=COR["primario"], fg="#ffffff", padx=12,
                               font=("Segoe UI", 9))
        self.status.pack(side="left")
        self.fases = tk.Label(barra, text="", bg=COR["primario"], fg="#ffffff", padx=12, font=("Segoe UI", 9))
        self.fases.pack(side="left")
        self.posicao = tk.Label(barra, text="", bg=COR["primario"], fg="#ffffff", padx=12, font=("Segoe UI", 9))
        self.posicao.pack(side="right")
        tk.Label(barra, text="Visualg · UTF-8", bg=COR["primario"], fg="#dbe9f6", padx=12,
                 font=("Segoe UI", 9)).pack(side="right")

    def _atalhos(self):
        r = self.raiz
        r.bind("<F5>", lambda e: self.executar())
        r.bind("<F6>", lambda e: self.analisar())
        r.bind("<Control-n>", lambda e: self.novo())
        r.bind("<Control-o>", lambda e: self.abrir())
        r.bind("<Control-s>", lambda e: self.salvar())
        r.protocol("WM_DELETE_WINDOW", self.sair)

    # ---------- estado da janela ----------

    def _titulo(self):
        nome = self.arquivo.name if self.arquivo else self.nome_exibido
        marca = " ●" if self.alterado else ""
        self.aba_arquivo.config(text=f"  {nome}{marca}")
        self.raiz.title(f"{nome}{marca} · Visualg IDE")

    @property
    def alterado(self) -> bool:
        return self.editor.alterado

    def _ao_alterar(self, _):
        self._titulo()

    def _posicao(self):
        linha, coluna = self.editor.texto.index("insert").split(".")
        self.posicao.config(text=f"Ln {linha}, Col {int(coluna) + 1}")

    def _cor_status(self, cor):
        for w in (self.status.master, self.status, self.fases, self.posicao):
            w.config(bg=cor)
        for w in self.status.master.winfo_children():
            w.config(bg=cor)

    # ---------- arquivos ----------

    def _pode_descartar(self) -> bool:
        if not self.alterado:
            return True
        resposta = messagebox.askyesnocancel("Alterações não salvas", "Salvar as alterações antes?",
                                             parent=self.raiz)
        if resposta is None:
            return False
        return self.salvar() if resposta else True

    def novo(self):
        if self._pode_descartar():
            self.arquivo = None
            self.nome_exibido = "sem título.alg"
            self.editor.definir(CODIGO_INICIAL)
            self._titulo()

    def abrir(self):
        if not self._pode_descartar():
            return
        caminho = filedialog.askopenfilename(parent=self.raiz, initialdir=PASTA_EXEMPLOS,
                                             filetypes=[("Algoritmos Visualg", "*.alg"), ("Todos", "*.*")])
        if caminho:
            self.carregar(Path(caminho), perguntar=False)

    def carregar(self, caminho: Path, perguntar=True):
        if perguntar and not self._pode_descartar():
            return
        self.editor.definir(caminho.read_text(encoding="utf-8"))
        # exemplos abrem como cópia: "Salvar" pede um novo nome e não altera o original
        eh_exemplo = caminho.parent == PASTA_EXEMPLOS
        self.arquivo = None if eh_exemplo else caminho
        self.nome_exibido = f"exemplos/{caminho.name}" if eh_exemplo else caminho.name
        self._titulo()
        self.status.config(text=f"Aberto: {caminho.name}")
        self.fases.config(text="")
        self._cor_status(COR["primario"])

    def salvar(self) -> bool:
        if not self.arquivo:
            caminho = filedialog.asksaveasfilename(parent=self.raiz, defaultextension=".alg",
                                                   filetypes=[("Algoritmos Visualg", "*.alg")])
            if not caminho:
                return False
            self.arquivo = Path(caminho)
        self.arquivo.write_text(self.editor.obter(), encoding="utf-8")
        self.editor.marcar_salvo()
        self._titulo()
        self.status.config(text=f"Salvo: {self.arquivo.name}")
        return True

    def sair(self):
        if self._pode_descartar():
            self.raiz.destroy()

    # ---------- console ----------

    def escrever(self, texto: str, tag="saida"):
        self.console.configure(state="normal")
        self.console.insert("end", texto, tag)
        self.console.see("end")
        self.console.configure(state="disabled")
        self.console.update_idletasks()

    def limpar_console(self):
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        self.console.configure(state="disabled")

    # ---------- compilar e executar ----------

    def _compilar(self):
        self.editor.limpar_erro()
        resultado = compilar(self.editor.obter())
        self._preencher_tokens(resultado.tokens)
        self._preencher_ast(resultado.programa)
        self._preencher_simbolos(resultado.tabela, {})
        fases = [("Léxico", bool(resultado.tokens)), ("Sintático", resultado.programa is not None),
                 ("Semântico", resultado.tabela is not None)]
        self.fases.config(text="   ".join(f"{'✓' if ok else '✗'} {nome}" for nome, ok in fases))
        return resultado

    def _mostrar_erro(self, erro: ErroPortugol):
        self.escrever(f"✗ {erro}\n", "erro")
        if erro.linha:
            self.editor.marcar_erro(erro.linha)
        self.status.config(text=str(erro))
        self._cor_status("#b5404a")
        self.abas.select(0)

    def analisar(self):
        self.limpar_console()
        resultado = self._compilar()
        if resultado.erro:
            self._mostrar_erro(resultado.erro)
            return
        n_cmds = sum(1 for _ in self._percorrer(resultado.programa))
        self.escrever(f"✓ Análise concluída sem erros: {len(resultado.tokens) - 1} tokens, "
                      f"{n_cmds} nós na árvore, {len(resultado.tabela.simbolos)} símbolos.\n", "ok")
        self.status.config(text="Análise léxica, sintática e semântica sem erros")
        self._cor_status("#2f8f5b")

    def executar(self):
        self.limpar_console()
        resultado = self._compilar()
        if resultado.erro:
            self._mostrar_erro(resultado.erro)
            return
        self.escrever(f"▶ Executando \"{resultado.programa.nome}\"\n\n", "info")
        self.status.config(text="Executando…")
        self._cor_status(COR["primario"])
        self.raiz.update_idletasks()

        def entrada(pergunta):
            return simpledialog.askstring("leia", pergunta, parent=self.raiz)

        interpretador = Interpretador(resultado.programa, saida=self.escrever, entrada=entrada)
        try:
            valores = interpretador.executar()
        except ErroPortugol as erro:
            self.escrever("\n")
            self._mostrar_erro(erro)
            self._preencher_simbolos(resultado.tabela, interpretador.globais.valores)
            return
        self._preencher_simbolos(resultado.tabela, valores)
        self.escrever(f"\n\n✓ Fim da execução ({interpretador.passos} passos)\n", "ok")
        self.status.config(text="Execução concluída")
        self._cor_status("#2f8f5b")

    # ---------- painéis ----------

    def _preencher_tokens(self, tokens):
        t = self.arvore_tokens
        t.delete(*t.get_children())
        for i, tok in enumerate(tokens):
            if tok.tipo == "FIM":
                continue
            t.insert("", "end", values=(tok.linha, tok.coluna, tok.categoria, tok.lexema),
                     tags=("par",) if i % 2 else ())

    def _preencher_simbolos(self, tabela, valores):
        t = self.arvore_simbolos
        t.delete(*t.get_children())
        if not tabela:
            return
        for i, s in enumerate(tabela.simbolos):
            valor = formatar(valores[s.nome]) if s.escopo == "global" and s.nome in valores else "—"
            if isinstance(valores.get(s.nome), str) and s.escopo == "global":
                valor = f'"{valor}"'
            t.insert("", "end", values=(s.nome, s.categoria, s.tipo, s.escopo, s.linha, valor),
                     tags=("par",) if i % 2 else ())

    def _percorrer(self, no):
        if no is None:
            return
        yield no
        for filho in self._filhos(no):
            yield from self._percorrer(filho)

    @staticmethod
    def _filhos(no):
        for valor in vars(no).values():
            if isinstance(valor, A.No):
                yield valor
            elif isinstance(valor, list):
                for item in valor:
                    if isinstance(item, A.No):
                        yield item
                    elif isinstance(item, tuple):
                        yield from (x for x in item if isinstance(x, A.No))

    def _rotulo(self, no) -> tuple[str, str]:
        match no:
            case A.Programa():
                return f'algoritmo "{no.nome}"', "cmd"
            case A.DeclaracaoVar():
                return f"var {', '.join(no.nomes)}: {no.tipo}", "decl"
            case A.Subprograma():
                params = ", ".join(f"{p.nome}: {p.tipo}" for p in no.parametros)
                tipo = f": {no.tipo_retorno}" if no.tipo_retorno else ""
                return f"{'funcao' if no.tipo_retorno else 'procedimento'} {no.nome}({params}){tipo}", "cmd"
            case A.Parametro():
                return f"parâmetro {no.nome}: {no.tipo}", "decl"
            case A.Atribuicao():
                return f"{no.nome} <-", "cmd"
            case A.Escreva():
                return "escreval" if no.quebra_linha else "escreva", "cmd"
            case A.ArgEscrita():
                return "argumento", "expr"
            case A.Leia():
                return f"leia({', '.join(no.nomes)})", "cmd"
            case A.Se():
                return "se … entao" + (" … senao" if no.senao else ""), "cmd"
            case A.Escolha():
                return "escolha", "cmd"
            case A.Caso():
                return "caso", "cmd"
            case A.Para():
                return f"para {no.variavel} de … ate …", "cmd"
            case A.Enquanto():
                return "enquanto", "cmd"
            case A.Repita():
                return "repita … ate", "cmd"
            case A.Retorne():
                return "retorne", "cmd"
            case A.Interrompa():
                return "interrompa", "cmd"
            case A.ChamadaComando():
                return "chamada", "cmd"
            case A.Binaria():
                return f"operador {no.op}", "expr"
            case A.Unaria():
                return f"operador {no.op}", "expr"
            case A.Chamada():
                return f"{no.nome}(…)", "expr"
            case A.Variavel():
                return f"variável {no.nome}", "expr"
            case A.Literal():
                v = no.valor
                return (f'"{v}"' if isinstance(v, str) else formatar(v)), "valor"
        return type(no).__name__, "expr"

    def _preencher_ast(self, programa):
        t = self.arvore_ast
        t.delete(*t.get_children())
        if programa is None:
            return

        def inserir(pai, no, profundidade):
            texto, tag = self._rotulo(no)
            item = t.insert(pai, "end", text=f"{texto}   · linha {no.linha}", tags=(tag,),
                            open=profundidade < 3)
            for filho in self._filhos(no):
                inserir(item, filho, profundidade + 1)

        inserir("", programa, 0)


def main():
    ativar_dpi()
    raiz = tk.Tk()
    try:
        raiz.tk.call("tk", "scaling", raiz.winfo_fpixels("1i") / 72)
    except tk.TclError:
        pass
    IDE(raiz)
    barra_de_titulo_escura(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
