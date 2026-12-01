@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "ATRIOS_PY=venv\Scripts\python.exe"
if not exist "%ATRIOS_PY%" (
    echo [ERRO] Ambiente virtual venv ausente. Execute INSTALAR_ATRIOS.bat.
    goto falha
)
if not exist "main.py" (
    echo [ERRO] main.py ausente. Mantenha este arquivo na pasta do projeto.
    goto falha
)

"%ATRIOS_PY%" -B -c "from importlib.util import find_spec; mods=('PySide6','psutil','sounddevice','speech_recognition','pyttsx3','comtypes','pythoncom'); faltam=[m for m in mods if find_spec(m) is None]; print('[ERRO] Modulos ausentes: '+', '.join(faltam)) if faltam else None; raise SystemExit(bool(faltam))"
if errorlevel 1 (
    echo [ERRO] Python ou dependencias indisponiveis. Execute INSTALAR_ATRIOS.bat.
    goto falha
)

"%ATRIOS_PY%" -B -c "from core.intelligence import InteligenciaAtrios; e=InteligenciaAtrios().estado_conexao(); print({'online':'[OK] Ollama e llama3.2:3b disponiveis.','offline':'[AVISO] Ollama offline. Abra ou instale o Ollama. Os comandos locais continuam disponiveis.','sem_modelo':'[AVISO] Modelo ausente. Execute: ollama pull llama3.2:3b'}[e])"
if errorlevel 1 goto falha
if /i "%~1"=="--verificar" goto fim

"%ATRIOS_PY%" -B -X faulthandler main.py
if errorlevel 1 (
    echo [ERRO] Falha de inicializacao. Consulte %LOCALAPPDATA%\Atrios\diagnostico-nativo.log.
    goto falha
)
:fim
popd
exit /b 0

:falha
if /i not "%~1"=="--verificar" pause
popd
exit /b 1
