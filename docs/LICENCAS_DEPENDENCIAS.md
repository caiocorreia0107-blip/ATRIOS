# Licenças de dependências da versão 1.0.4

O pacote acadêmico público inclui código, documentação, ícones e SQLite vazio. Pesos, executáveis, DLLs e pacotes Python são instalados localmente pelos procedimentos documentados. Esta revisão usa os metadados das versões instaladas e os termos dos fornecedores. Ela não concede direitos adicionais de redistribuição.

| Componente | Licença declarada ou termos aplicáveis |
| --- | --- |
| PySide6, Essentials, Addons, Shiboken6 e componentes Qt PDF e WebEngine da instalação | LGPL-3.0, GPL-2.0 ou GPL-3.0 conforme o módulo e a distribuição. Os componentes de terceiros do Qt têm seus próprios avisos |
| SpeechRecognition e psutil | BSD-3-Clause |
| comtypes, sounddevice e ONNX Runtime | MIT |
| pyttsx3 | MPL-2.0 |
| Piper TTS | GPL-3.0-or-later. O pacote usa eSpeak NG, com avisos próprios |
| imageio-ffmpeg | BSD para o wrapper. O FFmpeg 7.1 local incorpora Rubber Band e foi compilado com `--enable-gpl --enable-version3` |
| Python e SQLite | Python sob PSF-2.0 e licenças de componentes. SQLite em domínio público |
| Ollama e `llama3.2:3b` opcionais | Ollama sob MIT. Llama 3.2 sob licença comunitária própria da Meta. Instalados separadamente |
| PyInstaller opcional | GPL-2.0 com exceção de empacotamento e arquivos Apache-2.0. Hooks com metadados GPL-2.0/Apache-2.0 |

Dependências transitivas observadas na instalação Windows de referência:

- MIT ou variantes MIT: `altgraph`, `cffi` (MIT-0), `pathvalidate`, `pefile`, `setuptools`. O binário PortAudio incluído pelo sounddevice tem aviso próprio.
- Licenças BSD: `pycparser`, `pywin32-ctypes`, `protobuf`. O NumPy declara BSD-3-Clause e licenças adicionais de componentes, incluindo 0BSD, MIT, Zlib e CC0.
- Apache-2.0: `flatbuffers`. `packaging` oferece Apache-2.0 ou BSD-2-Clause.
- PSF ou termos Python relacionados: `audioop-lts`, `standard-aifc`, `standard-chunk`, `typing_extensions` e os avisos do `pywin32`. A distribuição intermediária `pypiwin32` declara licença indeterminada nos metadados consultados.
- A captura de áudio usa PortAudio e o SpeechRecognition usa um conversor FLAC auxiliar no Windows. Ambos são obtidos pelos pacotes dos fornecedores e têm termos próprios.

## Modelo vocal

O registro oficial da revisão auditada do Cadu medium descreve o conjunto de gravações do Cadu e a base rdh como CC0. O projeto Piper informa que o rótulo do repositório e a licença das gravações não constituem um direito autônomo de redistribuição dos pesos. A entrega pública exclui o ONNX e a configuração. A instalação é feita pelo usuário diretamente da origem. [Ficha do modelo](https://huggingface.co/rhasspy/piper-voices/blob/main/pt/pt_BR/cadu/medium/MODEL_CARD) · [Licenciamento de vozes Piper](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md)

[Termos do Qt](https://www.qt.io/development/open-source-lgpl-obligations) · [Licença do Piper](https://github.com/OHF-Voice/piper1-gpl/blob/main/COPYING) · [Licenciamento FFmpeg](https://ffmpeg.org/legal.html) · [Licença PyInstaller](https://pyinstaller.org/en/stable/license.html)
