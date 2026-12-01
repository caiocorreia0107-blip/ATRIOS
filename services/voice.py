import ctypes
import logging
import queue
import subprocess
import sys
import threading
import wave
from time import monotonic
from pathlib import Path
from tempfile import TemporaryDirectory

import comtypes
import pyttsx3

logger = logging.getLogger(__name__)
RAIZ = Path(__file__).resolve().parents[1]
MODELO_CADU = RAIZ / ("voz" if getattr(sys, "frozen", False) else "build/visao-modelos") / "pt_BR-cadu-medium.onnx"
FILTROS_PRIME_V2 = (
    "highpass=f=55,rubberband=tempo=0.95:pitch=0.840896415:"
    "transients=smooth:pitchq=quality:formant=preserved,"
    "bass=f=155:g=3.8,equalizer=f=1250:t=q:w=1.1:g=2,"
    "tremolo=f=34:d=0.27,aecho=0.93:0.92:7:0.10,"
    "acompressor=threshold=0.20:ratio=2.2:attack=9:release=95:makeup=1.10,"
    "alimiter=limit=0.70:level=false:latency=true"
)


class VozAtrios:
    def __init__(self):
        self.fila = queue.Queue()
        self.encerrando = threading.Event()
        self.despedida = None
        self.thread = threading.Thread(target=self._reproduzir, daemon=True)
        self.thread.start()

    def falar(self, mensagem, ao_terminar, *, volume=1.0, velocidade=165, captura_finalizada=None):
        self.fila.put((mensagem, ao_terminar, volume, velocidade, captura_finalizada))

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
        cadu = None
        try:
            try:
                from piper import PiperVoice

                cadu = PiperVoice.load(MODELO_CADU)
            except Exception:
                logger.exception("Falha ao carregar a voz Cadu. Usando SAPI.")
            while not self.encerrando.is_set():
                item = self.fila.get()
                if item is None or self.encerrando.is_set():
                    break
                mensagem, ao_terminar, volume, velocidade, captura = item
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
                    if cadu is not None and self._falar_cadu(cadu, mensagem, volume, self.encerrando):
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
                    cancelamento = threading.Event()
                    if volume > 0 and not (
                        cadu is not None and self._falar_cadu(cadu, mensagem, volume, cancelamento, limite=5)
                    ):
                        if motor is None:
                            motor = pyttsx3.init()
                        self._falar_com_motor(
                            motor, mensagem, volume, velocidade,
                            cancelamento=cancelamento, limite_segundos=5,
                        )
                except Exception:
                    logger.exception("Falha ao reproduzir a despedida")
        finally:
            motor = None
            comtypes.CoUninitialize()

    def _falar_cadu(self, cadu, mensagem, volume, cancelamento, *, limite=None):
        try:
            with TemporaryDirectory(prefix="atrios-voz-") as pasta:
                arquivo = Path(pasta) / "resposta.wav"
                self._gerar_wav(cadu, mensagem, arquivo)
                if not cancelamento.is_set():
                    arquivo = self._processar_wav(arquivo, volume)
                if not cancelamento.is_set():
                    tempo = limite or 15 + 180 * len(mensagem.split()) / 165
                    self._tocar_audio(arquivo, cancelamento, tempo)
            return True
        except Exception:
            logger.exception("Falha na voz Cadu. Usando SAPI.")
            return False

    @staticmethod
    def _gerar_wav(cadu, mensagem, arquivo):
        with wave.open(str(arquivo), "wb") as audio:
            cadu.synthesize_wav(mensagem, audio)

    @staticmethod
    def _processar_wav(arquivo, volume=1.0):
        from imageio_ffmpeg import get_ffmpeg_exe

        tratado = arquivo.with_name("processado.wav")
        filtros = FILTROS_PRIME_V2
        if volume != 1.0:
            filtros += f",volume={volume:.4f}"
        subprocess.run(
            [get_ffmpeg_exe(), "-v", "error", "-xerror", "-nostdin", "-y", "-i", str(arquivo),
             "-af", filtros, "-c:a", "pcm_s16le", str(tratado)],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW, timeout=5, check=True,
        )
        return tratado

    def _tocar_audio(self, arquivo, cancelamento, limite_segundos):
        mci = ctypes.WinDLL("winmm").mciSendStringW
        mci.argtypes = (ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p)
        mci.restype = ctypes.c_uint
        alias = f"atrios{id(self):x}"

        def executar(comando, resultado=None):
            erro = mci(comando, resultado, len(resultado) if resultado is not None else 0, None)
            if erro:
                raise OSError(erro, "Falha de reprodução MCI")

        executar(f'open "{arquivo}" type waveaudio alias {alias}')
        try:
            executar(f"play {alias}")
            modo = ctypes.create_unicode_buffer(32)
            limite = monotonic() + limite_segundos
            while not cancelamento.wait(0.04):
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
