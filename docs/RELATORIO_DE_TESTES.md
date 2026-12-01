# Relatório de testes do ÁTRIOS

## Validação da versão 1.0.4

- O Prime V2 gerou PCM idêntico ao WAV aprovado quando recebeu a mesma entrada.
- Dez sínteses locais com processamento concluíram em 0,48 a 1,10 s, com mediana de 0,64 s.
- A cópia do executável e das dependências abriu em outra pasta e reproduziu a saudação. A fila reproduziu duas falas em ordem após captura simulada.
- A cópia local do banco passou na verificação de integridade. A entrega pública usa um banco criado do zero.
- A validação da versão 1.0.4 não incluiu um microfone físico nem outro computador. O executável local foi aprovado em teste pelo responsável pelo projeto.

## Validação das melhorias da versão 1.0.3

- Uma amostra sintética transcrita pelo Google em português brasileiro mediu 2,90 s de captura (incluindo a fala e o silêncio final), 1,21 s de transcrição, 0,66 ms de ativação e 0,75 ms de resposta local. Em teste separado, o Ollama levou 21,4 s para responder e registrar uma consulta no SQLite temporário. Os tempos são amostras deste ambiente.
- Blocos PCM confirmaram o encerramento após 750 ms de silêncio e preservaram uma pausa interna de 720 ms em uma frase com mais de sete segundos. O microfone real manteve a mesma abertura por aproximadamente nove segundos. O áudio físico não foi enviado à rede.
- Em teste da interface com transcrição e IA simuladas, a captura ficou aberta enquanto outro trecho era transcrito e durante uma resposta da IA. Um comando ficou em espera e foi executado depois. A janela de conversa renovou por aproximadamente 30 segundos e aceitou uma frase iniciada antes do vencimento, mesmo com transcrição posterior.
- A interface passou no teste de fechamento da captura antes da síntese, retardo de 400 ms na reativação e reutilização da calibração. A pessoa usuária aprovou as melhorias após seus testes pessoais. Os valores de latência acima vêm dos ensaios instrumentados descritos, sem medições adicionais no teste pessoal.

## Ajuste local do microfone após a versão 1.0.2

- A entrada padrão foi identificada como `Microphone (High Definition Aud · MME` (índice 1). Essa entrada e `Microphone (High Definition Audio Device) · Windows WASAPI` (índice 12) abriram, calibraram, atualizaram o medidor e encerraram após cancelamento. Nenhum áudio do microfone foi enviado ao Google durante esses testes.
- Blocos PCM sintéticos validaram a adaptação ao ruído, uma frase com mais de sete segundos e uma pausa interna de 750 ms. A frase continuou após a pausa e encerrou depois do silêncio final.
- Em um teste separado, o Google reconheceu a frase sintética “Átrios, que horas são?” como “atriz que horas são”. O parser foi verificado com essa saída, com outras grafias e com frases comuns que não devem ativar o assistente.
- Ensaios simulados da interface verificaram a seleção persistida no SQLite de teste, o teste sem execução de comandos, a prévia antes do encaminhamento, o tratamento de indisponibilidade do Google e a pausa durante e após a síntese.

A precisão com a fala da pessoa usuária e a melhor entrada para o uso diário ainda dependem de teste pessoal.

## Validação final da versão 1.0.2

| Verificação | Resultado observado |
| --- | --- |
| Personalidade | Saudação por faixa horária, tratamento padrão e personalizado e resposta à ativação foram verificados. O Ollama real reconheceu a identidade do ÁTRIOS em uma resposta |
| Voz neural | O Edge TTS gerou áudio real com `pt-BR-AntonioNeural`, ritmo −8%, tom −15 Hz e volume nominal de 100%. O Windows reproduziu o MP3 |
| Voz offline | Uma falha simulada no Edge acionou a reprodução pelo SAPI real |
| Reconhecimento | A captura real do microfone foi validada com transcrição simulada. Em um teste separado, o Google reconheceu “Que horas são” a partir de áudio sintético em português |
| Data e hora | Cinco perguntas, com e sem acentos, retornaram valores compatíveis com o relógio do Windows sem consultar o Ollama |
| Memória | Um banco temporário no esquema legado preservou conversa, tarefa e preferências após a inclusão dos novos ajustes. `PRAGMA integrity_check` retornou `ok` |
| Windows | O comando da Calculadora foi acionado e seu processo observado. A tentativa de abrir um executável fora da lista foi rejeitada. Os demais aplicativos não foram abertos individualmente nesta rodada |
| Inicialização e encerramento | O executável empacotado abriu e encerrou com código 0. O pacote inclui Edge TTS, seus certificados HTTPS e os recursos essenciais de áudio |

A captura de uma fala humana e sua transcrição pelo Google em uma única sessão, assim como a execução em outro computador Windows, ainda não foram validadas.

## Compilação 1.0.1 com personalidade e voz neural

- A voz `pt-BR-AntonioNeural` sintetizou uma frase fictícia com ritmo −8%, tom −15 Hz e volume nominal de 100%. O Windows reproduziu o MP3. O catálogo consultado retornou Antonio como voz masculina em português brasileiro.
- Uma falha simulada do Edge acionou o SAPI real. A despedida pelo SAPI e o encerramento da thread passaram. Uma transferência neural pendente simulada também foi cancelada na saída.
- O painel salvou tratamentos personalizados e preservou as preferências e registros em banco temporário. Foram verificadas saudação por horário, ativação por transcrição simulada, consulta local ao relógio e alertas sustentados sem repetição.
- A verificação de automações testou lançamento e observação de processo simulados. A integração com Ollama foi testada com uma requisição inspecionada e com uma resposta do serviço local real.
- O novo executável incluiu Edge TTS e certificados HTTPS e passou no teste automatizado de abertura e encerramento. A voz online foi exercitada a partir do código-fonte.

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
