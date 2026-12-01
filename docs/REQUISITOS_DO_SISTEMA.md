# Requisitos do sistema

| Item | Código-fonte | Pacote Windows |
| --- | --- | --- |
| Plataforma | Windows de 64 bits | Windows de 64 bits com pacote gerado para AMD64 |
| Python | Python 3.14 e dependências de `requirements.txt` | Runtime incluído no pacote |
| Ferramenta de build | PyInstaller 6.22.3 para gerar a distribuição | Dispensada para executar o pacote |
| Inteligência artificial | Ollama disponível em `localhost:11434` e `llama3.2:3b` instalado separadamente | Mesmo requisito |
| Persistência | Permissão de escrita na raiz do projeto | Permissão de escrita ao lado de `ATRIOS.exe` |
| Entrada por voz | Microfone habilitado e internet para transcrição | Mesmo requisito |
| Resposta falada | Saída de áudio, Piper, FFmpeg com Rubber Band e modelo Cadu obtido separadamente. Voz SAPI do Windows para fallback | Mesmo requisito |
| Office e VS Code | Instalação necessária para os respectivos comandos de abertura | Mesmo requisito |

O texto e os comandos locais permanecem disponíveis sem microfone ou Ollama. A internet é necessária para baixar dependências e modelo, transcrever áudio e abrir pesquisas online. A geração de respostas acontece no serviço Ollama local.

O ambiente de desenvolvimento e empacotamento usou Windows AMD64, Python 3.14.7 e PySide6 6.12.0. A validação não estabeleceu um mínimo de RAM nem homologou outras versões do Windows. A memória e o espaço necessários variam principalmente com o Ollama e o modelo instalado. Reserve espaço para o modelo, a distribuição e o banco local.

A execução da versão 1.0 dispensa webcam.

Consulte a [instalação do modelo Cadu](INSTALACAO_VOZ_PRIME.md) e as [licenças das dependências](LICENCAS_DEPENDENCIAS.md). A síntese Prime V2 não requer rede após a instalação.
