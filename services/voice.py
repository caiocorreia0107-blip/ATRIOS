import asyncio
import ctypes
import logging
import queue
import threading
from time import monotonic
from pathlib import Path
from tempfile import TemporaryDirectory

import comtypes
import pyttsx3

logger = logging.getLogger(__name__)
VOZ_NEURAL = "pt-BR-AntonioNeural"


class VozAtrios:
    def __init__(self):
        self.fila = queue.Queue()
        self.encerrando = threading.Event()
        self.despedida = None
        self.thread = threading.Thread(target=self._reproduzir, daemon=True)
        self.thread.start()

    def falar(self, mensagem, ao_terminar, *, volume=1.0, velocidade=165,
              modo="edge", voz=VOZ_NEURAL, ritmo=-8, tom=-15, captura_finalizada=None):
        self.fila.put((mensagem, ao_terminar, volume, velocidade, modo, voz, ritmo, tom, captura_finalizada))

    def fechar(self, despedida=None):
        if self.encerrando.is_set():
            return
        self.despedida = despedida
        self.encerrando.set()
        self.fila.put(None)

    def _reproduzir(self):
        # O SAPI e seus objetos COM pertencem exclusivamente a esta thread.
        comtypes.CoInitializeEx(comtypes.COINIT_APARTMENTTHREADED)
        motor = None
        edge_indisponivel = {}
        try:
            while not self.encerrando.is_set():
                item = self.fila.get()
                if item is None or self.encerrando.is_set():
                    break
                mensagem, ao_terminar, volume, velocidade, modo, voz, ritmo, tom, captura = item
                erro = ""
                try:
                    if captura is not None:
                        while not captura.wait(0.03) and not self.encerrando.is_set():
                            pass
                        if self.encerrando.is_set():
                            break
                    if volume <= 0:
                        ao_terminar(erro)
                        continue
                    if modo == "edge" and monotonic() >= edge_indisponivel.get(voz, 0):
                        try:
                            self._falar_edge(mensagem, voz, ritmo, tom, volume)
                        except Exception as exc:
                            logger.warning("Edge TTS indisponível (%s). Usando SAPI.", type(exc).__name__)
                            edge_indisponivel[voz] = monotonic() + 60
                        else:
                            if not self.encerrando.is_set():
                                ao_terminar(erro)
                            continue
                    if self.encerrando.is_set():
                        break
                    if motor is None:
                        motor = pyttsx3.init()
                    self._falar_com_motor(motor, mensagem, volume, velocidade)
                except Exception:
                    logger.exception("Falha na síntese de voz")
                    motor = None
                    erro = "Não foi possível reproduzir a resposta por voz."
                if not self.encerrando.is_set():
                    ao_terminar(erro)
            if self.despedida:
                mensagem, volume, velocidade = self.despedida
                try:
                    if volume > 0:
                        if motor is None:
                            motor = pyttsx3.init()
                        self._falar_com_motor(
                            motor, mensagem, volume, velocidade,
                            cancelamento=threading.Event(), limite_segundos=5,
                        )
                except Exception:
                    logger.exception("Falha ao reproduzir a despedida pelo SAPI")
        finally:
            motor = None
            comtypes.CoUninitialize()

    async def _baixar_edge(self, mensagem, arquivo, voz, ritmo, tom, volume):
        import edge_tts

        sintese = edge_tts.Communicate(
            mensagem, voz, rate=f"{ritmo:+d}%", pitch=f"{tom:+d}Hz",
            volume=f"{round(volume * 100) - 100:+d}%", connect_timeout=4, receive_timeout=5,
        )
        tarefa = asyncio.create_task(sintese.save(str(arquivo)))
        limite = monotonic() + 9
        try:
            while not tarefa.done():
                if self.encerrando.is_set():
                    return False
                if monotonic() >= limite:
                    raise TimeoutError("Tempo limite da síntese neural")
                await asyncio.wait((tarefa,), timeout=0.08)
            await tarefa
            return True
        finally:
            if not tarefa.done():
                tarefa.cancel()
                await asyncio.gather(tarefa, return_exceptions=True)

    def _falar_edge(self, mensagem, voz, ritmo, tom, volume):
        with TemporaryDirectory(prefix="atrios-voz-") as pasta:
            arquivo = Path(pasta) / "resposta.mp3"
            pronto = asyncio.run(self._baixar_edge(mensagem, arquivo, voz, ritmo, tom, volume))
            if pronto and not self.encerrando.is_set():
                self._tocar_mp3(arquivo, mensagem, ritmo)

    def _tocar_mp3(self, arquivo, mensagem, ritmo):
        mci = ctypes.WinDLL("winmm").mciSendStringW
        mci.argtypes = (ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p)
        mci.restype = ctypes.c_uint
        alias = f"atrios{id(self):x}"

        def executar(comando, resultado=None):
            erro = mci(comando, resultado, len(resultado) if resultado is not None else 0, None)
            if erro:
                raise OSError(erro, "Falha de reprodução MCI")

        executar(f'open "{arquivo}" type mpegvideo alias {alias}')
        try:
            executar(f"play {alias}")
            modo = ctypes.create_unicode_buffer(32)
            limite = monotonic() + 15 + 180 * len(mensagem.split()) / max(60, 165 + ritmo)
            while not self.encerrando.wait(0.04):
                executar(f"status {alias} mode", modo)
                if modo.value == "stopped":
                    return
                if monotonic() >= limite:
                    raise TimeoutError("Tempo limite da reprodução neural")
        finally:
            mci(f"stop {alias}", None, 0, None)
            mci(f"close {alias}", None, 0, None)

    def _falar_com_motor(self, motor, mensagem, volume, velocidade, *,
                         cancelamento=None, limite_segundos=None):
        cancelamento = self.encerrando if cancelamento is None else cancelamento
        falhas = []
        token = motor.connect("error", lambda name, exception: falhas.append(exception))
        limite = monotonic() + (limite_segundos or 15 + 180 * len(mensagem.split()) / max(1, velocidade))
        try:
            motor.setProperty("rate", velocidade)
            motor.setProperty("volume", volume)
            motor.say(mensagem)
            motor.startLoop(False)
            try:
                while not cancelamento.is_set():
                    motor.iterate()
                    if falhas:
                        raise RuntimeError("O SAPI rejeitou a fala") from falhas[0]
                    if not motor.isBusy():
                        break
                    if monotonic() >= limite:
                        raise TimeoutError("O SAPI não sinalizou o término da fala")
                    cancelamento.wait(0.02)
            finally:
                motor.endLoop()
        finally:
            motor.disconnect(token)
