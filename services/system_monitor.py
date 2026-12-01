import platform
import socket
import winreg
from pathlib import Path

import psutil


class MonitorSistema:

    def obter_cpu(self):
        return psutil.cpu_percent(interval=None)

    def obter_memoria(self):
        return psutil.virtual_memory().percent

    def nome_computador(self):
        return f"O nome deste computador é {socket.gethostname()}."

    def sistema_operacional(self):
        return f"Sistema operacional: {platform.system()} {platform.release()} ({platform.version()})."

    def processador(self):
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            ) as chave:
                modelo = winreg.QueryValueEx(chave, "ProcessorNameString")[0].strip()
        except OSError:
            modelo = platform.processor() or platform.machine()
        return f"Processador: {modelo}. Uso atual: {self.obter_cpu():.0f}%."

    def memoria(self):
        ram = psutil.virtual_memory()
        return f"Memória RAM: {ram.total / 1024**3:.1f} GiB no total, {ram.percent:.0f}% em uso."

    def armazenamento(self):
        unidade = Path.home().anchor
        return unidade, psutil.disk_usage(unidade)

    def disco(self):
        unidade, disco = self.armazenamento()
        return f"Disco {unidade}: {disco.free / 1024**3:.1f} GiB livres de {disco.total / 1024**3:.1f} GiB."

    def bateria(self):
        bateria = psutil.sensors_battery()
        if bateria is None:
            return "O Windows não informou uma bateria neste computador."
        energia = {True: "conectado à tomada", False: "usando a bateria"}.get(
            bateria.power_plugged, "alimentação desconhecida"
        )
        return f"Bateria em {bateria.percent:.0f}%, {energia}."

    def desempenho(self):
        cpu = self.obter_cpu()
        ram = self.obter_memoria()
        resumo = f"CPU em {cpu:.0f}% e memória em {ram:.0f}%."
        if max(cpu, ram) >= 90:
            return resumo + " Vale revisar os aplicativos em segundo plano."
        return resumo + " A leitura atual está abaixo do limiar de alerta."

    def resumo(self):
        return " ".join((
            self.nome_computador(), self.sistema_operacional(), self.processador(),
            self.memoria(), self.disco(), self.bateria(),
        ))
