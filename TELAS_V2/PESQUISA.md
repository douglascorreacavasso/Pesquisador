# Pesquisador (i18) — pesquisa para o desenho V2

*Feita pelo Claude em 16/11/2026 com busca na internet. A cota de buscas da rodada acabou depois de 16 consultas; o que ficou sem conferir está marcado no fim.*

## 1. Concorrentes e ferramentas parecidas

| Fonte | O que aprendi | Uso no desenho |
|---|---|---|
| [Local Deep Research (GitHub)](https://www.github.com/LearningCircuit/local-deep-research) · [PyPI](https://pypi.org/project/local-deep-research/) | Pesquisa em rodadas com SearXNG, arXiv, PubMed, Wikipedia, GitHub e Wayback; modo rápido de 30 s a 3 min; precisa de modelo de linguagem (Ollama ou nuvem) e recomenda SearXNG em Docker. Licença MIT. | Copiar só a ideia das **rodadas** e da lista de fontes. Nada de modelo de linguagem: o achado é trecho literal. |
| [Perplexity Deep Research (anúncio)](https://perplexity.ai/hub/blog/introducing-perplexity-deep-research) | Diz fazer dezenas de buscas e ler centenas de fontes em 2 a 4 min; um usuário mediu 5 a 20 min ([relato](https://uzyn.com/2025/thoughts-on-perplexity-deep-research-after-24-hours/)). | Mostrar tempo **estimado e real** antes e depois; nada de promessa sem medida. |
| [TinEye — preços da API](https://blog.tineye.com/new-image-search-pricing/) | Busca reversa de imagem paga por pacote (5.000 buscas por cerca de US$ 200); acha cópias recortadas e redimensionadas. | Opção externa só com confirmação; por padrão a foto não sai do PC. |
| [Mixpeek — busca reversa de vídeo](https://mixpeek.com/guides/reverse-video-search-how-it-works) | Caminho em 4 etapas: tirar quadros, fazer impressão digital (pHash) ou vetor, indexar com (vídeo, segundo), localizar o trecho. Hash é rápido mas se engana com logotipo, tela preta e imagem de banco. | Base das 4 etapas da tela 07 (miniaturas → quadros-chave → segundo a segundo). |
| [Patente: metadados de vídeo por hash de quadro (USPTO 11321389)](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11321389) | O hash do quadro da consulta casa com hashes guardados e devolve o segundo ligado a ele. | Confirma que "foto → segundo" é feito com índice de hash por segundo. |
| [Moment retrieval leve (arXiv 2504.09298)](https://arxiv.org/html/2504.09298v1) | Tira quadros quase iguais com pHash e distância de Hamming antes de indexar, para encolher o índice. | Tirar quadros-chave repetidos antes de comparar. |

## 2. Peças técnicas (sem modelo de IA dentro)

| Fonte | O que aprendi | Uso no desenho |
|---|---|---|
| [ImageHash (GitHub)](https://github.com/JohannesBuchner/imagehash) | pHash, dHash, wHash; diferença = distância de Hamming (subtração de hashes); comparar todos com todos cresce ao quadrado, usar índice (BK-tree). | Duplicados de imagem por impressão digital + índice; ligar ao centro do grupo. |
| [MinHash LSH na prática (datasketch)](https://yorko.github.io/2023/practical-near-dup-detection) · [aviso sobre o limiar](https://skeptric.com/minhash-lsh) | Texto vira pedaços de 3 palavras; LSH acha candidatos sem comparar todos os pares; o parâmetro de limiar do datasketch não é confiável, ajustar à mão. | Duplicado de texto com limiar aprendido pelas marcas do doug. |
| [Trafilatura — avaliação](https://trafilatura.readthedocs.io/en/latest/evaluation.html) | Tira o texto principal da página (sem menus e propaganda); precisão 0,914 e revocação 0,904 no teste do próprio projeto. | Leitor de página que entrega o trecho literal com fonte. |
| [PySceneDetect — documentação](https://scenedetect.com/docs/0.6.2) | Detecta cortes de cena; detector de conteúdo com limiar padrão 27. | Escolher quadros-chave do vídeo (etapa 3). |
| [yt-dlp — manual](https://www.mankier.com/1/yt-dlp) | `--dump-json` lê metadados sem baixar o vídeo; `--flat-playlist` pode vir com dados incompletos. | Ler título, duração e miniaturas sem baixar; peça isolada com teste diário. |
| [SearXNG — instalação passo a passo](https://docs.searxng.org/admin/installation-searxng.html) · [SimpleXNG (sem Docker)](https://pypi.org/project/simplexng/) | Instalação oficial é para Linux; no Windows há rotas sem Docker (Python puro) e a via WSL2; licença AGPL-3.0. | Rodar sem Docker, só em 127.0.0.1, ligado só na pesquisa, sem modificar o código. |
| [Defender pela linha de comando (Windows Central)](https://www.windowscentral.com/how-use-windows-defender-command-prompt-windows-10) · [MpCmdRun (fórum Microsoft)](https://learn.microsoft.com/en-us/answers/questions/28867/scanning-file(s)-by-windows-defender-in-command-li) | `MpCmdRun -Scan -ScanType 3 -File "<arquivo>"`; código 0 = nada achado, 2 = ameaça ou erro; também `Start-MpScan`. | Filtro de vírus sem outro antivírus residente na RAM. |

## 3. Limites das fontes e regras

| Fonte | O que aprendi | Uso no desenho |
|---|---|---|
| [GitHub — limites da API REST](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) | 60 pedidos por hora sem conta (por IP); com token, muito mais. | Contador na abertura; pesquisa para e marca "incompleta". |
| [YouTube Data API — custo de cota](https://developers.google.com/youtube/v3/determine_quota_cost) | Busca custa 100 unidades; a página oficial fala em balde próprio de cerca de 100 buscas por dia (há divergência entre fontes). | Usar a API oficial (não raspagem) e mostrar quantas buscas restam. |
| [RFC 9309 — Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309.html) | Padrão do robots.txt; se o arquivo não responde por erro do servidor, assumir proibição total; não é controle de acesso. | Respeitar robots.txt e tratar erro como "não entra". |
| [ANPD — nota técnica sobre reconhecimento facial](https://www.gov.br/anpd/pt-br/centrais-de-conteudo/documentos-tecnicos-orientativos/nota_tecnica_4_versao_publica-educacao_parana.pdf/@@display-file/file) · [dado biométrico como sensível (Jus)](https://jus.com.br/artigos/90557/cadastro-biometrico-controle-facial-e-dados-pessoais-sensiveis) | Biometria facial é dado pessoal sensível (LGPD art. 5º, II); exige consentimento explícito. | Bloquear busca por rosto de pessoa; exceção só para foto do próprio doug. |

## 4. A pesquisa de exemplo usada nas telas (feita de verdade em 16/11/2026)

Alvo: **Bambu Lab A1 mini — ficha técnica, preço no Brasil e materiais**.

| Fonte | Dado | Observação |
|---|---|---|
| [bambulab.com — especificações](https://bambulab.com/hu/a1-mini/tech-specs) | volume 180 × 180 × 180 mm³; cabeça até 500 mm/s; aceleração até 10.000 mm/s² | fabricante |
| [TDS em PDF (3dprintergear)](https://www.3dprintergear.com.au/assets/files/A1%20Mini%20TDS.pdf) | mesmo volume | publicado pelo fabricante → não conta como fonte independente |
| [3dprintbeginner — review](https://3dprintbeginner.com/bambu-lab-a1-mini-and-ams-lite-review/) | uso rápido real em 150 a 250 mm/s | "duas leituras" da velocidade |
| [cie.uoc.ac.in (fablab)](https://cie.uoc.ac.in/fablab/a1mini_printer/) · [3djake](https://www.3djake.com/bambu-lab/a1-mini) | confirmam o volume | fontes independentes |
| [Canaltech](https://canaltech.com.br/produtos/impressora-3d-bambu-lab-a1-mini-cai-para-r-2015-na-amazon) | R$ 2.015,04 no Pix (Amazon); outras lojas R$ 2.100 a R$ 2.300; PETG, TPU e PVA oficiais; ABS, ASA, PC e nylon não recomendados | preço vence rápido |
| [Mercado Livre](https://lista.mercadolivre.com.br/bambu-lab-a1) | R$ 2.092 a R$ 2.319 só a impressora; combo com AMS Lite a partir de ~R$ 3.159 | |
| [Casas Bahia](https://www.casasbahia.com.br/impressora-3d-bambu-lab-a1-mini-ams-lite-combo-bivolt-pf002-a-sa005-bra/p/1582345273) · [Extra](https://www.extra.com.br/impressora-3d-bambu-lab-a1-mini-ams-lite-combo-bivolt-pf002-a-sa005-bra/p/1582345273) | mesmo produto (código 1582345273) | exemplo real de duplicado com as 2 fontes guardadas |
| [Pelando](https://www.pelando.com.br/d/impressora-3d-bambu-lab-a1-ams-lite-combo-d566) | oferta da A1 (sem "mini") | exemplo real de "fora do alvo" |
| escorregaopreco.com.br (9 páginas de ofertas) | agregador | exemplo de agregador que conta uma vez só |

## 5. O que ficou sem conferir (cota de busca acabou)

- Vídeos reais da A1 mini para o exemplo foto → vídeo: **não buscados**; a tela 07 usa candidatos de demonstração, marcados assim.
- Configuração exata do SearXNG (`bind_address`, limitador) e quais buscadores aceitam consulta automática hoje: conferir na documentação antes de construir.
- Marca "veio da internet" (Zone.Identifier) e detalhes de ORB no OpenCV: conhecimento prévio, não conferido nesta rodada.
