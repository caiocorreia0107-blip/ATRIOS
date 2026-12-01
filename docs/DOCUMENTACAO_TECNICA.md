# Documentação técnica do ÁTRIOS 1.0.4

O ÁTRIOS é um assistente pessoal de desktop para Windows. Recebe texto e áudio, atende operações locais por regras explícitas e encaminha perguntas abertas a um modelo de linguagem executado no computador.

## Tecnologias e componentes

| Componente | Implementação |
| --- | --- |
| Aplicação e interface | Python 3.14, PySide6, janela, sinais e timers do Qt |
| Inteligência artificial | Ollama em `localhost:11434` com `llama3.2:3b` |
| Persistência | SQLite pela biblioteca padrão do Python |
| Entrada de voz | PortAudio via sounddevice e transcrição em `pt-BR` pelo serviço Google via SpeechRecognition |
| Resposta falada | Piper com Cadu, FFmpeg com Rubber Band e reprodução WAV mono de 22.050 Hz via MCI. Alternativa local com pyttsx3, SAPI e comtypes |
| Monitoramento | psutil, APIs do Python e Registro do Windows |
| Distribuição | PyInstaller em modo pasta e atalhos `.bat` para o código-fonte |

## Processamento

1. O texto vem do chat ou da transcrição. Com o microfone ativo, a palavra “Átrios” pode preceder o comando ou habilitar a próxima fala reconhecida.
2. O roteamento intercepta perguntas diretas sobre a hora e a data atuais, com ou sem acentos, e consulta `datetime.now()` no Windows. A resposta vai para o chat e para a síntese quando habilitada. Depois, o roteamento verifica as outras regras de assistente pessoal e Windows.
3. Perguntas abertas seguem para `/api/chat`. A requisição contém instruções em português brasileiro, data e hora locais no envio com deslocamento UTC, até dez interações recentes e a mensagem atual. O prompt instrui o modelo a usar somente a referência temporal fornecida. A geração usa temperatura `0.3`, limite `num_predict` de `160` e resposta sem streaming.
4. A resposta válida é registrada no SQLite quando a gravação está disponível. O chat apresenta Markdown com o parser do Qt e bloqueia o carregamento de recursos externos. A síntese recebe uma versão em texto se estiver habilitada.
5. A consulta a `/api/tags` distingue Ollama disponível, serviço indisponível e modelo ausente.

O prompt pede respostas naturais e concisas, humor discreto quando apropriado, sugestões úteis e transparência sobre o que não foi verificado. O vocativo é configurável e começa como “senhor”. A saudação usa a hora local do Windows.

O painel amostra CPU e RAM a cada segundo. Um valor igual ou superior a 90% por 30 segundos gera aviso no chat. Um episódio contínuo gera um aviso por métrica, e novos avisos da mesma métrica têm intervalo mínimo de cinco minutos.

A thread de voz carrega o modelo Piper uma vez. A cadeia Prime V2 aplica −3 semitons e velocidade de 95% com formantes preservados, equalização, modulação, compressão e limitação. O áudio chega ao MCI somente após a captura liberar a fila. O [modelo vocal é instalado separadamente](INSTALACAO_VOZ_PRIME.md).

## Persistência

| Tabela | Campos | Finalidade |
| --- | --- | --- |
| `conversas` | `id`, `pergunta`, `resposta`, `criado_em` | Interações com o modelo |
| `configuracoes` | `chave`, `valor` | Nome e configurações de voz, como ativação, volume e velocidade |
| `registros_pessoais` | `id`, `tipo`, `texto`, `prazo`, `concluido` | Preferências, informações importantes, anotações, tarefas e lembretes |

Nos lembretes, `prazo` guarda o instante Unix do agendamento, em segundos, e `concluido` indica que o aviso já foi processado. A janela verifica vencimentos na abertura e a cada 15 segundos. A migração acrescenta `criado_em` aos bancos antigos e preserva as linhas anteriores, que ficam sem data conhecida. As novas interações recebem horário Unix em segundos. A limpeza confirmada afeta apenas `conversas` e a tela do chat.

## Segurança e diagnóstico

- O controle do Windows usa destinos permitidos definidos no código. O texto gerado pelo modelo vai para o chat e, conforme configuração, para voz.
- Pesquisas enviam o termo ao Google após confirmação. A transcrição envia áudio capturado enquanto o microfone está ativo. As perguntas ao Ollama seguem para o serviço local.
- Piper e FFmpeg processam a resposta localmente. Os WAVs temporários são removidos ao fim da reprodução ou cancelamento. Quando o modelo ou o processamento falha, SAPI usa a voz instalada no Windows. A transcrição do microfone continua dependendo do Google.
- `atrios.db` deve permanecer fora da publicação. O arquivo fica na raiz do código-fonte ou ao lado de `ATRIOS.exe`.
- O `faulthandler` registra falhas nativas em `%LOCALAPPDATA%\Atrios\diagnostico-nativo.log` quando esse local está disponível.
- O reconhecimento facial tem configuração desativada e um contrato que recebe imagem RGB. A versão entregue não captura imagens e não foi validada com webcam.
