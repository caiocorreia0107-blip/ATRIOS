# Roteiro de apresentação

Sugestão de duração de 5 a 7 minutos.

| Tempo aproximado | Demonstração | Ponto a explicar |
| --- | --- | --- |
| 0:00–0:45 | Abra o ÁTRIOS e mostre o painel | Objetivo do assistente e interface PySide6 |
| 0:45–1:40 | Digite “Que horas são?” e “Abra a calculadora” | O roteamento local trata operações conhecidas e usa uma lista de destinos autorizados |
| 1:40–2:40 | Cadastre um nome fictício, faça uma anotação e liste as anotações | Perfil e dados pessoais persistem no SQLite em tabelas próprias |
| 2:40–3:50 | Pergunte “Explique SQLite em uma frase” e abra o histórico | Ollama local, Markdown, horários e contexto das conversas |
| 3:50–4:45 | Mostre as configurações de voz. Se o ambiente estiver preparado, diga “Átrios, que horas são?” | Transcrição pelo Google, síntese SAPI e estados da animação |
| 4:45–6:00 | Apresente a estrutura do projeto e os dois ZIPs | Distribuição, dependência externa do modelo, privacidade e limites da validação |

## Preparação da demonstração

- Extraia o pacote em uma pasta separada e use dados fictícios.
- Inicie o Ollama e confirme que o painel indica disponibilidade do modelo.
- Prepare os mesmos exemplos em texto para o caso de o microfone ou o serviço de transcrição não responder durante a apresentação.

No encerramento, mostre o indicador de câmera desativada e explique que a entrega contém apenas o contrato para uma implementação futura. Use o [relatório de testes](RELATORIO_DE_TESTES.md) para distinguir os testes reais de áudio e Ollama da transcrição e abertura de aplicativos simuladas.
