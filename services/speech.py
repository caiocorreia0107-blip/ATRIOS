import re
import unicodedata

import sounddevice as sd
import speech_recognition as sr


class EscutaAtrios:
    def __init__(self):
        self.reconhecedor = sr.Recognizer()
        self.reconhecedor.operation_timeout = 10
        self.duracao = 5

    def ouvir(self, cancelamento, captura_finalizada=None):
        try:
            if cancelamento.is_set():
                return None
            dispositivo = sd.query_devices(kind="input")
            frequencia = int(dispositivo["default_samplerate"])
            restantes = int(self.duracao * frequencia)
            bloco = max(1, frequencia // 20)
            gravacao = bytearray()
            fluxo = sd.RawInputStream(samplerate=frequencia, channels=1, dtype="int16")
            try:
                fluxo.start()
                while restantes and not cancelamento.is_set():
                    quantidade = min(bloco, restantes)
                    amostras, _ = fluxo.read(quantidade)
                    gravacao.extend(amostras)
                    restantes -= quantidade
            finally:
                try:
                    fluxo.abort()
                finally:
                    fluxo.close()
        finally:
            if captura_finalizada is not None:
                captura_finalizada.set()

        if cancelamento.is_set():
            return None
        audio = sr.AudioData(bytes(gravacao), frequencia, 2)
        try:
            return self.reconhecedor.recognize_google(audio, language="pt-BR")
        except sr.UnknownValueError:
            return None

    def detectar_ativacao(self, texto):
        for palavra in re.finditer(r"\w+", unicodedata.normalize("NFC", texto or "")):
            normalizada = unicodedata.normalize("NFD", palavra.group().lower())
            sem_acentos = "".join(c for c in normalizada if not unicodedata.combining(c))
            if sem_acentos in ("atrios", "atrus", "atrius"):
                comando = palavra.string[palavra.end():].lstrip(" \t,.:;!?-–—")
                return comando or "ATIVAR"
        return None
