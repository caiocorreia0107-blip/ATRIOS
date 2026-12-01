import logging
import queue
import threading
from time import monotonic

import comtypes
import pyttsx3

logger = logging.getLogger(__name__)


class VozAtrios:
    def __init__(self):
        self.fila = queue.Queue()
        self.encerrando = threading.Event()
        self.thread = threading.Thread(target=self._reproduzir, daemon=True)
        self.thread.start()

    def falar(self, mensagem, ao_terminar, *, volume=1.0, velocidade=165):
        self.fila.put((mensagem, ao_terminar, volume, velocidade))

    def fechar(self):
        if self.encerrando.is_set():
            return
        self.encerrando.set()
        self.fila.put(None)

    def _reproduzir(self):
        # O SAPI e seus objetos COM pertencem exclusivamente a esta thread.
        comtypes.CoInitializeEx(comtypes.COINIT_APARTMENTTHREADED)
        motor = None
        try:
            while not self.encerrando.is_set():
                item = self.fila.get()
                if item is None or self.encerrando.is_set():
                    break
                mensagem, ao_terminar, volume, velocidade = item
                erro = ""
                try:
                    if motor is None:
                        motor = pyttsx3.init()
                    self._falar_com_motor(motor, mensagem, volume, velocidade)
                except Exception:
                    logger.exception("Falha na síntese de voz")
                    motor = None
                    erro = "Não foi possível reproduzir a resposta por voz."
                if not self.encerrando.is_set():
                    ao_terminar(erro)
        finally:
            motor = None
            comtypes.CoUninitialize()

    def _falar_com_motor(self, motor, mensagem, volume, velocidade):
        falhas = []
        token = motor.connect("error", lambda name, exception: falhas.append(exception))
        limite = monotonic() + 15 + 180 * len(mensagem.split()) / max(1, velocidade)
        try:
            motor.setProperty("rate", velocidade)
            motor.setProperty("volume", volume)
            motor.say(mensagem)
            motor.startLoop(False)
            try:
                while not self.encerrando.is_set():
                    motor.iterate()
                    if falhas:
                        raise RuntimeError("O SAPI rejeitou a fala") from falhas[0]
                    if not motor.isBusy():
                        break
                    if monotonic() >= limite:
                        raise TimeoutError("O SAPI não sinalizou o término da fala")
                    self.encerrando.wait(0.02)
            finally:
                motor.endLoop()
        finally:
            motor.disconnect(token)
