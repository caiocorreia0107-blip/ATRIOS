import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from time import time


LISTAS_PESSOAIS = {
    "preferencias": "preferencia", "informacoes importantes": "informacao",
    "anotacoes": "anotacao", "notas": "anotacao",
    "tarefas": "tarefa", "lembretes": "lembrete",
}

CADASTROS_PESSOAIS = (
    ("preferencia", r"(?:(?:minha )?prefer[eê]ncia(?: [eé])?|prefiro|(?:salve|cadastre) (?:uma )?prefer[eê]ncia)"),
    ("informacao", r"(?:lembre que|guarde(?: que)?|memorize)"),
    ("anotacao", r"(?:anote|anotar|nota(?=\s*:)|(?:adicione|registre) (?:uma )?anota[çc][aã]o)"),
    ("tarefa", r"(?:tarefa|(?:adicione|crie|cadastre) (?:uma )?tarefa)"),
)


class MemoriaAtrios:
    def __init__(self, caminho=None):
        pasta = (
            Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
            else Path(__file__).resolve().parent.parent
        )
        self.caminho = caminho if caminho is not None else (
            pasta / "atrios.db"
        )

    def _conectar(self, timeout=5):
        conexao = sqlite3.connect(self.caminho, timeout=timeout)
        try:
            conexao.execute("""
                CREATE TABLE IF NOT EXISTS conversas (
                    id INTEGER PRIMARY KEY,
                    pergunta TEXT NOT NULL,
                    resposta TEXT NOT NULL,
                    criado_em INTEGER
                )
            """)
        except sqlite3.Error:
            conexao.close()
            raise
        return conexao

    def _garantir_horario(self, conexao):
        colunas = "PRAGMA table_info(conversas)"
        if any(coluna[1] == "criado_em" for coluna in conexao.execute(colunas)):
            return
        with conexao:
            conexao.execute("BEGIN IMMEDIATE")
            if not any(coluna[1] == "criado_em" for coluna in conexao.execute(colunas)):
                conexao.execute("ALTER TABLE conversas ADD COLUMN criado_em INTEGER")

    def recuperar_historico(self, limite=10, *, timeout=5, incluir_horario=False):
        if limite <= 0:
            return []
        with closing(self._conectar(timeout=timeout)) as conexao:
            if incluir_horario:
                self._garantir_horario(conexao)
                consulta = "SELECT pergunta, resposta, criado_em FROM conversas ORDER BY id DESC LIMIT ?"
            else:
                consulta = "SELECT pergunta, resposta FROM conversas ORDER BY id DESC LIMIT ?"
            recentes = conexao.execute(
                consulta, (limite,),
            ).fetchall()
        return recentes[::-1]

    def salvar_conversa(self, pergunta, resposta):
        with closing(self._conectar()) as conexao, conexao:
            self._garantir_horario(conexao)
            conexao.execute(
                "INSERT INTO conversas (pergunta, resposta, criado_em) VALUES (?, ?, ?)",
                (pergunta, resposta, int(time())),
            )

    def limpar_historico(self):
        with closing(self._conectar(timeout=0.25)) as conexao, conexao:
            conexao.execute("DELETE FROM conversas")

    def _conectar_pessoal(self):
        conexao = sqlite3.connect(self.caminho, timeout=0.25)
        try:
            conexao.execute("""
                CREATE TABLE IF NOT EXISTS configuracoes (
                    chave TEXT PRIMARY KEY, valor TEXT NOT NULL
                )
            """)
            conexao.execute("""
                CREATE TABLE IF NOT EXISTS registros_pessoais (
                    id INTEGER PRIMARY KEY, tipo TEXT NOT NULL, texto TEXT NOT NULL,
                    prazo INTEGER, concluido INTEGER NOT NULL DEFAULT 0
                )
            """)
        except sqlite3.Error:
            conexao.close()
            raise
        return conexao

    def ler_configuracoes(self):
        with closing(self._conectar_pessoal()) as conexao:
            return dict(conexao.execute("SELECT chave, valor FROM configuracoes"))

    def salvar_configuracoes(self, valores):
        with closing(self._conectar_pessoal()) as conexao, conexao:
            conexao.executemany(
                """INSERT INTO configuracoes VALUES (?, ?)
                   ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor""",
                valores.items(),
            )

    def registrar(self, tipo, texto, prazo=None):
        with closing(self._conectar_pessoal()) as conexao, conexao:
            cursor = conexao.execute(
                "INSERT INTO registros_pessoais(tipo, texto, prazo) VALUES (?, ?, ?)",
                (tipo, texto, prazo),
            )
            return cursor.lastrowid

    def listar_registros(self, tipo):
        with closing(self._conectar_pessoal()) as conexao:
            return conexao.execute(
                """SELECT id, texto, prazo, concluido FROM registros_pessoais
                   WHERE tipo = ? ORDER BY concluido, id DESC""",
                (tipo,),
            ).fetchall()

    def concluir_tarefa(self, identificador):
        with closing(self._conectar_pessoal()) as conexao, conexao:
            return conexao.execute(
                """UPDATE registros_pessoais SET concluido = 1
                   WHERE id = ? AND tipo = 'tarefa' AND concluido = 0""",
                (identificador,),
            ).rowcount == 1

    def lembretes_vencidos(self, agora):
        with closing(self._conectar_pessoal()) as conexao, conexao:
            return conexao.execute(
                """UPDATE registros_pessoais SET concluido = 1
                   WHERE tipo = 'lembrete' AND concluido = 0 AND prazo <= ?
                   RETURNING id, texto, prazo""",
                (agora,),
            ).fetchall()

    def tratar_comando_pessoal(self, mensagem, normalizado, agora):
        nome = re.fullmatch(
            r"(?:meu nome [eé]|me chamo|(?:cadastre|registre) meu nome)(?:\s*:\s*|\s+)(.+)",
            mensagem, re.IGNORECASE,
        )
        if nome:
            valor = nome[1].strip().rstrip(".!?")
            if not valor or len(valor) > 80:
                return "Informe um nome com até 80 caracteres."
            self.salvar_configuracoes({"nome": valor})
            return f"Prazer, {valor}. Seu nome foi registrado."
        if normalizado in ("qual e o meu nome", "qual e meu nome", "qual meu nome", "voce sabe meu nome"):
            nome_salvo = self.ler_configuracoes().get("nome")
            return f"Seu nome cadastrado é {nome_salvo}." if nome_salvo else "Use “meu nome é” para se cadastrar."

        lista = re.fullmatch(
            r"(?:(?:liste|listar|mostre|consulte|consultar|exiba) )?(?:as |os )?(?:minhas |meus )?(.+)",
            normalizado,
        )
        if lista and lista[1] in LISTAS_PESSOAIS:
            return self._formatar_registros(LISTAS_PESSOAIS[lista[1]])

        tarefa = re.fullmatch(r"(?:conclua|concluir|finalize) (?:a )?tarefa #?([0-9]{1,18})", normalizado)
        if tarefa:
            if self.concluir_tarefa(int(tarefa[1])):
                return f"Tarefa #{tarefa[1]} concluída."
            return "Não encontrei uma tarefa pendente com esse número."

        if re.match(r"^(?:lembrete|(?:crie|adicione|agende) (?:um )?lembrete|lembre[- ]me)\b", normalizado):
            return self._registrar_lembrete(mensagem, agora)

        for tipo, prefixo in CADASTROS_PESSOAIS:
            registro = re.fullmatch(prefixo + r"(?:\s*:\s*|\s+)(.+)", mensagem, re.IGNORECASE)
            if registro and registro[1].strip():
                identificador = self.registrar(tipo, registro[1].strip())
                rotulo = {"preferencia": "Preferência", "informacao": "Informação",
                          "anotacao": "Anotação", "tarefa": "Tarefa"}[tipo]
                return f"{rotulo} #{identificador} registrada."
        return None

    def _formatar_registros(self, tipo):
        registros = self.listar_registros(tipo)
        if not registros:
            return "Você ainda não tem registros nessa lista."
        linhas = []
        for identificador, texto, prazo, concluido in registros:
            detalhe = ""
            if tipo == "tarefa":
                detalhe = " [concluída]" if concluido else " [pendente]"
            elif tipo == "lembrete":
                horario = datetime.fromtimestamp(prazo).strftime("%d/%m/%Y %H:%M")
                detalhe = f" [{horario} | {'avisado' if concluido else 'pendente'}]"
            linhas.append(f"#{identificador} {texto}{detalhe}")
        return "\n".join(linhas)

    def _registrar_lembrete(self, mensagem, agora):
        lembrete = re.fullmatch(
            r"(?:lembrete|(?:crie|adicione|agende) (?:um )?lembrete|lembre[- ]me)\s+"
            r"(?:para\s+)?(?:(\d{2}/\d{2}/\d{4})\s+(?:[àa]s\s+)?(\d{2}:\d{2})"
            r"|em\s+(\d{1,5})\s+(minutos?|horas?))(?:\s*[:\-]\s*|\s+(?:(?:de|para)\s+)?)(.+)",
            mensagem, re.IGNORECASE,
        )
        if not lembrete or not lembrete[5].strip():
            return "Use “lembrete DD/MM/AAAA HH:MM: texto” ou “lembrete em 10 minutos: texto”."
        try:
            if lembrete[1]:
                prazo = datetime.strptime(f"{lembrete[1]} {lembrete[2]}", "%d/%m/%Y %H:%M")
            else:
                fator = 60 if lembrete[4].lower().startswith("hora") else 1
                prazo = agora + timedelta(minutes=int(lembrete[3]) * fator)
        except ValueError:
            return "A data ou hora do lembrete é inválida."
        if prazo <= agora:
            return "Escolha uma data e hora futuras para o lembrete."
        identificador = self.registrar("lembrete", lembrete[5].strip(), int(prazo.timestamp()))
        return f"Lembrete #{identificador} agendado para {prazo:%d/%m/%Y às %H:%M}."
