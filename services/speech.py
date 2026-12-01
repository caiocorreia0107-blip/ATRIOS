import audioop
import re
import unicodedata
from collections import Counter, deque
from dataclasses import dataclass
from math import log10
from time import monotonic

import sounddevice as sd
import speech_recognition as sr

BLOCO_MS = 30
ESPERA_MS = 8000
SILENCIO_FINAL_MS = 750
LIMITE_FRASE_MS = 25000


class ErroTranscricao(RuntimeError):
    pass


@dataclass(frozen=True)
class EntradaAudio:
    indice: int
    chave: str
    rotulo: str
    frequencia: int
    canais: int


@dataclass
class MedicaoEscuta:
    inicio_fala: float
    captura_ms: float
    transcricao_ms: float = 0.0


class DetectorFala:
    """Segmenta blocos PCM mono de 30 ms usando seu nível RMS."""

    def __init__(self, ruido=None):
        self.ruido = ruido
        self.calibracao = []
        self.previa = deque(maxlen=15)
        self.gravacao = []
        self.inicio = self.atividade = self.pausa = 0

    def receber(self, bloco):
        rms = audioop.rms(bloco, 2)
        if self.ruido is None:
            self.previa.append(bloco)
            self.calibracao.append(rms)
            if len(self.calibracao) == 12:
                self.ruido = max(35, min(1200, sorted(self.calibracao)[3]))
            return False

        if not self.gravacao:
            self.previa.append(bloco)
            if rms >= max(110, self.ruido * 2.5):
                self.inicio += 1
            else:
                self.inicio = 0
                # Ajusta devagar o piso de ruído entre falas.
                self.ruido = max(35, .94 * self.ruido + .06 * rms)
            if self.inicio >= 3:
                self.gravacao.extend(self.previa)
                self.atividade = self.inicio
            return False

        self.gravacao.append(bloco)
        if rms >= max(75, self.ruido * 1.45):
            self.pausa = 0
            self.atividade += 1
        else:
            self.pausa += 1

        if self.pausa * BLOCO_MS < SILENCIO_FINAL_MS:
            return False
        if self.atividade >= 5:
            return True

        # Um pico curto pode ser batida ou teclado, não uma frase.
        self.gravacao.clear()
        self.inicio = self.atividade = self.pausa = 0
        self.previa.clear()
        return False

    def audio(self):
        if self.atividade < 5:
            return b""
        excedente = max(0, self.pausa - 8)
        return b"".join(self.gravacao[:-excedente] if excedente else self.gravacao)


