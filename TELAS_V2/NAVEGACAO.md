# Pesquisador (i18) — navegação entre as telas V2

*Desenho do Claude, 16/11/2026. Protótipo de programa do Windows (moldura `_MOLDURA_WINDOWS`), 12 telas de 1440x900.*
*Exemplo usado nas telas: uma pesquisa real feita em 16/11/2026 sobre a impressora Bambu Lab A1 mini (links e trechos reais; tempos, contagens e pesos são de protótipo). Os candidatos de vídeo da tela 07 são de demonstração e estão marcados assim na própria tela.*

## Partes fixas (aparecem em todas as telas)

| Parte | Botão | Destino |
|---|---|---|
| Fita de cima | Início · Nova pesquisa · Andamento · Textos · Documento · Fotos · Foto → Vídeo · Downloads · Relatório · Grafo | telas 01 a 10 |
| Fita de cima (direita) | Configurações · Instrução | telas 11 e 12 |
| Barra lateral | Alvo · Sentido · Profund. | tela 02 (Nova pesquisa) |
| Barra lateral | Fontes | tela 11 (Configurações) |
| Barra lateral | Limites · Vírus | tela 08 (Downloads e quarentena) |
| Barra lateral | Duplic. | tela 04 (Textos) |
| Barra lateral | Licença | tela 05 (Documento) |
| Barra de status | — | só mostra: buscador, Defender, disco, grafo, processador |

## Tela por tela

| Tela | Botão / área | Destino ou ação |
|---|---|---|
| **01 Início** (`tela_01_inicio.html`) | Pesquisar | 03 Andamento (inicia com o botão pronto escolhido) |
| | Personalizar… | 02 Nova pesquisa |
| | Pesquisar por foto… / "Eu tenho: Foto" / "Quero achar: Fotos" | 06 Fotos |
| | "Eu tenho: Vídeo" / "Quero achar: Vídeos" | 07 Foto → Vídeo |
| | Rápida / Normal / Funda | ação: escolhe o tamanho (Funda pede confirmação) |
| | Ligar agora (SearXNG) | ação: liga o buscador local em 127.0.0.1 |
| | Pesquisa recente "completa" | 09 Relatório daquela pesquisa |
| | Pesquisa recente "incompleta" → Retomar | 03 Andamento, continuando a fila gravada |
| | Pesquisa "esperando você" → Ver lista | 08 Downloads |
| | Pedidos de outros programas (VA 20, CMP 19) | ação: entram na fila de pesquisas |
| **02 Nova pesquisa** | Iniciar pesquisa | 03 Andamento |
| | Salvar como botão pronto | ação: cria um botão novo ao lado de Rápida/Normal/Funda |
| | Voltar | 01 Início |
| | marcar/desmarcar fontes | ação: liga ou desliga cada fonte (Google/Bing ficam desligados) |
| **03 Andamento** | Pausar (grava a fila) | ação: para e grava; "Retomar" volta aqui pela tela 01 |
| | Ver achados parciais | 04 Textos |
| | Parar e gerar relatório | 09 Relatório |
| **04 Textos** | Certo / Errado / Não é duplicado (em cada bloco) | ação: grava marca no grafo (tela 10) |
| | filtros Todos / Confirmados / Vencendo / Duas leituras / Fora do alvo | ação: filtra a lista |
| | Montar documento | 05 Documento |
| | Relatório | 09 Relatório |
| **05 Documento** | Ficha de produto / Comparativo / Linha do tempo | ação: troca o modelo do documento |
| | .md / .docx / .pdf | ação: exporta o documento |
| | Enviar para Escriba (23) ou Marketing (20) | ação: publica no registro de achados |
| | Voltar aos textos | 04 Textos |
| | Relatório | 09 Relatório |
| **06 Fotos** | Fotos parecidas / Onde esta foto aparece | ação: troca o tipo de resultado |
| | Vídeo com esta cena / Procurar vídeo com esta cena | 07 Foto → Vídeo |
| | Trocar foto | ação: abre a janela do Windows para escolher outra foto |
| | Ver no grafo | 10 Grafo |
| **07 Foto → Vídeo** | Certo: é esse e esse segundo / Errado / Parecido, não é | ação: grava marca no grafo |
| | Abrir no segundo | ação: abre o link do vídeo no navegador do doug, no segundo provável |
| | Entregar ao Baixador V6 | 08 Downloads (só fontes que permitem baixar) |
| | Voltar à foto | 06 Fotos |
| **08 Downloads** | caixas de marcar (item por item) | ação: marca o que pode baixar; não existe "aprovar tudo" |
| | Baixar os marcados | ação: o Baixador V6 baixa para a quarentena |
| | Deixar para amanhã de manhã | ação: manda para a Fila da manhã |
| | Ver lista (limpeza) | ação: mostra o que pode ser limpo; nada apaga sem confirmar |
| | Voltar ao foto → vídeo | 07 Foto → Vídeo |
| **09 Relatório** | Abrir documento | 05 Documento |
| | Ver os 14 blocos de texto | 04 Textos |
| | O que o grafo aprendeu | 10 Grafo |
| | Repetir em modo Funda | 02 Nova pesquisa |
| | Exportar relatório (.md) | ação: salva o relatório |
| **10 Grafo** | Relatório | 09 Relatório |
| | Bancada de testes | 11 Configurações (painel Bancada) |
| **11 Configurações** | Salvar / Restaurar padrão | ação |
| | Testar buscadores agora | ação: consulta cada fonte e mostra respondeu/bloqueou/erro |
| | Rodar bancada | ação: roda os testes do acervo congelado |
| | Voltar ao início | 01 Início |
| **12 Instrução** | Sair do modo instrução | 01 Início |
| | Próxima dica | ação: mostra o próximo balão (14 no total) |

## Caminhos principais

1. **Texto → documento:** 01 → (Pesquisar) 03 → (Parar e gerar relatório) 09 → (Abrir documento) 05, ou 03 → (Ver achados parciais) 04 → (Montar documento) 05.
2. **Foto → fotos parecidas:** 01 → (Pesquisar por foto) 06.
3. **Foto → vídeo e o segundo:** 01 → 06 → (Procurar vídeo com esta cena) 07 → (Entregar ao Baixador V6) 08 → volta a 07 com o trecho verificado.
4. **Retomar depois de queda:** 01 → (Retomar de onde parou) 03.
5. **Ensinar o programa:** 04 ou 07 → Certo/Errado → 10 mostra o que mudou.
