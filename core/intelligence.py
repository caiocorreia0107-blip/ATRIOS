
import json
import logging
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime

from core.memory import MemoriaAtrios

logger = logging.getLogger(__name__)


class InteligenciaAtrios:

    def __init__(self):
        self.modelo = "llama3.2:3b"
        self.url = "http://localhost:11434/api/chat"
        self.memoria = MemoriaAtrios()

    def estado_conexao(self):
        endereco = self.url.removesuffix("/api/chat") + "/api/tags"
        try:
            with urllib.request.urlopen(endereco, timeout=3) as resposta:
                modelos = json.load(resposta)["models"]
            if any(modelo.get("name") == self.modelo for modelo in modelos):
                return "online"
            return "sem_modelo"
        except (OSError, ValueError, KeyError, AttributeError, TypeError):
            return "offline"

    def responder(self, mensagem):
        try:
            historico = self.memoria.recuperar_historico(10)
        except sqlite3.Error:
            logger.exception("Falha ao ler o histórico do ÁTRIOS")
            historico = []

        try:
            agora = datetime.now().astimezone()
            mensagens = [
                {
                    "role": "system",
                    "content": (
                        "Você é ÁTRIOS, o assistente digital deste desktop. "
                        "Sua voz é profissional, calma e técnica. Responda em português "
                        "brasileiro, comece pela informação principal e use até três "
                        "frases quando bastarem. Use termos técnicos quando ajudarem. "
                        "Considere o histórico para manter o contexto. Diga quando "
                        "não souber. Nunca afirme que executou ações no computador: "
                        "o aplicativo trata os comandos do Windows separadamente. "
                        f"Data e hora locais do Windows no envio: {agora:%d/%m/%Y %H:%M:%S %z}. "
                        "Use exclusivamente essa referência para data e hora atuais. "
                        "Ela representa o instante do envio."
                    )
                }
            ]

            for pergunta, resposta in historico:
                mensagens.append({
                    "role": "user",
                    "content": pergunta
                })

                mensagens.append({
                    "role": "assistant",
                    "content": resposta
                })

            mensagens.append({
                "role": "user",
                "content": mensagem
            })

            dados = {
                "model": self.modelo,
                "messages": mensagens,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "num_predict": 160
                }
            }

            requisicao = urllib.request.Request(
                self.url,
                data=json.dumps(dados).encode("utf-8"),
                headers={
                    "Content-Type": "application/json"
                }
            )

            with urllib.request.urlopen(
                requisicao, timeout=120
            ) as resposta:

                resultado = json.loads(
                    resposta.read().decode("utf-8")
                )

                texto = resultado["message"]["content"]
                if not isinstance(texto, str) or not texto.strip():
                    raise ValueError("Resposta vazia ou inválida")
                texto = texto.strip()
        except urllib.error.HTTPError as erro:
            logger.warning("Ollama retornou HTTP %s", erro.code)
            if erro.code == 404:
                return f"Modelo indisponível no Ollama. Execute ollama pull {self.modelo}."
            return "O Ollama encontrou um erro ao gerar a resposta."
        except (urllib.error.URLError, OSError):
            logger.exception("Falha de comunicação com o Ollama")
            return "Verifique se o Ollama está em execução e tente novamente."
        except (ValueError, KeyError, TypeError):
            logger.exception("Resposta inválida do Ollama")
            return "Recebi uma resposta inválida do Ollama. Tente novamente."

        try:
            self.memoria.salvar_conversa(mensagem, texto)
        except sqlite3.Error:
            logger.exception("Falha ao salvar a conversa do ÁTRIOS")

        return texto
