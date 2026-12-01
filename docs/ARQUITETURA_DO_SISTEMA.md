# Arquitetura do sistema

```mermaid
flowchart LR
    U["Pessoa usuária"] -->|"Texto"| UI["Janela PySide6"]
    U -->|"Áudio com microfone ativo"| STT["sounddevice e SpeechRecognition"]
    STT -->|"Transcrição pt-BR"| UI
    UI --> R["Roteamento por regras"]
    R -->|"Comandos permitidos"| W["Windows e psutil"]
    R -->|"Dados pessoais"| DB[("SQLite")]
    R -->|"Perguntas abertas"| IA["Integração Ollama"]
    IA -->|"Contexto e histórico"| DB
    IA <-->|"HTTP local"| O["Ollama · llama3.2:3b"]
    W --> UI
    DB --> UI
    IA --> UI
    UI -->|"Quando habilitado"| TTS["Piper Cadu → FFmpeg Prime V2 → MCI / SAPI"]
```

## Mapa dos módulos

| Arquivo | Responsabilidade |
| --- | --- |
| `main.py` | Inicialização, ícone, tela de abertura e diagnóstico nativo |
| `interface/main_window.py` | Layout, estados da interface, chat, diálogos, roteamento e coordenação de tarefas |
| `interface/animation.py` | Núcleo geométrico que reage a espera, escuta, processamento e fala |
| `core/intelligence.py` | Consulta de disponibilidade, contexto e comunicação HTTP com Ollama |
| `core/memory.py` | SQLite, migração de horário, perfil, registros pessoais e consultas |
| `core/personality.py` | Tratamento padrão, saudação por horário e mensagem de falha de conexão |
| `services/windows_control.py` | Comandos autorizados, resolução de aplicativos e pastas e pesquisa confirmada |
| `services/system_monitor.py` | CPU, memória, armazenamento, sistema operacional, nome do computador e bateria |
| `services/speech.py` | Captura cancelável, transcrição em português e palavra de ativação |
| `services/voice.py` | Fila de falas, Piper e FFmpeg locais, reprodução WAV via MCI e fallback SAPI na thread de voz |
| `services/face_recognition.py` | Configuração desativada e contrato de integração futura |
| `ATRIOS.spec` | Empacotamento para Windows com recursos e bibliotecas |

## Threads e encerramento

A thread principal é responsável pelos widgets. Workers de áudio e Ollama depositam resultados numa fila Python. Um timer da interface drena a fila e entrega os resultados pelos sinais Qt. O SAPI possui sua própria thread e o stream do microfone pertence à thread de captura. Ao fechar a janela, timers de operação são interrompidos, a escuta é cancelada e a interface aguarda a liberação dos recursos nativos de áudio.

A distribuição contém o runtime Python e as dependências coletadas pelo PyInstaller. Ollama e `llama3.2:3b` são instalados separadamente. O banco é criado no local definido pelo aplicativo e fica fora do pacote de entrega.
