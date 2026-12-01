@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "ATRIOS_PY=venv\Scripts\python.exe"

if not exist "%ATRIOS_PY%" (
    py -3.14 -m venv venv
    if errorlevel 1 (
        echo [ERRO] Instale o Python 3.14 para Windows com o inicializador py.
        goto falha
    )
)
"%ATRIOS_PY%" -c "import sys; raise SystemExit(sys.version_info[:2] != (3, 14))"
if errorlevel 1 (
    echo [ERRO] O ambiente existente usa um Python indisponivel ou diferente do 3.14.
    echo Preserve o ambiente antes de criar outro com o Python 3.14.
    goto falha
)
"%ATRIOS_PY%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERRO] Falha ao instalar as dependencias. Confira a conexao e as mensagens do pip.
    goto falha
)

set "ATRIOS_OLLAMA="
for /f "delims=" %%I in ('where ollama.exe 2^>nul') do if not defined ATRIOS_OLLAMA set "ATRIOS_OLLAMA=%%I"
if not defined ATRIOS_OLLAMA if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "ATRIOS_OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"

if not defined ATRIOS_OLLAMA (
    echo [AVISO] Instale o Ollama para Windows conforme o README para usar a IA local.
    goto fim
)
"%ATRIOS_OLLAMA%" pull llama3.2:3b
if errorlevel 1 (
    echo [AVISO] Abra o Ollama e execute: ollama pull llama3.2:3b
)

:fim
echo.
echo Ambiente Python pronto. Execute INICIAR_ATRIOS.bat.
pause
popd
exit /b 0

:falha
pause
popd
exit /b 1
