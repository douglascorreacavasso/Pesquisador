# Pesquisador V3: ampliação para internet aberta, serviços .onion (Tor) e redes locais permitidas

*Claude, 22/11/2026. Infraestrutura minha, não aprendizado do Nerael. Pedido do doug de 22/11: dizer como o programa está e ampliar a busca para texto, foto, imagem e vídeo em todo tipo de site, incluindo o "navegador cebola" (Tor) e as redes/intranets a que o PC dele tem acesso legítimo.*

Pasta do programa: `E:\PROJETOS\Pesquisador`
Esta pasta: `E:\PROJETOS\Pesquisador\V3_AMPLIACAO`
Grafo GEP: `E:\PROJETOS\_COMUM\NERAEL_GEP\pesquisador.gep.sqlite`

---

## 1. Como o Pesquisador está hoje (números conferidos em 22/11)

**Não existe programa que busca. Existe desenho.** O que há em `E:\PROJETOS\Pesquisador`:

| O que | Onde | Estado |
|---|---|---|
| Texto do doug (v6, seção 18) e fluxo da ideia | `DESENHO.md`, `fluxo_ideia.png` | pronto |
| Desenho V2 de 16/11 (bancada de 26 atacantes achou 75 falhas, 28 altas, fechadas no papel) | documento de Domingo, item 18 | pronto |
| 12 telas de protótipo do Windows (1440x900), navegação tela a tela e fontes com link | `TELAS_V2\tela_01..12*.html`, `NAVEGACAO.md`, `PESQUISA.md` | só HTML de protótipo; tempos, contagens e pesos das telas são de protótipo |
| Material de base (6 repositórios de GitHub para estudar: Scrapling, Scrapy, SeleniumBase, webmagic, bitmagnet, zotero-mcp) | `MATERIAL_BASE\` | só referência, nada baixado para usar |
| Código que faz pedido à internet | (nenhum) | **não existe** |
| SearXNG local | (nenhum) | **não instalado** |
| Grafo GEP `pesquisador.gep.sqlite` | (nenhum antes de hoje) | **não existia** |
| Trabalho do executor ligado a ele | `FORJA\TRIANGULO_V1\FILA_DESENVOLVIMENTO.md` linha 17: "pronto para receber contrato" | sem contrato, então o triângulo não o desenvolve |
| Medição de foto → vídeo | (nenhuma) | bancada de 50 alvos desenhada e **nunca rodada** |

**O que o desenho já previa que ele busca** (documento de Domingo, item 18):
- *O que busca:* texto e números sobre um alvo, fotos (do alvo e parecidas), vídeos (inclusive achar um vídeo a partir de uma foto e dizer em que segundo aparece) e programas (GitHub e intranet).
- *Onde:* SearXNG local (só Wikipedia, Wikidata, Mojeek; Google e Bing desligados), APIs oficiais (GitHub 60 pedidos/h sem conta; YouTube cerca de 100 buscas/dia), pastas locais e uma intranet com lista branca.
- *Tipos de dado:* trecho literal com fonte, data de acesso e licença; fotos agrupadas por pHash; vídeo em 4 etapas (pistas em texto, miniaturas, quadros-chave dos 3 melhores, segundo a segundo); duplicados por MinHash (texto) e pHash (imagem).
- *Regras:* nada executa; vírus por quarentena e Windows Defender (`MpCmdRun`); quem baixa é o Baixador V6, item por item, teto de 20 GB; sem modelo de IA baixado (as medidas são contas).

**Bibliotecas no Python do projeto (`.venv`) hoje:** `requests`, `httpx`, `lxml`, `cv2`, `PIL`, `yt_dlp` presentes. **Faltam** `bs4`, `trafilatura`, `imagehash`, `datasketch`, `scenedetect`, `PySocks`, `stem`. Não instalei nenhuma.
**Tor neste PC:** não encontrado (nem `tor.exe`, nem Tor Browser, nada ouvindo em 9050/9150).

## 2. O que esta ampliação entrega agora (e o que não)

Entregue, testado, em `V3_AMPLIACAO`:

- `camada_busca.py`: a camada que decide **se, como e com que limite** um endereço pode ser lido. Só biblioteca padrão. Três canais:
  1. **web**: internet aberta.
  2. **onion**: serviços `.onion` v3, só pela rede Tor, só texto.
  3. **lan**: intranet ou rede local, **só** endereços na lista branca do doug.
- `testes_camada_busca.py`: 47 testes de comportamento, 47 passaram (46 locais com servidores falsos e um proxy SOCKS5 falso fazendo o papel do Tor, mais 1 pedido real a `example.com` com `--vivo`). Resultado em `RESULTADO_TESTES.json`.
- `gravar_grafo_gep.py`: grava a camada de rede no grafo GEP (19 nós, 35 arestas, 9 variáveis, 1 episódio; validador do contrato: PASSOU).

**Não entregue** (sem enrolar): a tela, o SearXNG, a leitura de página (trafilatura), duplicados, busca de foto/vídeo, o `importar` do grafo no cérebro. A camada de rede é o alicerce que impede o resto de nascer errado; o resto continua no desenho V2.

## 3. A ampliação por tipo de dado e por canal

| Quero achar | Internet aberta (web) | .onion (Tor) | Rede local (lan) |
|---|---|---|---|
| **Texto e números** | SearXNG local (Wikipedia, Wikidata, Mojeek), APIs oficiais, leitura da página só com o texto principal | índice de serviços onion que filtra abuso (Ahmia, ver 4.2) + leitura da página, só texto | páginas da intranet e pastas compartilhadas da lista branca |
| **Foto / imagem** | busca por imagem em fontes que permitem automação; Wikimedia Commons e Openverse (licença aberta); baixar só item por item, pela quarentena | **só link, miniatura e hash**; imagem nunca é baixada sozinha | fotos de compartilhamentos autorizados, pela quarentena |
| **Vídeo** | API oficial (YouTube), Internet Archive; `yt_dlp --dump-json` lê metadados sem baixar; quadros-chave só onde a fonte permite | **só link e metadados**; vídeo nunca baixa | vídeos de compartilhamento autorizado, pela quarentena |
| **Programa** | GitHub (API oficial, base de dados dele) | repositórios espelhados em onion: só leitura de texto | repositório interno (Git/GitLab da intranet) na lista branca |
| **Foto → vídeo** | funil de 4 etapas do desenho V2 (não medido) | não se aplica na V3 | não se aplica na V3 |

Fontes em 4.2 e 4.3 marcadas "conferir" são do meu conhecimento prévio e **não foram abertas hoje**.

## 4. Regras que a camada já cumpre (cada uma tem teste)

### 4.1 Valem para os três canais
- **robots.txt (RFC 9309)**: Disallow respeitado; erro 5xx ou site mudo = não entra; 404 = pode entrar. Vale também para `.onion` e rede local.
- **Limite de taxa por site**: web 2 s, onion 5 s, rede local 0,5 s entre dois pedidos ao mesmo site. Site que responde 429 não é insistido.
- **Sem login, sem paywall, sem CAPTCHA, sem burlar nada**: 401, 402, 403 e 407 viram `sem_permissao` e **param** (um único pedido, sem nova tentativa). Página com campo de senha é marcada e **nada é preenchido**. Nunca envia `Authorization` nem `Cookie` (testado).
- **Tamanho**: teto de bytes por pedido (web 2 MB, onion 1 MB, rede local 2 MB), corta e avisa `lido_truncado`.
- **Tipo**: só texto/HTML/JSON/XML por padrão. Imagem, vídeo, PDF, zip ou executável **não vêm** sem o doug autorizar o item (o desenho V2 já exige autorização item por item) e, quando vierem, caem na **quarentena** (`.baixando` → tamanho e SHA-256 conferidos → `.quarentena`; o Defender ainda é o passo seguinte, não feito aqui).
- **Certificado TLS sempre verificado**; nunca desligo a verificação.
- **Redirecionamento** revalidado a cada salto (máx. 3) e **não pode mudar de canal** (rede local → internet, onion → internet).
- **Termos recusados** (abuso sexual infantil) são recusados antes de qualquer pedido.
- **Conteúdo de fora é dado citado, nunca ordem** (regra do desenho V2, mantida).

### 4.2 Específico do .onion (navegador cebola)
- **Desligado por padrão** (`onion_ligado: False`). O doug liga de propósito.
- **O Tor tem de já estar rodando no PC.** A camada só procura um proxy SOCKS5 em `127.0.0.1:9050` (`tor.exe`) ou `9150` (Tor Browser). Não instala nem inicia o Tor. Sem Tor: recusa, explica, e **nenhum pedido de rede é feito** (testado).
- **Nome resolvido pelo Tor (`socks5h`)**: o nome `.onion` nunca vai ao DNS do PC (testado: o proxy recebe o nome).
- **Circuito separado**: usuário/senha SOCKS aleatórios (16+16) por conexão, que faz o Tor isolar os circuitos (testado).
- **Só endereços onion v3** (56 letras); v2 foi desativada em 2021 e é recusada.
- **Só texto.** Imagem, vídeo e arquivo de `.onion` **nunca são baixados**, nem com `aceitar_midia=True` (testado). Fica link, metadados e, depois, miniatura/hash se o doug autorizar.
- Mais devagar (5 s) e menor (1 MB): a rede Tor é de voluntários.
- **Índice de serviços onion: Ahmia.** Pesquisa feita hoje: o Ahmia diz nos próprios termos que filtra resultados e bloqueia termos de busca, que **não hospeda** o conteúdo e que mantém lista de bloqueio de abuso infantil ([termos](https://ahmia.fi/terms), [lista de bloqueio](https://ahmia.fi/blacklist)); a Wikipédia registra que desde outubro de 2023 o filtro cobre também buscas sexuais ([verbete](https://en.wikipedia.org/wiki/Ahmia)); um estudo de 2024 achou 11,1% das sessões buscando abuso infantil ([arXiv](https://arxiv.org/html/2404.14112v1)), por isso **filtro de índice não basta** e a camada recusa os termos por conta própria. **Conferir:** se o Ahmia permite consulta automática e qual endereço usar, antes de ligar. Não li os termos até o fim.
- **Realidade honesta:** .onion não é "mais fundo" por magia. Boa parte é lenta, instável, fora do ar, golpe ou conteúdo ilegal. A camada filtra o que dá; a leitura por texto com fonte e data continua sendo a regra.

### 4.3 Específico da rede local / intranet
- **Lista branca obrigatória** (nomes, IPs ou faixas CIDR). Endereço de rede local fora dela é **recusado**.
- Nome que resolve para público **e** local ao mesmo tempo, ou nome público que aponta para `127.0.0.1` (DNS rebinding), é **bloqueado** (testado).
- A conexão vai ao IP já conferido, não resolve o nome de novo.
- Só GET. Sem credencial: página da intranet que pede login é registrada como `sem_permissao`. Se o doug tiver acesso legítimo com a conta dele, isso é uma decisão dele (configurar sessão própria) que **não está nesta V3** e precisa de desenho próprio.

## 5. O que precisa do doug (decisões e instalações)

1. **Instalar o Tor?** Eu **não instalei e não vou instalar sozinho**. Se ele quiser: o pacote leve é o *Tor Expert Bundle* do site oficial [torproject.org/download/tor](https://www.torproject.org/download/tor/) (contém `tor.exe`, que ouve em `127.0.0.1:9050`); o Tor Browser também serve e ouve em 9150. A conferência da versão e da assinatura do arquivo é dele. Depois disso, é só ligar `onion_ligado` na tela Configurações. (O Expert Bundle traz só o `tor`; precisa de um `torrc` mínimo: porta SOCKS em 127.0.0.1 e nada de relay.)
2. **Lista branca da rede local:** quais nomes/IPs/faixas da intranet ele autoriza.
3. **Baixador V6 × regra de respeitar proibição da plataforma** (buraco do desenho V2, ainda aberto): precisa alinhar.
4. **Ligar o SearXNG** (sem Docker, só 127.0.0.1): ainda sem conferir quais buscadores aceitam consulta automática hoje.

## 6. Camada de grafo (GEP V1)

`E:\PROJETOS\_COMUM\NERAEL_GEP\pesquisador.gep.sqlite` (o desenho antigo dizia `E:\NERAEL_GEP\…`; o caminho real hoje é o de `_COMUM`).
- Nós: `pesquisador:canal_web`, `canal_onion`, `canal_lan`, 7 regras de conduta (`regra_robots`, `regra_sem_login`, `regra_redirect_mesma_classe`, `regra_lan_lista_branca`, `regra_onion_desligado`, `regra_termos_recusados`, `regra_conteudo_e_dado`).
- Variáveis: intervalo e teto de bytes por canal, e `peso_canal_*` começando em 0,5. Pela regra V2, o peso de fonte **só sobe com a marca do doug ou 2 fontes independentes**; ninguém marcou, então todos ficam em 0,5.
- Origem: `claude_infraestrutura` e `simulacao_propria`. O episódio de teste (47 de 47) **não tem nota**: nota é do doug.
- Nada escreve no cérebro (.ngb). O importador do grafo ainda não existe para este programa.

## 7. Buracos (números honestos)

- A camada foi testada **contra servidores falsos e contra `example.com`**. **Nunca contra um Tor de verdade** (não há Tor neste PC) e **nunca contra um serviço .onion real**. O proxy falso confirma o protocolo SOCKS5, não o comportamento do Tor.
- Conexão a IP pinado em HTTPS usa o nome para certificado (SNI) corretamente no código, mas **só foi testada ao vivo em `example.com`**, um site.
- Cobertura de robots.txt usa o `urllib.robotparser` do Python, que não implementa tudo o que a RFC 9309 tem (por exemplo, curingas e `$` têm tratamento próprio dele). Não medi diferença.
- Detecção de "página de login" é por `<input type=password>`; página que carrega o login por JavaScript passa como `lido` (a camada não executa JavaScript).
- Sites que só mostram conteúdo com JavaScript voltam quase vazios: não há navegador de verdade nesta camada.
- Rotas de imagem e vídeo (Wikimedia Commons, Openverse, Internet Archive, Ahmia) estão **no papel**; nenhuma foi chamada.
- Foto → vídeo continua **sem medição**.
- Nenhuma medição de acerto de busca: só de regra de conduta.

## 8. Próximos passos (em ordem)

1. Doug decide Tor (5.1) e a lista branca (5.2); sem isso os canais onion e lan ficam só no código.
2. Contrato do triângulo para o item 18 usando `testes_camada_busca.py` como base (hoje "pronto para receber contrato").
3. SearXNG local e leitura de página (trafilatura); duplicados; relatório com tempo, páginas e tamanho.
4. Bancada de foto → vídeo (50 alvos dos 417 vídeos do Facebook) e depois a tela.

---

## 9. Atualização de 22/11 à noite: esclarecimento do doug (não é para usar o Tor de fora; é para ter o próprio)

**O que o doug pediu:** um programa próprio, especialista em navegação para pesquisa, que funcione como navegador normal e também alcance as redes do tipo Tor/.onion, com rotas e saídas diferentes (proxies, outras regiões) só para chegar a esses caminhos; busca primeiro nas fontes principais e depois vai cada vez mais fundo.

**A parte que não dá para fazer (explicando, sem enrolar):** recriar a rede Tor do zero não é viável. A rede funciona porque milhares de servidores de voluntários espalhados pelo mundo repassam o tráfego em camadas; um programa sozinho, num PC, não cria isso, e uma "rede Tor própria" com um servidor só não esconderia ninguém nem chegaria nos serviços `.onion` que já existem. **O que dá para fazer, e foi feito:** o Pesquisador carrega o **cliente** do Tor dentro de si. O doug não precisa de navegador separado nem de nada aberto à parte: o programa abre o cliente na própria pasta, numa porta própria (9250, sem conflito com 9050/9150), usa, e fecha.

### 9.1 Rotas (arquivos `camada_busca.py` e `tor_embutido.py`)
| Rota | O que é | Estado |
|---|---|---|
| `direta` | conexão normal (internet aberta); rede local sempre vai por aqui | testada |
| `tor` (embutido) | cliente Tor dentro da pasta do programa; só cliente (sem retransmitir tráfego de terceiros); `.onion` sempre usa esta rota; internet aberta pelo Tor só se o doug ligar `web_pelo_tor`; região de saída opcional (`ExitNodes {br}`) | testada com um "tor.exe" de mentira (script Python); **o `tor.exe` de verdade não está na pasta, e eu não baixei** |
| proxies do doug | SOCKS5 ou HTTP (CONNECT) que ELE configurar (ex.: saída em outra região), com a senha do proxy dele só para o proxy | testada com proxies falsos |
| alternativas | rota de reserva usada **só quando a rede falha** (tempo esgotado, recusou, proxy fora do ar) | testada |

**Limite que mantive de propósito** (e que o doug mandou manter): "fingir estar em outra rede" aqui significa **escolher por onde sair** para conseguir alcançar um site. **Não** significa falsificar identidade (o User-Agent continua `PesquisadorNerael…`, testado) e **não** significa trocar de saída para driblar bloqueio: se o site respondeu 401, 402, 403, 429 ou 451, ou o robots.txt proíbe, a camada **não** tenta de novo por outra rota (testado com rota alternativa configurada: 1 pedido só).

### 9.2 Motor de pesquisa em profundidade (`motor_pesquisa.py`)
- **Rodada 0:** consulta as fontes principais configuradas e junta candidatos de texto, imagem, vídeo e programa.
- **Rodadas 1 em diante:** lê as páginas candidatas, fica só com o texto principal (sem menu, rodapé nem formulário), confere se é do alvo (termos obrigatórios e excluídos, sem acento) e, das páginas do alvo, tira links, imagens e vídeos e **aprofunda pelos links mais ligados ao alvo**. Em teste foi do nível 0 até o nível 3 (ficha técnica → preço → histórico).
- **Para** quando as rodadas acabam, uma rodada não traz nada novo, sobram links sem relação, ou bate teto de páginas, bytes ou tempo.
- **Duplicados:** mesmo texto em outro site é juntado e guarda as duas fontes (trechos de 3 palavras, similaridade ≥ 0,8).
- **Foto e vídeo:** só **link e metadados** (título, fonte, licença quando a fonte informa, data de acesso). Nada é baixado: baixar é item por item pela quarentena.
- **Relatório:** tempo, páginas lidas, bytes, duplicadas juntadas, fora do alvo, decisões por página (lido, sem permissão, etc.), situação por fonte, achados por tipo, motivo da parada.
- Achado de texto = trecho literal com fonte, data e sha256. Nada gerado por modelo.

### 9.3 Conferência ao vivo das fontes principais (22/11, 1 rodada, 3 páginas no máximo)
| Fonte | Resultado |
|---|---|
| Internet Archive (vídeos) | respondeu, 5 candidatos |
| GitHub (programas) | respondeu, 8 candidatos |
| Wikipédia pt (API) | **bloqueada pelo robots.txt** do site, então a camada não entrou |
| Wikimedia Commons (API) | **bloqueada pelo robots.txt** |
| Openverse (API) | **bloqueada pelo robots.txt** |

**Decisão do doug:** as APIs oficiais da Wikipédia, do Commons e do Openverse existem para programas, mas o robots.txt de cada site, lido pela regra geral, as proíbe para um programa sem nome conhecido. Existe a chave `robots_dispensado` (lista de prefixos, **vazia por padrão**) para ele autorizar, API por API, a dispensa do robots.txt mantendo User-Agent honesto e limite de taxa. Eu **não** liguei nenhuma. Até lá, essas três ficam de fora. (Não confirmei se os termos de uso de cada API permitem; ler antes.)

### 9.4 Testes desta etapa
- `testes_camada_busca.py`: 46 locais (+1 ao vivo) passaram.
- `testes_rotas.py`: 18 de 18 (Tor embutido sem o executável, torrc seguro, região de saída, Tor falso, proxy SOCKS5 e HTTP, alternativas, não troca de rota depois de 403, rede local fora de proxy, identidade honesta).
- `testes_motor.py`: 21 de 21 (extração, profundidade, duplicado, fora do alvo, login, excluídos/obrigatórios, tetos, termo recusado); +1 ao vivo (2 de 5 fontes responderam).
- Bug achado pelos próprios testes e corrigido: página sem charset no cabeçalho estragava os acentos; agora lê o charset do cabeçalho, depois do `<meta>`, depois UTF-8.

### 9.5 O que continua faltando
- **Tela** (a V2 tem 12 de protótipo em HTML; nenhuma está ligada ao motor), **SearXNG** local (o motor já aceita como fonte, falta instalar e conferir quais buscadores permitem consulta automática), **tor.exe de verdade** na pasta do programa (decisão e arquivo do doug) e qualquer teste contra Tor real ou `.onion` real.
- Foto → vídeo por imagem (hash/ORB) e a bancada dos 50 alvos: não feitos.
- JavaScript: páginas que só mostram conteúdo com JavaScript voltam quase vazias; precisaria de um navegador de verdade (Playwright não está instalado) e uma decisão própria.
- Busca em `.onion` por índice (Ahmia): não ligada.

---

## 10. 30/11/2026: "Autorizado" do doug aplicado (tor.exe oficial e robots das APIs)

Li o "Autorizado" como sim às duas perguntas de 22/11 (tor.exe e robots das APIs). Proxy próprio e lista da rede local **não** foram respondidos e continuam vazios.
- **Tor embutido instalado:** Tor Expert Bundle 16.0.3 (23.806.019 bytes) de dist.torproject.org. O SHA-256 bate com a lista assinada, e a assinatura da lista está boa (chave Tor Browser Developers, EF6E 286D DA85 EA2A 4BA7 DE68 4E2C 6E87 9329 8290). **O Windows Defender está desativado neste PC** ("Product/Feature disabled"), então a conferência de vírus por ele **não foi feita**. Procedência em `tor_bundle\PROCEDENCIA.md`.
- **Teste com Tor de verdade** (`teste_tor_real.py`): sobe em 11 s; `check.torproject.org` confirma `IsTor: true`; o `.onion` do Tor Project foi lido (25.724 bytes) pela rota embutida. Região de saída: `de` funciona (saída confirmada como DE pelo geoip do Tor); `br` **não chegou a 100%** (provavelmente sem saídas no Brasil, não investiguei mais).
- **robots.txt dispensado só em 3 APIs oficiais** (`configuracao.py`): Wikipédia pt, Commons e Openverse agora respondem (2, 5 e 3 candidatos). Cada site continua com User-Agent honesto e limite de taxa.
- Os 85 testes locais seguem passando. `onion_ligado` continua desligado por padrão (só o teste real ligou).
- **Falta:** tela, SearXNG, sites com JavaScript, foto → vídeo, passada no documento de Domingo com estes resultados, grafo GEP e relatório atualizados.

---

## 11. 01/12/2026: .onion LIGADO e pesquisa completa de ponta a ponta ("pode ligar e manda ver e testa claro")

- `configuracao.py`: `onion_ligado = True` (o doug mandou ligar). Proxy próprio e rede local continuam vazios. Para desligar, trocar para `False`.
- **Novo `pesquisar.py`:** `python -I pesquisar.py "alvo" --onion URL.onion` abre o Tor embutido, pesquisa e fecha; grava `saidas\RELATORIO_*.md` e `achados_*.json`.
- **Teste 1 (alvo "Tor Project", 6 fontes, 14 páginas, 54 s):** as 6 fontes responderam (Wikipédia pt, Internet Archive texto e vídeo, GitHub, Commons, Openverse). 9 achados de texto, 28 imagens, 11 vídeos e 8 programas (imagem, vídeo e programa só como link e metadados); 5 duplicados juntados; 0 bloqueios; 3,5 MB lidos; parou no teto de páginas. A semente `.onion` não foi lida porque ficou no fim da fila e o teto acabou antes.
- **Correção feita por esse teste:** sementes dadas pelo doug agora vão na frente da fila.
- **Teste 2 (mesma pesquisa com a semente `.onion` do Tor Project):** o `.onion` foi lido pelo Tor embutido ("Tor Project | Anonymity Online", rota `tor`, classe `onion`), dentro da pesquisa, junto com a Wikipédia. 8 páginas, 26 s, 0 bloqueios.
- **Qualidade, sem enfeitar:** candidatos de imagem, vídeo e programa vêm das APIs sem filtro de relevância (o GitHub trouxe `llvm/torch-mlir` para "Tor Project") e um documento da CIA do Internet Archive passou como texto do alvo. O filtro de relevância só vale hoje para páginas de texto. Não medi acerto da busca.
- Os 85 testes locais seguem passando.

---

## 12. 01/12/2026: "arrume e melhore" (filtro de relevância e ordem)

Problemas do teste da seção 11 e o que mudou em `motor_pesquisa.py`:
- **Imagem, vídeo e programa das APIs agora passam por relevância** (limiar 0,5, ignorando palavras genéricas como "project", "file", "logo"). Antes: `llvm/torch-mlir` e `torch_base` entravam para "Tor Project". Depois: só os 4 repositórios ligados ao Tor ficaram; 10 candidatos foram descartados e contados no relatório (`midia_fora_do_alvo`).
- **Texto só citado de passagem** (título fora do alvo e menos de 2 parágrafos com o alvo) não vira achado: o documento da CIA saiu. Cada texto leva a marca `foco`: `titulo` ou `mencao`.
- **Ordem:** texto primeiro, depois foco no título e relevância; a semente `.onion` aparece em primeiro.
- **Mesma pesquisa ("Tor Project", 14 páginas, 44 s):** 9 textos, 4 programas, 28 imagens, 5 vídeos, 5 páginas fora do alvo, 0 bloqueios.
- **Testes locais: 46 + 18 + 25 = 89, todos passaram** (4 novos de relevância). Ainda sem medida de acerto contra um gabarito; a filtragem é por palavras do alvo, então alvo de uma palavra só ou com sinônimos pode perder achados.
