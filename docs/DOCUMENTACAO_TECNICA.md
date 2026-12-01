# Documentação técnica do ÁTRIOS 1.0

O ÁTRIOS é um assistente pessoal de desktop para Windows. Recebe texto e áudio, atende operações locais por regras explícitas e encaminha perguntas abertas a um modelo de linguagem executado no computador.

## Tecnologias e componentes

| Componente | Implementação |
| --- | --- |
| Aplicação e interface | Python 3.14, PySide6, janela, sinais e timers do Qt |
| Inteligência artificial | Ollama em `localhost:11434` com `llama3.2:3b` |
| Persistência | SQLite pela biblioteca padrão do Python |
| Entrada de voz | PortAudio via sounddevice e transcrição em `pt-BR` pelo serviço Google via SpeechRecognition |
| Resposta falada | pyttsx3, SAPI do Windows e comtypes |
| Monitoramento | psutil, APIs do Python e Registro do Windows |
| Distribuição | PyInstaller em modo pasta e atalhos `.bat` para o código-fonte |

## Processamento

1. O texto vem do chat ou da transcrição. Com o microfone ativo, a palavra “Átrios” pode preceder o comando ou habilitar a próxima fala reconhecida.
2. O roteamento tenta primeiro as regras de assistente pessoal e Windows. Itens como “Abra a calculadora”, “Liste minhas tarefas” e “Que horas são?” são tratados localmente.
3. Perguntas abertas, como “Explique em uma frase o que é SQLite”, seguem para `/api/chat`. A requisição contém instruções de personalidade em português brasileiro, até dez interações recentes em ordem cronológica e a mensagem atual. A geração usa temperatura `0.3`, limite `num_predict` de `160` e resposta sem streaming.
4. A resposta válida é registrada no SQLite quando a gravação está disponível. O chat apresenta Markdown com o parser do Qt e bloqueia o carregamento de recursos externos. A síntese recebe uma versão em texto se estiver habilitada.
5. A consulta a `/api/tags` distingue Ollama disponível, serviço indisponível e modelo ausente.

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
- `atrios.db` deve permanecer fora da publicação. O arquivo fica na raiz do código-fonte ou ao lado de `ATRIOS.exe`.
- O `faulthandler` registra falhas nativas em `%LOCALAPPDATA%\Atrios\diagnostico-nativo.log` quando esse local está disponível.
- O reconhecimento facial tem configuração desativada e um contrato que recebe imagem RGB. A versão entregue não captura imagens e não foi validada com webcam.
