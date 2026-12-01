# Relatório de testes do ÁTRIOS

## Correção 1.0.1

- Nove variações de perguntas sobre data ou hora, incluindo “Quantas horas são?”, passaram com relógio controlado. Cada resposta foi exibida no chat, encaminhada à síntese e resolvida sem chamar o Ollama. A rota de voz também foi exercitada com uma transcrição simulada.
- Uma pergunta de horário com o relógio real do Windows foi exibida no chat e reproduzida com SAPI. Perguntas sobre duração e datas históricas ficaram fora do roteamento local.
- A requisição ao Ollama foi inspecionada com HTTP simulado e continha data, hora e deslocamento UTC no contexto. O perfil no SQLite temporário foi preservado.
- O executável 1.0.1 abriu e encerrou com código 0 em teste automatizado no Windows de desenvolvimento.

## Resultados observados durante o desenvolvimento

| Verificação | Resultado observado e condições |
| --- | --- |
| Inicialização pela versão fonte | Janela, ícone e splash passaram no ambiente Windows com renderização Qt offscreen |
| Interface | Redimensionamento largo e estreito, quatro estados do núcleo, indicador de disco e Markdown passaram |
| IA local | O Ollama real respondeu, usou contexto do SQLite e entregou o resultado à thread da interface |
| Assistente pessoal | Cadastro e consultas, ajuste de voz, persistência, conclusão de tarefa e disparo único de lembrete passaram com banco temporário |
| Limpeza de histórico | Cancelamento preservou os dados. Confirmação removeu a conversa e preservou registros pessoais do banco de teste |
| Evolução do banco | Migração em banco temporário preservou registros antigos e passou a registrar horário para novas interações |
| Comandos autorizados | Destinos, rejeição de comandos fora da lista, confirmação e URL de pesquisa foram verificados com abertura simulada |
| Microfone e ativação | Houve captura com dispositivo real e transcrição simulada. Foram verificados o comando de ativação e o encerramento durante a captura |
| Voz e encerramento | O SAPI real reproduziu duas falas consecutivas. Foi verificado o encerramento durante a reprodução |
| Falha nativa | O faulthandler reproduziu a violação de acesso ao gravar uma imagem em um QBuffer que referenciava um QByteArray temporário. O ícone foi gerado com armazenamento próprio e a falha não reapareceu nos testes subsequentes do aplicativo |
| Executável | A versão empacotada abriu e encerrou com código 0 em teste automatizado no Windows usado para o desenvolvimento |

## Verificações da entrega

Em 30/11/2026, a conferência de entrega reutilizou o executável aprovado. O `pip check` passou e o `.gitignore` foi validado em um repositório temporário com amostras de arquivos privados e públicos. O executável tinha cabeçalho PE AMD64 e o mesmo SHA-256 do binário de referência. Os 209 arquivos da distribuição correspondiam ao manifesto do PyInstaller, incluindo runtime Python, plugin Qt para Windows, ícone, FLAC e PortAudio.

Os arquivos de entrega são `ATRIOS-1.0-Windows.zip` e `ATRIOS-1.0-Codigo-Fonte.zip`. A rotina de empacotamento verifica a lista de entradas e relê o conteúdo de cada arquivo para conferir CRC e equivalência com o original antes de publicar os ZIPs localmente.

## Cobertura pendente

- Transcrição Google ao vivo com áudio de microfone.
- Abertura visual de todos os aplicativos autorizados e teste em outro computador Windows.
- Reconhecimento facial permanece preparado para implementação futura, desativado e sem validação por webcam.
