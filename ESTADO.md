# Pesquisador

## Contexto e histórico (22/11/2026)

*Escrito pelo Claude em 22/11/2026 (pedido do doug: cada trabalho na pasta do seu projeto, com contexto e histórico nela). Infraestrutura minha, não aprendizado do Nerael.*

- **Item da lista de domingo:** 18
- **Estado em 22/11:** desenho V2 + 12 telas de protótipo + camada de rede V3 testada; sem programa que busque.
- **Programa:** `E:\PROJETOS\Pesquisador`
- **Trabalhos do executor ligados a este projeto:** nenhum
- **Relatórios:** `C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso` (pastas com a data e o nome do projeto).

### Histórico (mais novo em cima)
- 22/11 noite: esclarecimento do doug (não é usar o Tor de fora; é ter programa próprio que alcança .onion). Rede Tor do zero não é viável; passou a EMBUTIR o cliente (`V3_AMPLIACAO\tor_embutido.py`, porta 9250; tor.exe real ainda NÃO está na pasta, decisão do doug). Rotas (direta, Tor, proxies do doug, alternativas só se a rede falhar; nunca troca de saída para driblar bloqueio) e motor em profundidade (`motor_pesquisa.py`). Testes locais: 46 + 18 + 21 = 85, todos passaram. Ao vivo: Internet Archive e GitHub responderam; Wikipédia/Commons/Openverse bloqueadas pelo robots.txt (decisão do doug: `robots_dispensado`). Falta: tela, SearXNG, tor.exe real, teste com Tor/.onion reais.
- 22/11 tarde: ampliação V3 (internet aberta, .onion pelo Tor, rede local autorizada). Camada `V3_AMPLIACAO\camada_busca.py` com 47 de 47 testes; grafo `E:\PROJETOS\_COMUM\NERAEL_GEP\pesquisador.gep.sqlite` criado (19 nós); texto em `V3_AMPLIACAO\AMPLIACAO_V3.md`. O programa que busca AINDA NÃO existe; Tor NÃO instalado (decisão do doug); nada testado com Tor real. Relatório: `RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\22NOV_pesquisador_ampliacao`. Feedback meu: `Downloads\Feedbacks\00 - FEEDBACK DO CLAUDE (22.11) - Pesquisador.md`.
- 22/11: caminhos das fichas do executor atualizados para `E:\PROJETOS\...` depois da reorganização do E: de 21/11.
- 21/11: levantamento da lista de domingo (`21NOV_levantamento_lista_domingo\HISTORICO_DESTA_CONVERSA.md`).

Quem mexer neste projeto: acrescente uma linha no histórico acima (data + o que fez + onde ficou).
