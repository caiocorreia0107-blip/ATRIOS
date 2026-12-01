from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ConfiguracaoFacial:
    habilitado: bool = False
    camera: int = 0


class ReconhecedorFacial(Protocol):
    """Contrato para um futuro reconhecedor que recebe uma imagem RGB."""

    def identificar(self, imagem_rgb: bytes, largura: int, altura: int) -> str | None:
        ...


CONFIGURACAO_FACIAL = ConfiguracaoFacial()
