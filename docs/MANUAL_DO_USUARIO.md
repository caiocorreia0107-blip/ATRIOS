# Manual do usuário

## Instalar e abrir

**Entrega 1.0.4.** Extraia o ZIP acadêmico para uma pasta gravável, execute `INSTALAR_ATRIOS.bat` e siga a [instalação separada do Cadu](INSTALACAO_VOZ_PRIME.md). Depois execute `INICIAR_ATRIOS.bat`. Para reutilizar dados de outra versão, siga o [procedimento de atualização](../README.md#atualizar-sem-perder-os-dados).

**Código-fonte.** Com Python 3.14 instalado, execute `INSTALAR_ATRIOS.bat` e depois `INICIAR_ATRIOS.bat`.

Para usar a IA, instale e abra o Ollama. No terminal, execute `ollama pull llama3.2:3b`. Confira o indicador do Ollama no painel do ÁTRIOS. Os comandos locais continuam disponíveis enquanto o modelo é preparado.

## Digitar ou falar

No chat, digite a mensagem e pressione **Enter** ou clique em **Enviar**. Para falar, ative **Microfone** e diga **“Átrios, que horas são?”**. Também é possível dizer apenas **“Átrios”**, aguardar a confirmação e então falar o comando. O áudio capturado enquanto o microfone está ativo é enviado ao serviço Google para transcrição.

Se o reconhecimento estiver impreciso, abra **Configurações → Entrada de áudio**. O nome da entrada inclui a interface do Windows, como MME ou WASAPI. Selecione a entrada desejada, clique em **Testar microfone** e aguarde o indicador **Aguardando fala** antes de falar. Se a barra se mover, mas a frase estiver incorreta, compare o teste em outra entrada. Salve a seleção que funcionou melhor. Se uma entrada recém-conectada não aparecer, reabra o aplicativo.

O teste mostra a transcrição sem executar comandos. Na escuta normal, a última frase reconhecida aparece acima do chat. Se o Google ficar indisponível, o ÁTRIOS mostra o aviso e aguarda antes de tentar novamente. Os comandos escritos continuam disponíveis.

### Conversa contínua

Depois da resposta a uma interação por voz, aguarde **Escutando · conversa contínua**. Faça a próxima pergunta em até 30 segundos sem repetir “Átrios”. Quando o indicador voltar a **Escutando · diga Átrios**, use a palavra de ativação novamente. Em **Falando**, o microfone fica fechado até 400 ms após o fim da voz.

O áudio continua sendo capturado durante a transcrição e o processamento. Um comando já reconhecido pode aguardar a resposta anterior. Use o indicador como referência para ditar novos comandos. O silêncio final é de 750 ms, com limite de 25 segundos por frase. Passe o mouse sobre a prévia do reconhecimento para ver os tempos de captura, transcrição, ativação e obtenção da resposta. O tempo de resposta exclui a síntese de voz.

| Texto no chat | Exemplo por voz | Resultado |
| --- | --- | --- |
| `Que horas são?` | “Átrios, que horas são?” | Informa a hora do sistema |
| `Quantas horas sao?` | “Átrios, quantas horas são?” | Informa a hora do Windows, inclusive com a pergunta sem acentos |
| `Qual a data de hoje?` | “Átrios, que dia é hoje?” | Informa a data e o dia da semana do Windows |
| `Abra a calculadora` | “Átrios, abra a calculadora” | Abre o aplicativo autorizado |
| `Abra Downloads` | “Átrios, abra Downloads” | Abre a pasta da conta do Windows |
| `Qual é o nível de bateria?` | “Átrios, qual é o nível de bateria?” | Informa a bateria, se disponível |
| `Como está o desempenho?` | “Átrios, como está o desempenho?” | Consulta CPU e memória e sinaliza uso elevado |
| `Meu nome é Ana` | “Átrios, meu nome é Ana” | Registra o nome para saudações |
| `Prefiro chá` | “Átrios, prefiro chá” | Registra uma preferência |
| `Lembre que a matrícula vence em abril` | “Átrios, lembre que a matrícula vence em abril” | Registra uma informação importante |
| `Anote: revisar slides` | “Átrios, anote revisar slides” | Cria uma anotação |
| `Adicione uma tarefa: revisar slides` | “Átrios, adicione uma tarefa revisar slides” | Cadastra uma tarefa local |
| `Lembrete em 10 minutos: fazer uma pausa` | “Átrios, lembre me em 10 minutos de fazer uma pausa” | Agenda um aviso local |
| `Explique em uma frase o que é SQLite` | “Átrios, explique em uma frase o que é SQLite” | Envia uma pergunta ao Ollama |

Outros comandos úteis incluem `Mostre minhas anotações`, `Liste minhas preferências`, `Informações importantes`, `Minhas tarefas`, `Conclua a tarefa 4` e `Meus lembretes`. Use o número mostrado no chat para concluir a tarefa correta. Para agendar por data e hora, use `Lembrete DD/MM/AAAA HH:MM: texto`.

## Histórico e configurações

- **Configurações** ajusta nome, forma de tratamento, ativação da voz, volume e velocidade da voz de fallback. Prime V2 sintetiza a fala localmente. A velocidade SAPI se aplica à alternativa do Windows, usada automaticamente quando o Piper ou o processamento não estão disponíveis. O microfone continua disponível com respostas faladas desligadas.
- **Histórico** mostra até cem interações com o Ollama. **Limpar histórico** pede confirmação e preserva o perfil e os registros pessoais.
- **Sobre** identifica a versão e as tecnologias.
- Lembretes aparecem no chat com o aplicativo aberto. Se vencerem enquanto o ÁTRIOS estiver fechado, aparecem na próxima abertura.
- **Câmera: OFF** indica que o reconhecimento facial está desativado.

## Solução de problemas

| Situação | Ação |
| --- | --- |
| Ollama offline | Abra o Ollama ou inicie `ollama serve` se o serviço estiver parado |
| Modelo ausente | Execute `ollama pull llama3.2:3b` |
| Microfone indisponível | Verifique dispositivo padrão, permissões de microfone e internet |
| Sem fala | Confira as configurações do ÁTRIOS, a saída de áudio e as vozes do Windows |
| Aplicativo do Windows não encontrado | Verifique a instalação e o registro do aplicativo no Windows |
| Falha de inicialização | Consulte `%LOCALAPPDATA%\Atrios\diagnostico-nativo.log` e confirme que a extração foi completa |
