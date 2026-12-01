import logging
import queue
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from time import monotonic

from PySide6.QtCore import QTimer, Qt, Signal, Slot
from PySide6.QtGui import QColor, QFont, QTextCharFormat, QTextCursor, QTextDocument, QTextDocumentFragment
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QProgressBar, QMessageBox, QApplication,
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QSpinBox,
    QBoxLayout, QFrame, QGridLayout, QLayout, QComboBox
)

from core.intelligence import InteligenciaAtrios
from core.personality import falha_ia, saudacao_por_hora, tratamento_preferido
from interface.animation import NucleoAtrios
from services.face_recognition import CONFIGURACAO_FACIAL
from services.speech import EscutaAtrios
from services.system_monitor import MonitorSistema
from services.voice import VOZ_NEURAL, VozAtrios
from services.windows_control import ControleWindows, normalizar_comando

logger = logging.getLogger(__name__)

MARKDOWN = QTextDocument.MarkdownFeature.MarkdownDialectGitHub | QTextDocument.MarkdownFeature.MarkdownNoHTML


class DocumentoConversa(QTextDocument):
    def loadResource(self, tipo, url):
        # Mensagens não podem carregar arquivos locais ou imagens externas.
        return None


def inserir_mensagem(documento, autor, mensagem, horario="", *, markdown=False):
    cursor = QTextCursor(documento)
    cursor.movePosition(QTextCursor.MoveOperation.End)
    if not documento.isEmpty():
        cursor.insertBlock()
    bloco = cursor.blockFormat()
    bloco.setTopMargin(11 if not documento.isEmpty() else 0)
    bloco.setBottomMargin(3)
    cursor.setBlockFormat(bloco)

    autor_formato = QTextCharFormat()
    autor_formato.setForeground(QColor("#E6B96B" if autor == "VOCÊ" else "#36E4C5"))
    autor_formato.setFontWeight(QFont.Weight.DemiBold)
    cursor.insertText(autor, autor_formato)
    if horario:
        hora_formato = QTextCharFormat()
        hora_formato.setForeground(QColor("#9CB3B7"))
        cursor.insertText(f"    {horario}", hora_formato)
    cursor.insertBlock()
    bloco.setTopMargin(0)
    cursor.setBlockFormat(bloco)
    cursor.setCharFormat(QTextCharFormat())
    if markdown:
        cursor.insertFragment(QTextDocumentFragment.fromMarkdown(mensagem, MARKDOWN))
    else:
        cursor.insertText(mensagem)
    return cursor


