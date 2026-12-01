# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

import imageio_ffmpeg
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

projeto = Path(SPECPATH)
icone = projeto / "assets" / "atrios.ico"
dados = [
    (str(projeto / "assets" / "atrios.png"), "assets"),
    (imageio_ffmpeg.get_ffmpeg_exe(), "imageio_ffmpeg/binaries"),
    (str(projeto / "build" / "visao-modelos" / "pt_BR-cadu-medium.onnx"), "voz"),
    (str(projeto / "build" / "visao-modelos" / "pt_BR-cadu-medium.onnx.json"), "voz"),
    (str(projeto / "docs" / "LICENCA_VOZ_CADU.txt"), "."),
    *collect_data_files("piper", includes=["espeak-ng-data/**"]),
    *collect_data_files("speech_recognition", includes=["flac-win32.exe"]),
]

analise = Analysis(
    [str(projeto / "main.py")],
    pathex=[str(projeto)],
    binaries=collect_dynamic_libs("_sounddevice_data") + collect_dynamic_libs("onnxruntime"),
    datas=dados,
    hiddenimports=["pyttsx3.drivers.sapi5", "comtypes.gen.SpeechLib"],
    excludes=["cv2", "PyQt6", "PyQt5"],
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
