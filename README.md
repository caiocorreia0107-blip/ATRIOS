# ÁTRIOS 1.0.1

O ÁTRIOS é um assistente pessoal acadêmico para Windows. Combina comandos locais, organização pessoal e conversas com IA em uma interface PySide6 que aceita texto e voz. Comandos autorizados, tarefas e lembretes funcionam sem o Ollama. Perguntas abertas usam o modelo local `llama3.2:3b`.

## Documentação

| Documento | Conteúdo |
| --- | --- |
| [Manual do usuário](docs/MANUAL_DO_USUARIO.md) | Instalação, operação e exemplos de voz e texto |
| [Documentação técnica](docs/DOCUMENTACAO_TECNICA.md) | Processamento, SQLite, IA e dados |
| [Arquitetura do sistema](docs/ARQUITETURA_DO_SISTEMA.md) | Fluxo, módulos e threads |
| [Requisitos do sistema](docs/REQUISITOS_DO_SISTEMA.md) | Ambiente, áudio, armazenamento e dependências |
| [Relatório de testes](docs/RELATORIO_DE_TESTES.md) | Resultados observados e lacunas de validação |
| [Roteiro de apresentação](docs/ROTEIRO_DE_APRESENTACAO.md) | Sequência sugerida para a demonstração acadêmica |

## Tecnologias e arquitetura

A aplicação usa Python 3.14, PySide6 e SQLite. O monitoramento usa psutil. O sounddevice captura o áudio, o SpeechRecognition envia o áudio ao serviço Google para transcrição e o pyttsx3 fala por meio do SAPI do Windows. O PyInstaller gera a distribuição em pasta.

A interface encaminha os comandos conhecidos aos módulos locais e envia perguntas abertas à API do Ollama. O SQLite separa o histórico de IA das configurações e dos registros pessoais. Workers de áudio e IA entregam resultados à thread principal, que atualiza a interface. O reconhecimento facial tem um contrato preparado e permanece desativado, sem testes com webcam.

## Executar no Windows

Para usar a distribuição, extraia `ATRIOS-1.0.1-Windows.zip` e abra `ATRIOS\ATRIOS.exe` em uma pasta com permissão de escrita, mantendo a pasta `_internal`. Para trabalhar com o código-fonte, use `ATRIOS-1.0.1-Codigo-Fonte.zip`, que contém a documentação e os scripts de instalação.