class EscutaAtrios:
    def __init__(self):
        self.reconhecedor = sr.Recognizer()
        self.reconhecedor.operation_timeout = 10
        self.ruido = {}

    @staticmethod
    def dispositivos():
        entradas = []
        ocorrencias = Counter()
        interfaces = sd.query_hostapis()
        for indice, info in enumerate(sd.query_devices()):
            if info["max_input_channels"] < 1:
                continue
            interface = interfaces[info["hostapi"]]["name"]
            rotulo = f'{info["name"]} · {interface}'
            ocorrencias[rotulo] += 1
            chave = f"{rotulo} #{ocorrencias[rotulo]}"
            if ocorrencias[rotulo] > 1:
                rotulo = chave
            entradas.append(EntradaAudio(
                indice, chave, rotulo, int(info["default_samplerate"]), int(info["max_input_channels"]),
            ))
        return entradas

    @staticmethod
    def indice_padrao():
        return sd.query_devices(kind="input")["index"]

    def selecionar(self, chave):
        entradas = self.dispositivos()
        if chave:
            for entrada in entradas:
                if entrada.chave == chave:
                    return entrada
            raise OSError("O microfone selecionado não está disponível. Escolha outra entrada em Configurações.")
        indice = self.indice_padrao()
        for entrada in entradas:
            if entrada.indice == indice:
                return entrada
        raise OSError("O Windows não informou um microfone padrão.")

    def _capturar(self, entrada, cancelamento, progresso, recalibrar, entregar, *, limite_espera=None):
        detector = DetectorFala(None if recalibrar else self.ruido.get(entrada.chave))
        canais = 1
        try:
            sd.check_input_settings(
                device=entrada.indice, samplerate=entrada.frequencia, channels=canais, dtype="int16",
            )
        except sd.PortAudioError:
            if entrada.canais < 2:
                raise
            canais = 2

        quadros = max(1, entrada.frequencia * BLOCO_MS // 1000)
        fluxo = sd.RawInputStream(
            device=entrada.indice, samplerate=entrada.frequencia, channels=canais, dtype="int16",
        )
        try:
            fluxo.start()
            progresso("Calibrando" if detector.ruido is None else "Aguardando fala", 0)
            blocos = 0
            inicio_fala = 0.0
            while not cancelamento.is_set():
                amostras, _ = fluxo.read(quadros)
                bloco = bytes(amostras)
                if canais == 2:
                    # Mantém o canal mais forte em entradas estéreo de microfone.
                    esquerdo = audioop.tomono(bloco, 2, 1, 0)
                    direito = audioop.tomono(bloco, 2, 0, 1)
                    bloco = max((esquerdo, direito), key=lambda canal: audioop.rms(canal, 2))
                gravando = bool(detector.gravacao)
                terminou = detector.receber(bloco)
                if not gravando and detector.gravacao:
                    inicio_fala = monotonic() - 2 * BLOCO_MS / 1000
                blocos += 1
                if blocos % 3 == 0:
                    rms = audioop.rms(bloco, 2)
                    db = 20 * log10(max(1, rms) / 32768)
                    nivel = max(0, min(100, round((db + 60) * 100 / 60)))
                    estado = "Fala detectada" if detector.gravacao else (
                        "Calibrando" if detector.ruido is None else "Aguardando fala"
                    )
                    progresso(estado, nivel)
                if terminou or len(detector.gravacao) * BLOCO_MS >= LIMITE_FRASE_MS:
                    medicao = MedicaoEscuta(inicio_fala, (monotonic() - inicio_fala) * 1000)
                    if cancelamento.is_set() or not entregar(detector.audio(), entrada.frequencia, medicao):
                        break
                    detector = DetectorFala(detector.ruido)
                if limite_espera is not None and not detector.gravacao and blocos * BLOCO_MS >= limite_espera:
                    break
        finally:
            try:
                fluxo.abort()
            finally:
                fluxo.close()
            if detector.ruido is not None:
                self.ruido[entrada.chave] = detector.ruido

    def capturar_continuamente(self, cancelamento, *, dispositivo, progresso, recalibrar, entregar):
        if not cancelamento.is_set():
            self._capturar(self.selecionar(dispositivo), cancelamento, progresso, recalibrar, entregar)

    def ouvir(self, cancelamento, captura_finalizada=None, *, dispositivo="", progresso=None,
              recalibrar=False):
        progresso = progresso or (lambda estado, nivel: None)
        trecho = []

        def guardar(*dados):
            trecho.append(dados)
            return False

        try:
            if cancelamento.is_set():
                return None
            entrada = self.selecionar(dispositivo)
            self._capturar(entrada, cancelamento, progresso, recalibrar, guardar, limite_espera=ESPERA_MS)
        finally:
            if captura_finalizada is not None:
                captura_finalizada.set()

        if cancelamento.is_set() or not trecho:
            return None
        progresso("Transcrevendo", 0)
        return self.transcrever(*trecho[0])

    def transcrever(self, gravacao, frequencia, medicao):
        if not gravacao:
            return None
        inicio = monotonic()
        audio = sr.AudioData(gravacao, frequencia, 2)
        try:
            return self.reconhecedor.recognize_google(audio, language="pt-BR")
        except sr.UnknownValueError:
            return None
        except (sr.RequestError, OSError) as erro:
            raise ErroTranscricao("O serviço de transcrição do Google está indisponível. Verifique a conexão.") from erro
        finally:
            medicao.transcricao_ms = (monotonic() - inicio) * 1000

    def detectar_ativacao(self, texto):
        original = unicodedata.normalize("NFC", texto or "")
        normalizado = "".join(
            c for c in unicodedata.normalize("NFD", original)
            if not unicodedata.combining(c)
        )
        # "Atriz" apareceu em transcrição real. Só é aceito antes de um comando
        # identificável, pois também é uma palavra comum em português.
        ativacao = re.match(
            r"^\s*(?:(?:ei|ola|ok|por favor|bom dia|boa tarde|boa noite)[\s,!]+)?"
            r"(?:a[\s-]*tri(?:os|us|uz|o)|atros|atru[sz]|"
            r"atriz(?=[\s,]+(?:que horas|quantas horas|que dia|qual (?:e )?(?:a data|a hora|o horario)|"
            r"abra|abrir|diga|informe|mostre|pesquise|anote|liste)\b))\b",
            normalizado, flags=re.IGNORECASE,
        )
        if not ativacao:
            return None
        comando = original[ativacao.end():].lstrip(" \t,.:;!?-–—")
        return comando or "ATIVAR"
