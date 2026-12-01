# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

projeto = Path(SPECPATH)
icone = projeto / "assets" / "atrios.ico"
dados = [
    (str(projeto / "assets" / "atrios.png"), "assets"),
    *collect_data_files("speech_recognition", includes=["flac-win32.exe"]),
]

analise = Analysis(
    [str(projeto / "main.py")],
    pathex=[str(projeto)],
    binaries=collect_dynamic_libs("_sounddevice_data"),
    datas=dados,
    hiddenimports=["pyttsx3.drivers.sapi5", "comtypes.gen.SpeechLib"],
    excludes=["numpy", "cv2", "PyQt6", "PyQt5"],
)
codigo = PYZ(analise.pure)
executavel = EXE(
    codigo, analise.scripts, [],
    exclude_binaries=True,
    name="ATRIOS",
    console=False,
    icon=str(icone),
    upx=False,
)
distribuicao = COLLECT(
    executavel, analise.binaries, analise.datas,
    upx=False,
    name="ATRIOS",
)