Instale o Python 3.14 com o inicializador `py` e o [Ollama para Windows](https://ollama.com/download/windows). Dê dois cliques em `INSTALAR_ATRIOS.bat` para preparar o ambiente e baixar o modelo. Depois, abra pelo `INICIAR_ATRIOS.bat`.

O atalho verifica o ambiente virtual e a disponibilidade do Ollama e do modelo. Com o Ollama indisponível, o ÁTRIOS abre com as funções locais disponíveis. Use `INICIAR_ATRIOS.bat --verificar` para fazer apenas as verificações, sem abrir a janela.

Para instalar e iniciar pelo PowerShell, na pasta do projeto, execute:

```powershell
py -3.14 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull llama3.2:3b
.\venv\Scripts\python.exe main.py
```

Se já tiver o ambiente `venv`, reaproveite-o. O Ollama precisa estar em execução em `localhost:11434`. Abra o aplicativo Ollama ou use `ollama serve` em outro terminal se o serviço estiver parado.

## Usar

- Digite uma pergunta e pressione **Enter** ou clique em **Enviar**. Perguntas como “Quantas horas são?”, “Qual a data de hoje?” e “Que dia é hoje?” consultam diretamente o relógio do Windows. Funcionam sem o Ollama.
- Clique em **Microfone** e diga **“Átrios, que horas são?”**. Também é possível dizer apenas **“Átrios”** e aguardar a confirmação antes de falar.
- Os indicadores mostram quando o microfone está escutando, quando o ÁTRIOS está processando uma pergunta ou falando e se o Ollama está disponível. O estado **Modelo ausente** indica que o serviço responde, mas ainda precisa do `llama3.2:3b`.
- O painel mostra data, hora, CPU, RAM e armazenamento. O núcleo geométrico reage à espera, à escuta, ao processamento e à fala. Em janelas estreitas, o painel e o chat se empilham.
- O chat marca a hora das mensagens e formata o Markdown do Ollama, incluindo listas, negrito e código. Os novos registros do histórico incluem data e hora. Registros de versões anteriores aparecem com o conteúdo original.
- A síntese de voz usa as vozes instaladas no Windows. A transcrição usa o serviço Google por meio do SpeechRecognition e envia o áudio capturado enquanto o microfone está ativo. Ela precisa de internet.
- O Ollama gera respostas localmente em português brasileiro. As conversas com o modelo são gravadas em `atrios.db`, na pasta do projeto. As dez interações mais recentes fornecem contexto às novas perguntas. **Limpar histórico** apaga as mensagens da tela e os registros do banco após confirmação.
- **Histórico** abre as últimas 100 interações com o Ollama, inclusive de sessões anteriores. **Configurações** salva nome, volume, velocidade e ativação das respostas faladas. Desligar a fala mantém as respostas escritas e a opção de usar o microfone. **Sobre** mostra a versão e as tecnologias do projeto.

## Assistente pessoal

| Exemplo | Resultado |
| --- | --- |
| Meu nome é Ana / Me chamo Ana | Cadastra o nome e personaliza a saudação |
| Prefiro respostas curtas / Liste minhas preferências | Guarda ou consulta preferências |
| Lembre que o cadastro vence todo mês / Informações importantes | Guarda ou consulta informações importantes |
| Anote: revisar a apresentação / Mostre minhas anotações | Cria ou consulta anotações |
| Adicione uma tarefa: revisar o relatório / Minhas tarefas | Cadastra ou consulta tarefas com estado e número |
| Conclua a tarefa 4 | Marca a tarefa de número 4 como concluída |
| Lembrete em 10 minutos: fazer uma pausa / Meus lembretes | Agenda ou consulta lembretes |
| Lembrete DD/MM/AAAA HH:MM: texto | Agenda para uma data e hora no fuso do Windows |

Perfil, preferências, informações, anotações, tarefas e lembretes ficam em tabelas próprias do SQLite. Os comandos pessoais são processados localmente e a limpeza do histórico preserva esses dados. Os lembretes aparecem no chat, sinalizam a janela e usam a voz quando ela está ativa. O ÁTRIOS verifica os horários a cada 15 segundos enquanto está aberto. Lembretes vencidos durante o fechamento aparecem na próxima abertura.

## Comandos do Windows

| Diga ou digite | Resultado |
| --- | --- |
| Abra a calculadora | Abre a Calculadora |
| Abra o bloco de notas | Abre o Bloco de Notas |
| Abra o navegador padrão | Abre a página inicial do Google no navegador padrão |
| Abra o explorador de arquivos | Abre o Explorador de Arquivos |
| Abra as configurações do Windows | Abre as Configurações do Windows |
| Abra o Word, Excel, PowerPoint ou Visual Studio Code | Abre o aplicativo solicitado se estiver registrado ou instalado em um diretório usual do Windows |
| Abra Documentos, Downloads ou Área de Trabalho | Abre a pasta correspondente da conta do Windows |
| Pesquise na internet por cursos de Python | Pede confirmação antes de abrir os resultados no Google |
| Nome do computador, sistema operacional, CPU, memória RAM ou espaço em disco | Consulta o dado solicitado. O espaço em disco refere-se à unidade da pasta do usuário |
| Qual é o nível de bateria? | Informa a porcentagem e a alimentação quando há bateria disponível |
| Informações do sistema | Mostra todos os dados acima |

O aplicativo reconhece os comandos localmente e só abre os destinos cadastrados. A pesquisa envia o texto como parâmetro de uma URL fixa. As respostas do modelo aparecem no chat e podem ser lidas em voz alta.

Instalações portáteis ou em diretórios personalizados dependem de registro no Windows para serem localizadas. Notificações com o aplicativo fechado e interpretação de datas livres, como “na próxima terça”, ficam para uma etapa futura.

A transcrição do Google ao vivo e a execução em outro computador Windows ainda não foram validadas. A síntese de voz e a captura foram testadas com os dispositivos reais da máquina de desenvolvimento. O modelo e o Ollama precisam estar disponíveis separadamente nos dois formatos de entrega.

## Gerar a distribuição para Windows

Com as dependências do aplicativo já instaladas, execute:

```powershell
.\venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\venv\Scripts\python.exe -m PyInstaller ATRIOS.spec
```

Distribua a pasta inteira `dist\ATRIOS`, incluindo `_internal`, e abra `ATRIOS.exe` em uma pasta com permissão de escrita. O Ollama e o modelo `llama3.2:3b` são instalados separadamente. A [documentação oficial do PyInstaller](https://pyinstaller.org/en/stable/spec-files.html) descreve o empacotamento em pasta usado pelo projeto.

O executável guarda `atrios.db` ao lado de `ATRIOS.exe`. Para continuar usando os dados da versão em código-fonte, feche as duas versões e copie o banco existente para a pasta da distribuição. Faça uma cópia de segurança do banco antes de atualizar ou substituir a pasta distribuída.

Para verificar a inicialização do pacote, execute `Start-Process .\dist\ATRIOS\ATRIOS.exe -ArgumentList "--verificar-inicializacao" -Wait -PassThru` no PowerShell. O ÁTRIOS abre e fecha sozinho. O código de saída é `0` quando a inicialização e o encerramento são concluídos.

## Diagnosticar falhas

O ÁTRIOS habilita o `faulthandler` e grava falhas nativas em `%LOCALAPPDATA%\Atrios\diagnostico-nativo.log`. Se houver aviso do áudio, verifique o microfone e as vozes instaladas no Windows. A transcrição depende de conexão com o Google.

## Estrutura

- `main.py` inicia a aplicação PySide6. `interface/` contém a janela e a animação.
- `core/` contém a integração com Ollama e a memória SQLite.
- `services/` reúne os comandos do Windows, o monitoramento, o áudio e o contrato para reconhecimento facial.
- `services/face_recognition.py` define a configuração facial desativada e um contrato que recebe uma imagem RGB. A aplicação não captura imagens e não requer bibliotecas de visão computacional.
- `assets/` contém o ícone geométrico em PNG e ICO. `ATRIOS.spec` define os arquivos da distribuição.
- `docs/` contém o manual e a documentação acadêmica.

## Preparar a publicação no GitHub

Crie um repositório vazio no GitHub e substitua `USUARIO` e `REPOSITORIO` pela identificação do repositório. Prepare o primeiro commit a partir da raiz do projeto.

```powershell
git init -b main
git add -- .gitignore .vscode/settings.json README.md requirements.txt main.py ATRIOS.spec INICIAR_ATRIOS.bat INSTALAR_ATRIOS.bat assets core interface services docs
git diff --cached --name-only
git commit -m "Entrega acadêmica do ÁTRIOS 1.0"
git remote add origin https://github.com/USUARIO/REPOSITORIO.git
```

Confira os arquivos listados antes de confirmar o commit. O `.gitignore` exclui o ambiente virtual, os bancos, as configurações locais e as saídas de build. Na hora de publicar, execute `git push -u origin main`. Os ZIPs podem ser anexados separadamente a uma release.
