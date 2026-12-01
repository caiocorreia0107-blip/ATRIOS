import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QWidget


class NucleoAtrios(QWidget):
    ESTADOS = {
        "espera": (0.25, "#36E4C5", 0.16),
        "escuta": (0.8, "#36E4C5", 0.42),
        "processamento": (2.4, "#E6B96B", 0.5),
        "fala": (1.1, "#E6B96B", 0.6),
    }

    def __init__(self):
        super().__init__()
        self.angulo = 0.0
        self.velocidade = 0.25
        self.fase = 0.0
        self.estado = "espera"
        self.setMinimumSize(160, 125)
        self.timer = QTimer(self, interval=40)
        self.timer.timeout.connect(self.animar)

    def definir_estado(self, estado):
        self.estado = estado

    def showEvent(self, event):
        super().showEvent(event)
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def animar(self):
        if self.window().isMinimized():
            return
        destino, _, _ = self.ESTADOS[self.estado]
        self.velocidade += (destino - self.velocidade) * 0.12
        self.angulo = (self.angulo + self.velocidade) % 360
        self.fase = (self.fase + 0.07 + self.velocidade * 0.025) % math.tau
        self.update()

    @staticmethod
    def ponto(raio, angulo):
        radianos = math.radians(angulo)
        return QPointF(raio * math.cos(radianos), raio * math.sin(radianos))

    def hexagono(self, painter, raio, angulo, cor, largura):
        painter.setPen(QPen(QColor(cor), largura))
        painter.drawPolygon(QPolygonF([self.ponto(raio, angulo + i * 60) for i in range(6)]))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)
        escala = min(self.width(), self.height(), 380) / 270
        painter.scale(escala, escala)

        _, destaque, brilho = self.ESTADOS[self.estado]
        pulso = (1 + math.sin(self.fase)) / 2
        cor = QColor(destaque)
        cor.setAlphaF(brilho * (0.17 + pulso * 0.18))
        halo = QRadialGradient(QPointF(), 131)
        halo.setColorAt(0, cor)
        halo.setColorAt(1, QColor("#0036E4C5"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(halo)
        painter.drawEllipse(QPointF(), 131, 131)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        for grau in range(0, 360, 10):
            painter.setPen(QPen(QColor("#2E514E"), 1))
            painter.drawLine(self.ponto(124, grau), self.ponto(118 if grau % 30 == 0 else 121, grau))

        self.hexagono(painter, 106, self.angulo, "#36E4C5", 1.7)
        self.hexagono(painter, 88, -self.angulo + 30, "#E6B96B", 1.5)
        self.hexagono(painter, 71 + brilho * pulso * 5, 30, destaque, 1.25)
        painter.setPen(QPen(QColor("#3C6360"), 1))
        painter.drawEllipse(QPointF(), 54, 54)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(destaque))
        for deslocamento in (0, 120, 240):
            painter.drawEllipse(self.ponto(106, self.angulo + deslocamento), 2.8, 2.8)
        painter.setPen(QColor("#F2FAF9"))
        painter.setFont(QFont("Segoe UI", 18, QFont.Weight.DemiBold))
        painter.drawText(QRectF(-54, -25, 108, 34), Qt.AlignmentFlag.AlignCenter, "ÁTRIOS")
        painter.setPen(QColor(destaque))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
        painter.drawText(QRectF(-54, 12, 108, 22), Qt.AlignmentFlag.AlignCenter, self.estado.upper())
        painter.end()