class JanelaPrincipal(QMainWindow):
    comando_voz = Signal(object, str, str)
    resposta_ia = Signal(str)
    fim_fala = Signal(str)
    estado_ollama = Signal(str)

    def __init__(self):
        super().__init__()

        self.monitor = MonitorSistema()
        self.voz = VozAtrios()
        self.escuta = EscutaAtrios()
        self.inteligencia = InteligenciaAtrios()
        try:
            self.preferencias = self.inteligencia.memoria.ler_configuracoes()
        except sqlite3.Error:
            logger.exception("Falha ao ler as configurações pessoais")
            self.preferencias = {}
        self.windows = ControleWindows()
        self.configuracao_facial = CONFIGURACAO_FACIAL
        self.microfone_ativo = False
        self.aguardando_comando = False
        self.captura = None
        self.captura_finalizada = threading.Event()
        self.captura_finalizada.set()
        self.falas_pendentes = 0
        self.processando = False
        self.dialogo_ativo = False
        self.verificando_ollama = False
        self.encerrando = threading.Event()
        self.resultados = queue.SimpleQueue()
        self.alertas_desempenho = {"CPU": (None, float("-inf")), "memória": (None, float("-inf"))}
        self.saudacao_inicial = self.saudacao(self.preferencias.get("nome", ""))

        self.setWindowTitle("ÁTRIOS | Central de Inteligência")
        self.setMinimumSize(620, 620)
        self.resize(1120, 760)

        self.criar_interface()
        self.aplicar_estilo()
        self.comando_voz.connect(self.processar_voz)
        self.resposta_ia.connect(self.exibir_resposta_ia)
        self.fim_fala.connect(self.finalizar_fala)
        self.estado_ollama.connect(self.exibir_estado_ollama)
        self.timer_resultados = QTimer(self, interval=35)
        self.timer_resultados.timeout.connect(self.entregar_resultados)
        self.timer_encerramento = QTimer(self, interval=35)
        self.timer_encerramento.timeout.connect(self.verificar_encerramento)
        self.timer_escuta = QTimer(self)
        self.timer_escuta.setSingleShot(True)
        self.timer_escuta.timeout.connect(self.iniciar_escuta)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.atualizar_sistema)
        self.timer.start(1000)

        self.atualizar_sistema()
        self.atualizar_estado()
        self.estilizar_indicador(self.ollama, "OLLAMA | VERIFICANDO", "#B3C7CA")
        self.timer_ollama = QTimer(self)
        self.timer_ollama.timeout.connect(self.verificar_ollama)
        self.timer_ollama.start(30000)
        self.verificar_ollama()
        self.timer_lembretes = QTimer(self)
        self.timer_lembretes.timeout.connect(self.verificar_lembretes)
        self.timer_lembretes.start(15000)
        QTimer.singleShot(0, self.verificar_lembretes)

    def criar_interface(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        layout.setContentsMargins(20, 16, 20, 18)
        layout.setSpacing(12)

        cabecalho = QHBoxLayout()
        titulo = QLabel("ÁTRIOS")
        titulo.setObjectName("titulo")
        cabecalho.addWidget(titulo)
        versao = QLabel(QApplication.applicationVersion() or "1.0.2")
        versao.setObjectName("versao")
        cabecalho.addWidget(versao)
        cabecalho.addStretch()
        self.relogio = QLabel()
        self.relogio.setObjectName("relogio")
        cabecalho.addWidget(self.relogio)
        layout.addLayout(cabecalho)

        self.area = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self.area.setSpacing(12)
        layout.addLayout(self.area, 1)

        operacoes = QFrame()
        operacoes.setObjectName("painel")
        coluna = QVBoxLayout(operacoes)
        coluna.setContentsMargins(14, 12, 14, 12)
        coluna.setSpacing(8)

        titulo_sistema = QLabel("PAINEL DO SISTEMA")
        titulo_sistema.setObjectName("secao")
        coluna.addWidget(titulo_sistema)
        metricas = QGridLayout()
        metricas.setHorizontalSpacing(9)
        metricas.setVerticalSpacing(4)
        self.barra_cpu = QProgressBar()
        self.barra_cpu.setAccessibleName("Uso da CPU")
        self.barra_ram = QProgressBar()
        self.barra_ram.setObjectName("memoria")
        self.barra_ram.setAccessibleName("Uso da memória RAM")
        self.barra_disco = QProgressBar()
        self.barra_disco.setObjectName("disco")
        self.barra_disco.setAccessibleName("Uso de armazenamento")
        for indice, (nome, barra) in enumerate((
            ("CPU", self.barra_cpu), ("RAM", self.barra_ram), ("DISCO", self.barra_disco),
        )):
            rotulo = QLabel(nome)
            rotulo.setObjectName("metrica")
            metricas.addWidget(rotulo, 0, indice)
            metricas.addWidget(barra, 1, indice)
            metricas.setColumnStretch(indice, 1)
        coluna.addLayout(metricas)
        self.armazenamento = QLabel("Consultando armazenamento…")
        self.armazenamento.setObjectName("armazenamento")
        self.armazenamento.setWordWrap(True)
        coluna.addWidget(self.armazenamento)

        self.nucleo = NucleoAtrios()
        coluna.addWidget(self.nucleo, 1)

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.ollama = QLabel()
        self.ollama.setWordWrap(True)
        indicadores = QGridLayout()
        indicadores.addWidget(self.status, 0, 0)
        indicadores.addWidget(self.ollama, 0, 1)
        indicadores.setColumnStretch(0, 1)
        indicadores.setColumnStretch(1, 1)
        coluna.addLayout(indicadores)

        botoes = QHBoxLayout()
        self.botao_microfone = QPushButton("MICROFONE: OFF")
        self.botao_microfone.clicked.connect(self.alternar_microfone)
        self.botao_camera = QPushButton("CÂMERA: OFF")
        self.botao_camera.setEnabled(False)
        self.botao_camera.setToolTip(
            "Reconhecimento facial desativado" if not self.configuracao_facial.habilitado
            else "Reconhecimento facial aguardando implementação"
        )
        botoes.addWidget(self.botao_microfone, 1)
        botoes.addWidget(self.botao_camera, 1)
        coluna.addLayout(botoes)

        painel_chat = QFrame()
        painel_chat.setObjectName("painel")
        chat = QVBoxLayout(painel_chat)
        chat.setContentsMargins(14, 12, 14, 12)
        chat.setSpacing(8)
        topo_chat = QHBoxLayout()
        rotulo_chat = QLabel("CONVERSA")
        rotulo_chat.setObjectName("secao")
        topo_chat.addWidget(rotulo_chat)
        topo_chat.addStretch()
        for texto, acao in (
            ("Histórico", self.abrir_historico), ("Configurações", self.abrir_configuracoes),
            ("Sobre", self.abrir_sobre),
        ):
            botao = QPushButton(texto)
            botao.setProperty("secundario", True)
            botao.clicked.connect(acao)
            topo_chat.addWidget(botao)
        chat.addLayout(topo_chat)

        self.conversa = QTextEdit()
        self.conversa.setDocument(DocumentoConversa(self.conversa))
        self.conversa.setReadOnly(True)
        self.conversa.setAcceptRichText(False)
        self.conversa.setAccessibleName("Mensagens da conversa")
        self.conversa.setMinimumHeight(120)
        self.conversa.document().setDocumentMargin(11)
        chat.addWidget(self.conversa, 1)
        self.adicionar_conversa("ÁTRIOS", self.saudacao_inicial)

        entrada_layout = QHBoxLayout()
        self.entrada = QLineEdit()
        self.entrada.setPlaceholderText("Digite um comando ou uma pergunta")
        self.entrada.returnPressed.connect(self.enviar_mensagem)
        self.botao_enviar = QPushButton("Enviar")
        self.botao_enviar.setObjectName("enviar")
        self.botao_enviar.clicked.connect(self.enviar_mensagem)
        self.botao_limpar = QPushButton("Limpar histórico")
        self.botao_limpar.setProperty("secundario", True)
        self.botao_limpar.clicked.connect(self.limpar_historico)
        entrada_layout.addWidget(self.entrada, 1)
        entrada_layout.addWidget(self.botao_enviar)
        entrada_layout.addWidget(self.botao_limpar)
        chat.addLayout(entrada_layout)
        self.area.addWidget(operacoes, 0)
        self.area.addWidget(painel_chat, 1)
        self.ultimo_disco = float("-inf")
        self.reorganizar_area(self.width())

    def reorganizar_area(self, largura):
        largura_paineis = sum(self.area.itemAt(i).widget().minimumSizeHint().width() for i in (0, 1))
        vertical = largura < max(790, largura_paineis + 52)
        self.area.setDirection(
            QBoxLayout.Direction.TopToBottom if vertical else QBoxLayout.Direction.LeftToRight
        )
        self.area.setStretch(0, 0 if vertical else 4)
        self.area.setStretch(1, 1 if vertical else 6)

    def resizeEvent(self, event):
        if hasattr(self, "area"):
            self.reorganizar_area(event.size().width())
        super().resizeEvent(event)

    def atualizar_sistema(self):
        cpu = self.monitor.obter_cpu()
        ram = self.monitor.obter_memoria()
        self.barra_cpu.setValue(int(cpu))
        self.barra_ram.setValue(int(ram))
        self.relogio.setText(datetime.now().strftime("%d/%m/%Y  ·  %H:%M:%S"))
        agora = monotonic()
        self.verificar_alertas(cpu, ram, agora)
        if agora - self.ultimo_disco < 15:
            return
        self.ultimo_disco = agora
        try:
            unidade, disco = self.monitor.armazenamento()
            self.barra_disco.setValue(int(disco.percent))
            self.armazenamento.setText(
                f"{unidade}  ·  {disco.free / 1024**3:.1f} GiB livres de {disco.total / 1024**3:.1f} GiB"
            )
        except OSError:
            self.barra_disco.reset()
            self.armazenamento.setText("Armazenamento indisponível")

    def verificar_alertas(self, cpu, ram, agora):
        for metrica, uso in (("CPU", cpu), ("memória", ram)):
            inicio, ultimo = self.alertas_desempenho[metrica]
            if uso < 90:
                inicio = None
            elif inicio is None:
                inicio = agora
            elif agora - inicio >= 30 and ultimo < inicio and agora - ultimo >= 300:
                ultimo = agora
                self.adicionar_conversa(
                    "ÁTRIOS", f"Uso de {metrica} sustentado em {uso:.0f}%, {self.tratamento()}. "
                    "Vale revisar os aplicativos em segundo plano.",
                )
            self.alertas_desempenho[metrica] = (inicio, ultimo)

    def alternar_microfone(self):
        self.microfone_ativo = not self.microfone_ativo
        estado = "ON" if self.microfone_ativo else "OFF"
        self.botao_microfone.setText(f"MICROFONE: {estado}")
        if not self.microfone_ativo:
            self.aguardando_comando = False
            self.cancelar_escuta()
        self.atualizar_estado()

    def cancelar_escuta(self):
        self.timer_escuta.stop()
        if self.captura is not None:
            self.captura.set()

    def atualizar_estado(self):
        if self.processando:
            modo, estado, cor = "processamento", "Processando", "#E6B96B"
        elif self.falas_pendentes:
            modo, estado, cor = "fala", "Falando", "#E6B96B"
        elif not self.microfone_ativo or self.dialogo_ativo:
            modo, estado, cor = "espera", "Em espera", "#B3C7CA"
        elif self.aguardando_comando:
            modo, estado, cor = "escuta", "Ouvindo comando", "#36E4C5"
        else:
            modo, estado, cor = "escuta", "Ouvindo por Átrios", "#36E4C5"
        self.nucleo.definir_estado(modo)
        self.estilizar_indicador(self.status, estado, cor)

        if (self.microfone_ativo and not self.processando and not self.falas_pendentes
                and not self.dialogo_ativo and not self.encerrando.is_set()):
            self.timer_escuta.start(250)

    def estilizar_indicador(self, indicador, estado, cor):
        indicador.setText(f"●  {estado}")
        indicador.setStyleSheet(
            f"color: {cor}; background: #101D24; border: 1px solid #25403F;"
            "border-radius: 6px; padding: 7px; font-weight: bold;"
        )

    def verificar_ollama(self):
        if self.verificando_ollama or self.processando or self.encerrando.is_set():
            return
        self.verificando_ollama = True
        self.timer_resultados.start()
        threading.Thread(target=self.consultar_ollama, daemon=True).start()

    def consultar_ollama(self):
        estado = self.inteligencia.estado_conexao()
        if not self.encerrando.is_set():
            self.resultados.put(("ollama", (estado,)))

    @Slot(str)
    def exibir_estado_ollama(self, estado):
        self.verificando_ollama = False
        texto, cor = {
            "online": ("OLLAMA | ONLINE", "#36E4C5"),
            "sem_modelo": ("OLLAMA | MODELO AUSENTE", "#E6B96B"),
            "offline": ("OLLAMA | OFFLINE", "#E6B96B"),
        }[estado]
        self.estilizar_indicador(self.ollama, texto, cor)

    def iniciar_escuta(self):
        if (not self.microfone_ativo or self.processando or self.falas_pendentes
                or self.dialogo_ativo
                or self.captura is not None or self.encerrando.is_set()):
            return
        self.captura = threading.Event()
        self.captura_finalizada.clear()
        self.timer_resultados.start()
        threading.Thread(
            target=self.ouvir_microfone, args=(self.captura,), daemon=True
        ).start()

    def ouvir_microfone(self, cancelamento):
        mensagem = ""
        erro = ""
        try:
            mensagem = self.escuta.ouvir(cancelamento, self.captura_finalizada) or ""
        except Exception:
            logger.exception("Falha no reconhecimento de voz")
            erro = "Verifique o microfone e a conexão com o serviço de reconhecimento."
        finally:
            self.captura_finalizada.set()
        if not self.encerrando.is_set():
            self.resultados.put(("microfone", (cancelamento, mensagem, erro)))

    @Slot(object, str, str)
    def processar_voz(self, cancelamento, mensagem, erro):
        self.captura = None
        if cancelamento.is_set() or (not mensagem and not erro):
            self.atualizar_estado()
            return
        if erro:
            self.alternar_microfone()
            self.adicionar_conversa("ÁTRIOS", erro)
            return
        if self.aguardando_comando:
            self.aguardando_comando = False
            self.tratar_mensagem(mensagem)
            return

        comando = self.escuta.detectar_ativacao(mensagem)
        if comando == "ATIVAR":
            self.aguardando_comando = True
            self.exibir_resposta(f"Às suas ordens, {self.tratamento()}.")
        elif comando:
            self.tratar_mensagem(comando)
        else:
            self.atualizar_estado()

    def adicionar_conversa(self, autor, mensagem, *, markdown=False):
        cursor = inserir_mensagem(
            self.conversa.document(), autor, mensagem, datetime.now().strftime("%H:%M:%S"),
            markdown=markdown,
        )
        self.conversa.setTextCursor(cursor)
        self.conversa.ensureCursorVisible()

    def exibir_resposta(self, resposta, *, fala=None, markdown=False):
        self.adicionar_conversa("ÁTRIOS", resposta, markdown=markdown)
        if markdown:
            fala = QTextDocumentFragment.fromMarkdown(resposta, MARKDOWN).toPlainText()
        self.reproduzir_resposta(fala or resposta)

    def tratamento(self):
        return tratamento_preferido(self.preferencias)

    def saudacao(self, nome=""):
        contato = self.tratamento()
        if nome and nome.casefold() != contato.casefold():
            contato = f"{contato} {nome}"
        return f"{saudacao_por_hora(datetime.now().hour)}, {contato}. Estou à sua disposição."

    def reproduzir_resposta(self, fala):
        if self.preferencias.get("voz_ativa", "1") != "1":
            self.atualizar_estado()
            return
        self.cancelar_escuta()
        self.falas_pendentes += 1
        self.timer_resultados.start()
        fila = self.resultados
        self.voz.falar(
            fala, lambda erro: fila.put(("voz", (erro,))),
            volume=self.valor_voz("volume", 100, 0, 100) / 100,
            velocidade=self.valor_voz("velocidade", 165, 80, 300),
            modo=self.preferencias.get("motor_voz", "edge"),
            ritmo=self.valor_voz("ritmo_neural", -8, -50, 50),
            tom=self.valor_voz("tom_neural", -15, -100, 100),
        )
        self.atualizar_estado()

    def valor_voz(self, chave, padrao, minimo, maximo):
        try:
            return max(minimo, min(maximo, int(self.preferencias.get(chave, padrao))))
        except (ValueError, TypeError):
            return padrao

    def abrir_configuracoes(self):
        painel = QDialog(self)
        painel.setWindowTitle("Configurações do ÁTRIOS")
        formulario = QFormLayout(painel)
        nome = QLineEdit(self.nome_usuario())
        nome.setMaxLength(80)
        tratamento = QLineEdit(self.tratamento())
        tratamento.setMaxLength(40)
        voz_ativa = QCheckBox("Ativar respostas faladas")
        voz_ativa.setChecked(self.preferencias.get("voz_ativa", "1") == "1")
        volume = QSpinBox()
        volume.setRange(0, 100)
        volume.setSuffix(" %")
        volume.setValue(self.valor_voz("volume", 100, 0, 100))
        velocidade = QSpinBox()
        velocidade.setRange(80, 300)
        velocidade.setSuffix(" palavras/min")
        velocidade.setValue(self.valor_voz("velocidade", 165, 80, 300))
        motor = QComboBox()
        motor.addItem("Edge TTS · neural online", "edge")
        motor.addItem("Windows SAPI · offline", "sapi")
        motor.setCurrentIndex(1 if self.preferencias.get("motor_voz") == "sapi" else 0)
        voz = QLabel(VOZ_NEURAL)
        ritmo = QSpinBox()
        ritmo.setRange(-50, 50)
        ritmo.setSuffix(" %")
        ritmo.setValue(self.valor_voz("ritmo_neural", -8, -50, 50))
        tom = QSpinBox()
        tom.setRange(-100, 100)
        tom.setSuffix(" Hz")
        tom.setValue(self.valor_voz("tom_neural", -15, -100, 100))
        for campo in (voz, ritmo, tom):
            campo.setEnabled(motor.currentData() == "edge")
            motor.currentIndexChanged.connect(
                lambda _, controle=campo: controle.setEnabled(motor.currentData() == "edge")
            )
        privacidade = QLabel("No modo Edge, o texto falado é enviado à Microsoft. Use SAPI para síntese local.")
        privacidade.setWordWrap(True)
        formulario.addRow("Nome", nome)
        formulario.addRow("Forma de tratamento", tratamento)
        formulario.addRow(voz_ativa)
        formulario.addRow("Motor de voz", motor)
        formulario.addRow(privacidade)
        formulario.addRow("Voz neural", voz)
        formulario.addRow("Volume", volume)
        formulario.addRow("Ritmo neural", ritmo)
        formulario.addRow("Tonalidade neural", tom)
        formulario.addRow("Velocidade SAPI", velocidade)
        botoes = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        botoes.button(QDialogButtonBox.StandardButton.Save).setText("Salvar")
        botoes.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        botoes.accepted.connect(painel.accept)
        botoes.rejected.connect(painel.reject)
        formulario.addRow(botoes)
        with self.pausar_escuta_para_dialogo():
            if painel.exec() != QDialog.DialogCode.Accepted:
                return
        valores = {
            "nome": nome.text().strip(), "voz_ativa": str(int(voz_ativa.isChecked())),
            "volume": str(volume.value()), "velocidade": str(velocidade.value()),
            "tratamento": tratamento_preferido({"tratamento": tratamento.text()}),
            "motor_voz": motor.currentData(),
            "ritmo_neural": str(ritmo.value()), "tom_neural": str(tom.value()),
        }
        try:
            self.inteligencia.memoria.salvar_configuracoes(valores)
        except sqlite3.Error:
            logger.exception("Falha ao salvar configurações")
            QMessageBox.warning(self, "Configurações", "Não foi possível salvar as configurações.")
            return
        self.preferencias.update(valores)

    def nome_usuario(self):
        try:
            return self.inteligencia.memoria.ler_configuracoes().get("nome", "")
        except sqlite3.Error:
            logger.exception("Falha ao consultar o nome do usuário")
            return self.preferencias.get("nome", "")

    def abrir_historico(self):
        try:
            historico = self.inteligencia.memoria.recuperar_historico(
                100, timeout=0.25, incluir_horario=True,
            )
        except sqlite3.Error:
            logger.exception("Falha ao consultar histórico")
            QMessageBox.warning(self, "Histórico", "Não foi possível consultar o histórico.")
            return
        painel = QDialog(self)
        painel.setWindowTitle("Histórico do Ollama · últimas 100 interações")
        painel.resize(680, 480)
        layout = QVBoxLayout(painel)
        texto = QTextEdit()
        texto.setDocument(DocumentoConversa(texto))
        texto.setReadOnly(True)
        for pergunta, resposta, horario in historico:
            data = datetime.fromtimestamp(horario).strftime("%d/%m/%Y %H:%M") if horario is not None else ""
            inserir_mensagem(texto.document(), "VOCÊ", pergunta)
            inserir_mensagem(texto.document(), "ÁTRIOS", resposta, data, markdown=True)
        if not historico:
            texto.setPlainText("Nenhuma conversa com o Ollama foi salva.")
        layout.addWidget(texto)
        fechar = QPushButton("FECHAR")
        fechar.clicked.connect(painel.accept)
        layout.addWidget(fechar)
        with self.pausar_escuta_para_dialogo():
            painel.exec()

    def abrir_sobre(self):
        with self.pausar_escuta_para_dialogo():
            QMessageBox.about(
                self, "Sobre o ÁTRIOS",
                f"ÁTRIOS {QApplication.applicationVersion() or '1.0.2'}\n"
                "Assistente pessoal para Windows desenvolvido como projeto acadêmico.\n\n"
                "Interface PySide6 · Ollama (llama3.2:3b) · Memória SQLite",
            )

    def verificar_lembretes(self):
        if self.encerrando.is_set():
            return
        try:
            vencidos = self.inteligencia.memoria.lembretes_vencidos(int(datetime.now().timestamp()))
        except sqlite3.Error:
            logger.exception("Falha ao consultar lembretes")
            return
        if vencidos:
            QApplication.alert(self, 5000)
        for identificador, texto, _ in sorted(vencidos, key=lambda registro: (registro[2], registro[0])):
            self.exibir_resposta(f"Lembrete #{identificador}: {texto}")

    @Slot(str)
    def finalizar_fala(self, erro):
        self.falas_pendentes -= 1
        if erro:
            self.adicionar_conversa("ÁTRIOS", erro)
        self.atualizar_estado()

    def enviar_mensagem(self):
        mensagem = self.entrada.text().strip()
        if mensagem and not self.processando and not self.dialogo_ativo:
            self.entrada.clear()
            self.aguardando_comando = False
            self.tratar_mensagem(mensagem)

    @staticmethod
    def consultar_relogio(comando):
        consulta = comando.replace(",", " ").split()
        consulta = " ".join(consulta)
        consulta = re.sub(r"^(?:por favor )?(?:(?:pode )?(?:me )?(?:dizer|diga|informe|mostre) )?", "", consulta)
        consulta = re.sub(r"(?: por favor)$", "", consulta)
        consulta = re.sub(r"(?: (?:agora|no windows|no computador))+$", "", consulta)
        horario = re.fullmatch(
            r"(?:quantas horas sao|que horas sao|que hora e|qual(?: e)? (?:a hora|o horario)"
            r"|as horas|horas|hora atual|horario atual)(?: (?:locais?|de agora))?", consulta
        )
        data = re.fullmatch(
            r"(?:que dia (?:e )?hoje|qual(?: e)? (?:a data|o dia)(?: de hoje)?"
            r"|(?:a )?data (?:atual|de hoje)|data|dia de hoje)", consulta
        )
        ambos = re.fullmatch(
            r"(?:(?:qual(?: e)? )?a )?(?:data e hora|hora e data)(?: (?:atuais|locais|de hoje))?", consulta
        )
        if not (horario or data or ambos):
            return None
        agora = datetime.now()
        hora_formatada = agora.strftime("%H horas e %M minutos")
        if horario:
            return f"Agora são {hora_formatada}."
        semana = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
                  "sexta-feira", "sábado", "domingo")
        resposta = f"Hoje é {semana[agora.weekday()]}, {agora:%d/%m/%Y}."
        return f"{resposta} Agora são {hora_formatada}." if ambos else resposta

    def tratar_mensagem(self, mensagem):
        self.adicionar_conversa("VOCÊ", mensagem)
        normalizado = normalizar_comando(mensagem)
        resposta = self.consultar_relogio(normalizado)
        if resposta is not None:
            tratamento = self.tratamento()
            vocativo = tratamento[:1].upper() + tratamento[1:]
            self.exibir_resposta(f"{vocativo}, {resposta[:1].lower()}{resposta[1:]}")
            return
        try:
            resposta = self.inteligencia.memoria.tratar_comando_pessoal(
                mensagem, normalizado, datetime.now(),
            )
        except sqlite3.Error:
            logger.exception("Falha ao acessar os dados pessoais")
            resposta = "Não consegui acessar seus dados pessoais. Tente novamente."
        if resposta is not None:
            if "\n" in resposta:
                resposta = f"Seus registros, {self.tratamento()}:\n{resposta}"
                fala = f"Deixei os registros na tela, {self.tratamento()}."
            else:
                fala = None
            self.exibir_resposta(resposta, fala=fala)
            return

        resposta = self.windows.executar(mensagem, self.confirmar_pesquisa)
        if resposta is not None:
            if resposta.endswith("."):
                resposta = f"{resposta[:-1]}, {self.tratamento()}."
            self.exibir_resposta(resposta)
            return

        informacoes = {
            "nome do computador": self.monitor.nome_computador,
            "sistema operacional": self.monitor.sistema_operacional,
            "processador": self.monitor.processador,
            "cpu": self.monitor.processador,
            "uso da cpu": self.monitor.processador,
            "uso do processador": self.monitor.processador,
            "quanto de cpu esta sendo usado": self.monitor.processador,
            "ram": self.monitor.memoria,
            "memoria ram": self.monitor.memoria,
            "memoria": self.monitor.memoria,
            "uso da ram": self.monitor.memoria,
            "uso de memoria": self.monitor.memoria,
            "quanto de ram tenho": self.monitor.memoria,
            "espaco em disco": self.monitor.disco,
            "espaco livre em disco": self.monitor.disco,
            "quanto espaco em disco tenho": self.monitor.disco,
            "informacoes do sistema": self.monitor.resumo,
            "informacoes do computador": self.monitor.resumo,
            "desempenho": self.monitor.desempenho,
            "desempenho do computador": self.monitor.desempenho,
            "como esta o desempenho": self.monitor.desempenho,
            "como esta o desempenho do computador": self.monitor.desempenho,
            "tem algum problema de desempenho": self.monitor.desempenho,
            "bateria": self.monitor.bateria,
            "nivel de bateria": self.monitor.bateria,
            "nivel da bateria": self.monitor.bateria,
            "quanto de bateria resta": self.monitor.bateria,
        }
        consulta = re.sub(r"^(?:qual(?: e)?|informe|mostre|consulte|me diga) (?:[oa]s? )?", "", normalizado)

        if consulta in informacoes:
            try:
                leitura = informacoes[consulta]()
                resposta = f"Confira a leitura do Windows, {self.tratamento()}. {leitura}"
            except OSError:
                logger.exception("Falha ao consultar informações do computador")
                resposta = f"Não consegui consultar essa informação do computador, {self.tratamento()}."
        elif normalizado in ("quem e voce", "quem voce e", "qual e o seu nome",
                             "qual seu nome", "qual e seu nome", "seu nome", "como voce se chama"):
            resposta = f"Sou o ÁTRIOS, seu assistente digital, {self.tratamento()}."
        elif normalizado in ("ola", "oi", "bom dia", "boa tarde", "boa noite"):
            resposta = self.saudacao(self.nome_usuario())
        elif normalizado == "tudo bem":
            resposta = f"Estou à disposição, {self.tratamento()}. O painel mostra as leituras atuais."
        else:
            self.cancelar_escuta()
            self.definir_processamento(True)
            self.atualizar_estado()
            self.timer_resultados.start()
            threading.Thread(
                target=self.processar_ia, args=(mensagem, self.tratamento()), daemon=True
            ).start()
            return
        self.exibir_resposta(resposta)

    def definir_processamento(self, ativo):
        self.processando = ativo
        self.entrada.setEnabled(not ativo)
        self.botao_enviar.setEnabled(not ativo)
        self.botao_limpar.setEnabled(not ativo)

    @contextmanager
    def pausar_escuta_para_dialogo(self):
        self.dialogo_ativo = True
        self.cancelar_escuta()
        self.atualizar_estado()
        try:
            yield
        finally:
            self.dialogo_ativo = False
            self.atualizar_estado()

    def confirmar_pesquisa(self, consulta):
        with self.pausar_escuta_para_dialogo():
            aviso = QMessageBox(self)
            aviso.setWindowTitle("Confirmar pesquisa online")
            aviso.setTextFormat(Qt.TextFormat.PlainText)
            aviso.setText("Enviar esta consulta ao Google?\n\n" + consulta)
            aviso.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            aviso.button(QMessageBox.StandardButton.Yes).setText("Pesquisar")
            aviso.button(QMessageBox.StandardButton.No).setText("Cancelar")
            aviso.setDefaultButton(QMessageBox.StandardButton.No)
            return aviso.exec() == QMessageBox.StandardButton.Yes

    def limpar_historico(self):
        if self.processando or self.dialogo_ativo:
            return
        with self.pausar_escuta_para_dialogo():
            escolha = QMessageBox.question(
                self, "Limpar histórico",
                "Apagar as mensagens da tela e o histórico do ÁTRIOS salvo neste computador?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if escolha != QMessageBox.StandardButton.Yes:
                return
            try:
                self.inteligencia.memoria.limpar_historico()
            except sqlite3.Error:
                logger.exception("Falha ao limpar o histórico")
                self.adicionar_conversa("ÁTRIOS", "Não consegui limpar o histórico. Tente novamente.")
                return
            self.aguardando_comando = False
            self.conversa.clear()
            self.adicionar_conversa("ÁTRIOS", "Histórico limpo.")

    def processar_ia(self, mensagem, tratamento):
        try:
            resposta = self.inteligencia.responder(mensagem, tratamento=tratamento)
        except Exception:
            logger.exception("Falha no processamento da mensagem")
            resposta = falha_ia(tratamento)
        if not self.encerrando.is_set():
            self.resultados.put(("ia", (resposta,)))

    @Slot(str)
    def exibir_resposta_ia(self, resposta):
        self.definir_processamento(False)
        self.entrada.setFocus()
        self.exibir_resposta(resposta, markdown=True)
        self.verificar_ollama()

    @Slot()
    def entregar_resultados(self):
        sinais = {
            "ollama": self.estado_ollama, "microfone": self.comando_voz,
            "voz": self.fim_fala, "ia": self.resposta_ia,
        }
        try:
            while not self.encerrando.is_set():
                origem, argumentos = self.resultados.get_nowait()
                sinais[origem].emit(*argumentos)
        except queue.Empty:
            pass
        if not (self.verificando_ollama or self.captura or self.falas_pendentes or self.processando):
            self.timer_resultados.stop()

    def audio_encerrado(self):
        return self.captura_finalizada.is_set() and not self.voz.thread.is_alive()

    @Slot()
    def verificar_encerramento(self):
        if self.audio_encerrado():
            self.close()

    def closeEvent(self, event):
        if not self.encerrando.is_set():
            self.encerrando.set()
            self.timer.stop()
            self.timer_ollama.stop()
            self.timer_lembretes.stop()
            self.timer_resultados.stop()
            self.nucleo.timer.stop()
            self.cancelar_escuta()
            despedida = None
            if not QApplication.instance().property("verificarInicializacao"):
                texto = f"Encerrando a central. Até breve, {self.tratamento()}."
                self.adicionar_conversa("ÁTRIOS", texto)
                if self.preferencias.get("voz_ativa", "1") == "1":
                    despedida = (
                        texto, self.valor_voz("volume", 100, 0, 100) / 100,
                        self.valor_voz("velocidade", 165, 80, 300),
                    )
            self.voz.fechar(despedida)
        if not self.audio_encerrado():
            self.setEnabled(False)
            if not self.timer_encerramento.isActive():
                self.timer_encerramento.start()
            event.ignore()
            return
        self.timer_encerramento.stop()
        super().closeEvent(event)

    def aplicar_estilo(self):
        self.setStyleSheet("""
            QMainWindow, QWidget#central, QDialog {
                background: #080E13;
            }
            QWidget {
                color: #DDECEB;
                font-family: "Segoe UI";
                font-size: 13px;
            }
            QLabel#titulo {
                color: #36E4C5;
                font-size: 31px;
                font-weight: 700;
            }
            QLabel#versao {
                color: #E6B96B;
                font-weight: 700;
                padding: 5px 8px;
                border: 1px solid #59492F;
                border-radius: 5px;
                background: #171715;
            }
            QLabel#relogio, QLabel#armazenamento {
                color: #AFC6C9;
            }
            QLabel#secao {
                color: #D9F1ED;
                font-weight: 700;
            }
            QLabel#metrica {
                color: #AFC6C9;
                font-size: 11px;
                font-weight: 600;
            }
            QFrame#painel {
                background: #101920;
                border: 1px solid #25383D;
                border-radius: 11px;
            }
            QPushButton {
                background: #14252B;
                color: #64E9D0;
                border: 1px solid #345850;
                border-radius: 6px;
                padding: 7px 10px;
                font-weight: 600;
            }
            QPushButton[secundario="true"] {
                background: #111D24;
                color: #D0E3E4;
                border-color: #31454B;
            }
            QPushButton:hover, QPushButton:focus {
                background: #1D363A;
                border-color: #63D7C4;
            }
            QPushButton:pressed { background: #284E4D; }
            QPushButton#enviar {
                background: #36E4C5;
                color: #06201D;
                border-color: #36E4C5;
                padding: 7px 14px;
            }
            QPushButton#enviar:hover { background: #76F1DB; }
            QPushButton:disabled, QPushButton#enviar:disabled {
                background: #121D24;
                color: #899EA3;
                border-color: #2B3E43;
            }
            QProgressBar {
                background: #0B1318;
                border: 1px solid #2C4649;
                border-radius: 5px;
                color: #FFFFFF;
                font-size: 11px;
                text-align: center;
                min-height: 16px;
            }
            QProgressBar::chunk {
                background: #246D64;
                border-radius: 4px;
            }
            QProgressBar#memoria::chunk { background: #815E34; }
            QProgressBar#disco::chunk { background: #375C72; }
            QTextEdit, QLineEdit, QSpinBox {
                background: #0B1319;
                color: #E0F2F1;
                border: 1px solid #30434A;
                border-radius: 7px;
                padding: 7px;
                selection-background-color: #296660;
            }
            QLineEdit:focus { border-color: #36E4C5; }
        """)
