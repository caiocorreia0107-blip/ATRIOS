import logging
import os
import re
import unicodedata
import winreg
from pathlib import Path
from urllib.parse import urlencode

from PySide6.QtCore import QStandardPaths
import psutil

logger = logging.getLogger(__name__)

APLICATIVOS = {
    "calculadora": ("System32/calc.exe", "Calculadora"),
    "bloco de notas": ("System32/notepad.exe", "Bloco de Notas"),
    "navegador": ("https://www.google.com/", "navegador padrão"),
    "navegador padrao": ("https://www.google.com/", "navegador padrão"),
    "explorador": ("explorer.exe", "Explorador de Arquivos"),
    "explorador de arquivos": ("explorer.exe", "Explorador de Arquivos"),
    "configuracoes": ("ms-settings:", "Configurações do Windows"),
    "configuracoes do windows": ("ms-settings:", "Configurações do Windows"),
}

PROGRAMAS_INSTALADOS = {
    "word": ("WINWORD.EXE", "Microsoft Word"),
    "excel": ("EXCEL.EXE", "Microsoft Excel"),
    "powerpoint": ("POWERPNT.EXE", "Microsoft PowerPoint"),
    "visual studio code": ("Code.exe", "Visual Studio Code"),
}

PASTAS = {
    "documentos": (QStandardPaths.StandardLocation.DocumentsLocation, "Documentos"),
    "downloads": (QStandardPaths.StandardLocation.DownloadLocation, "Downloads"),
    "area de trabalho": (QStandardPaths.StandardLocation.DesktopLocation, "Área de Trabalho"),
}


def normalizar_comando(texto):
    decomposto = unicodedata.normalize("NFD", texto.casefold())
    sem_acentos = "".join(c for c in decomposto if not unicodedata.combining(c))
    return " ".join(sem_acentos.strip(" .!?").split())


class ControleWindows:
    def executar(self, mensagem, confirmar_pesquisa=None):
        comando = normalizar_comando(mensagem)
        abertura = re.fullmatch(
            r"(?:(?:por favor,? |pode |quero )?(?:abra|abre|abrir|inicie|iniciar)) "
            r"(?:[oa]s? )?(.+?)(?:,? por favor)?", comando
        )
        if abertura:
            alvo = abertura[1].removeprefix("pasta ").removeprefix("de ")
            if alvo in PASTAS:
                local, nome = PASTAS[alvo]
                destino = QStandardPaths.writableLocation(local)
                if not destino or not Path(destino).is_dir():
                    return f"O Windows não encontrou a pasta {nome}."
                return self._abrir(destino, f"da pasta {nome}")

            programa = alvo.removeprefix("microsoft ")
            if programa in ("vs code", "vscode"):
                programa = "visual studio code"
            if programa in PROGRAMAS_INSTALADOS:
                executavel, nome = PROGRAMAS_INSTALADOS[programa]
                destino = self._localizar_programa(executavel)
                if destino is None:
                    return f"{nome} não foi encontrado neste computador."
                return self._abrir(str(destino), f"de {nome}", nome, {executavel.casefold()})

            aplicativo = APLICATIVOS.get(alvo)
            if aplicativo is None:
                return "Esse aplicativo não está na lista de comandos permitidos."
            destino, nome = aplicativo
            if destino.endswith(".exe"):
                destino = str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / destino)
                processos = {Path(destino).name.casefold()}
                if alvo == "calculadora":
                    processos.add("calculatorapp.exe")
                return self._abrir(destino, f"de {nome}", nome, processos)
            return self._abrir(destino, f"de {nome}")

        pesquisa = re.fullmatch(
            r"(?:(?:pode|quero)\s+)?(?:pesquise|pesquisa|pesquisar|busque|buscar|procure|procurar)\s+"
            r"(?:(?:na internet|no google)\s+)?(?:(?:por|sobre)\s+)?(.+)",
            mensagem.strip(),
            flags=re.IGNORECASE,
        )
        if pesquisa:
            consulta = pesquisa[1].strip()
            if normalizar_comando(consulta) not in ("na internet", "no google", "por", "sobre"):
                if confirmar_pesquisa is None or not confirmar_pesquisa(consulta):
                    return "Pesquisa cancelada."
                url = "https://www.google.com/search?" + urlencode({"q": consulta})
                return self._abrir(url, "da pesquisa no navegador padrão")
        if comando in ("pesquise", "pesquisar", "busque", "buscar") or pesquisa:
            return "Diga o que você quer pesquisar na internet."
        return None

    def _localizar_programa(self, executavel):
        chave = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{executavel}"
        for raiz in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for vista in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(raiz, chave, access=winreg.KEY_READ | vista) as registro:
                        valor = winreg.QueryValueEx(registro, None)[0]
                    caminho = Path(os.path.expandvars(valor.strip('"')))
                    if caminho.is_absolute() and caminho.name.lower() == executavel.lower() and caminho.is_file():
                        return caminho
                except (OSError, AttributeError):
                    continue

        for variavel in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
            pasta = os.environ.get(variavel)
            if not pasta:
                continue
            if executavel == "Code.exe":
                candidatos = [
                    Path(pasta) / "Programs" / "Microsoft VS Code" / executavel,
                    Path(pasta) / "Microsoft VS Code" / executavel,
                ]
            else:
                office = Path(pasta) / "Microsoft Office"
                candidatos = [office / "root" / "Office16" / executavel, office / "Office16" / executavel]
            for caminho in candidatos:
                if caminho.is_absolute() and caminho.is_file():
                    return caminho
        return None

    def _abrir(self, destino, descricao, nome=None, processos=None):
        try:
            os.startfile(destino)
        except OSError:
            logger.exception("Falha ao abrir um destino permitido no Windows")
            return "O Windows não conseguiu abrir o destino solicitado."
        if processos:
            try:
                ativo = any(
                    (p.info["name"] or "").casefold() in processos
                    for p in psutil.process_iter(["name"], ad_value="")
                )
                if ativo:
                    return f"O processo de {nome} está ativo."
            except (OSError, psutil.Error):
                logger.debug("Não foi possível confirmar o processo", exc_info=True)
        return f"O Windows aceitou a solicitação de abertura {descricao}. Ainda não confirmei a janela."
