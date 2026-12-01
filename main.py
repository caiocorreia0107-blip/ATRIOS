
import ctypes
import faulthandler
import os
import sys
from pathlib import Path

ICONE = Path(__file__).resolve().parent / "assets" / "atrios.png"


def configurar_diagnostico():
    pasta = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Atrios"
    try:
        pasta.mkdir(parents=True, exist_ok=True)
        arquivo = (pasta / "diagnostico-nativo.log").open("ab", buffering=0)
    except OSError:
        if sys.stderr is not None:
            faulthandler.enable()
        return None
    faulthandler.enable(file=arquivo)
    return arquivo


class Atrios:

    def __init__(self):
        self.nome = "ÁTRIOS"
        self.versao = "1.0.2"

    def executar(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtGui import QIcon
        from PySide6.QtWidgets import QApplication, QMessageBox, QSplashScreen

        verificar = "--verificar-inicializacao" in sys.argv
        argumentos = [arg for arg in sys.argv if arg != "--verificar-inicializacao"]
        if sys.platform == "win32":
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Atrios.Academico.1")
        app = QApplication(argumentos)
        app.setApplicationName(self.nome)
        app.setApplicationVersion(self.versao)
        app.setProperty("verificarInicializacao", verificar)
        app.setWindowIcon(QIcon(str(ICONE)))
        splash = QSplashScreen(self.desenhar_splash())
        splash.show()
        splash.repaint()

        def abrir_janela():
            try:
                from interface.main_window import JanelaPrincipal

                self.janela = JanelaPrincipal()
                self.janela.show()
                splash.finish(self.janela)
                if verificar:
                    if app.windowIcon().isNull():
                        raise RuntimeError("O ícone do ÁTRIOS não foi carregado.")
                    QTimer.singleShot(0, self.janela.close)
                else:
                    self.janela.reproduzir_resposta(self.janela.saudacao())
            except Exception:
                import traceback

                detalhes = traceback.format_exc()
                if arquivo_diagnostico is not None:
                    arquivo_diagnostico.write(detalhes.encode("utf-8"))
                elif sys.stderr is not None:
                    sys.stderr.write(detalhes)
                splash.close()
                if not verificar:
                    QMessageBox.critical(
                        None, "ÁTRIOS", "Não foi possível iniciar. Consulte o diagnóstico do aplicativo."
                    )
                app.exit(1)

        QTimer.singleShot(0, abrir_janela)
        sys.exit(app.exec())

    def desenhar_splash(self):
        from PySide6.QtCore import QRect, Qt
        from PySide6.QtGui import QColor, QFont, QPainter, QPixmap

        imagem = QPixmap(460, 230)
        imagem.fill(QColor("#080E13"))
        desenho = QPainter(imagem)
        try:
            desenho.setRenderHint(QPainter.RenderHint.Antialiasing)
            desenho.setPen(QColor("#345850"))
            desenho.drawRoundedRect(QRect(9, 9, 442, 212), 12, 12)
            desenho.drawPixmap(QRect(194, 31, 72, 72), QPixmap(str(ICONE)))
            desenho.setFont(QFont("Segoe UI", 26, QFont.Weight.DemiBold))
            desenho.setPen(QColor("#36E4C5"))
            desenho.drawText(QRect(0, 107, 460, 45), Qt.AlignmentFlag.AlignCenter, f"{self.nome} {self.versao}")
            desenho.setFont(QFont("Segoe UI", 11))
            desenho.setPen(QColor("#E6B96B"))
            desenho.drawText(QRect(0, 163, 460, 30), Qt.AlignmentFlag.AlignCenter, "Inicializando")
        finally:
            desenho.end()
        return imagem


arquivo_diagnostico = None
if __name__ == "__main__":
    arquivo_diagnostico = configurar_diagnostico()
    assistente = Atrios()
    assistente.executar()

