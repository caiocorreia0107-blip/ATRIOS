# Instalação local da voz ATRIOS Prime V2

A entrega pública da versão 1.0.4 contém o código-fonte e um banco SQLite vazio. O modelo vocal e os binários de terceiros são obtidos separadamente de seus fornecedores. A síntese funciona offline após a instalação.

1. Instale o Python 3.14 x64 no Windows e execute `INSTALAR_ATRIOS.bat` na raiz do projeto. O Ollama é opcional para a síntese vocal.
2. Abra a [pasta oficial do Cadu medium](https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/cadu/medium) e consulte o [MODEL_CARD](https://huggingface.co/rhasspy/piper-voices/blob/main/pt/pt_BR/cadu/medium/MODEL_CARD) e as [orientações de licença do Piper](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md).
3. Se os termos permitirem seu uso, baixe `pt_BR-cadu-medium.onnx` e `pt_BR-cadu-medium.onnx.json` e salve ambos em `build/visao-modelos`, dentro do projeto. Guarde também o `MODEL_CARD` da mesma revisão para referência.
4. Confira os hashes abaixo com `Get-FileHash .\build\visao-modelos\pt_BR-cadu-medium.onnx*` no PowerShell. Se o fornecedor atualizar os arquivos, use uma revisão com os hashes indicados para reproduzir o perfil aprovado.
5. Abra `INICIAR_ATRIOS.bat`. Em **Configurações**, confira se as respostas faladas estão ativadas.

| Arquivo | SHA-256 da cópia validada |
| --- | --- |
| `pt_BR-cadu-medium.onnx` | `d5a662e3f606d5a49dd29ba9ce90c304ae45dd9543f8b0c773bcb0de282499de` |
| `pt_BR-cadu-medium.onnx.json` | `28c27ae86debf5e304176c5be533bbb3a483e456f42272eeb7dbfede48dae741` |

O pacote Python `imageio-ffmpeg` fornece o FFmpeg para Windows. O perfil precisa de uma compilação com o filtro `rubberband`. Se o modelo ou o processamento estiver indisponível, o ÁTRIOS usa a voz SAPI do Windows.
