# Pesquisador — manual técnico e histórico

Autor: Douglas Corrêa Cavasso. V4 em desenvolvimento; não homologado.

## 14/12/2026 — rodada 15: recuperação de quadros e relatório visual
- Base 615353cb9d5a8ee9ae63d4f67423a64130cae833. Novo visual_sessao.js. Falha individual de leitura não descarta quadros válidos já obtidos; mantém o melhor resultado e a prioridade de figuras isoladas, inclusive durante refinamento. Registra tentativas, erros, tempos, notas e cancelamento. Quando nenhum quadro é válido, informa falha sem fabricar pontuação.
- Botão Exportar relatório JSON na bancada visual: arquivo local gerado sob ação explícita, com nome da referência e candidatos, metadados, método, configurações, amostras, erros, data e cobertura da sessão. Sem pixels, envio de rede ou persistência no banco. Limpa a sessão anterior ao iniciar outra.
- Testes realmente executados no Linux/Node 22.16.0: 8/8 aprovados, incluindo 1.000 tentativas simuladas de amostragem (500 bem-sucedidas e 500 falhas intencionais), cancelamento, refinamento, prioridade de figura, empate, validação e serialização. Comando: node --test teste_visual_sessao.js em PROGRAMA_V1/web. Blobs dos arquivos testados: visual_sessao.js e27d24c07a491d08e5a70de2862e1ec2ce7deff1; teste_visual_sessao.js cf49fd679985e9151dd4010da73f9b5d90f76723.
- Limitações: testes do módulo com leitura simulada, sem homologação da integração de vídeo/codec, botão de exportação no navegador ou instaladores. Relatório não é prova de identidade, laudo pericial ou registro criptográfico; inclui nomes locais e não deve ser compartilhado sem revisão. Não há alteração de dados, rede, quarentena ou motores anteriores.

## 14/12/2026 — rodada 14: fundo gradual e componentes conexos
- Base b828b4c6d1f56694da90fc9ab197fa8de37f3745. Novo visual_fundo.js, modelo bilinear de fundo estimado pelos quatro cantos; valida bordas, calcula diferença RGB e separa componentes conexos. Preserva furos internos, descarta ruído pequeno e recusa múltiplos componentes relevantes. Normaliza posição e tamanho com proporção preservada. Seletor opcional, método uniforme anterior permanece padrão; se não houver isolamento em ambas as imagens, usa comparação integral.
- Teste local executado em Node 22.16.0/Linux: 9/9 testes aprovados, incluindo 500 posições e tamanhos de quadrados sintéticos, fundos graduais/uniformes, furos, ruído, componentes ambíguos, dimensões inválidas. Comando: node --test teste_visual_fundo.js, em PROGRAMA_V1/web. Blobs dos arquivos testados: visual_fundo.js 796b80915e4cb53dac344bc0ea55cafa625df190; teste_visual_fundo.js b8ec89ebad63af7c3b9fea896bb77cee10cfc817.
- Limitações: heurística 2D de baixa resolução, limiares fixos e fundo aproximadamente bilinear; não identifica objetos semanticamente, não segmenta paisagens complexas e não mede profundidade. A integração na interface, vídeos, fotografias reais, regressão integral e instaladores não foram testados nesta rodada. Nenhuma alteração de dados, rede ou quarentena.

## 13/12/2026 — rodada 13: isolamento experimental de figura
- Base befc39baadc47075e0258e6659dd4e045fd0a4b4. Módulo visual_figura.js: estima cor mediana da borda em raster de até 32×32, verifica uniformidade, propaga fundo conectado às bordas, isola caixa da figura e centraliza com proporção preservada. Fundo de contraste preto ou branco evita apagar figuras claras. Recusa imagens uniformes, bordas heterogêneas, figuras muito pequenas/grandes e dimensões inválidas. Opção desligada por padrão; não altera os módulos anteriores.
- Compara figuras somente quando ambos os arquivos/quadros permitem isolamento; senão usa ambas as assinaturas integrais. Se habilitado, resultados isolados precedem os integrais, inclusive na escolha e refinamento dos melhores quadros. Indicação textual de qual procedimento foi usado.
- Testes reais Node 22.16.0/Linux: 9 aprovados, incluindo 500 posições/escalas de quadrados sintéticos, mudança de fundo uniforme, preservação de proporção, figura clara, recusa e fallback (motor simulado). Primeira bateria de 8 testes aprovada; adicionada proteção para figura clara e teste específico, repetida com 9/9. Blobs testados: visual_figura.js 7637ca9d29ea3fcc462e1bef1438a7f437233235 e teste_visual_figura.js a70106fee008ec4d35b2d1bb6d28f79bf932324f. Comando em PROGRAMA_V1/web: node --test teste_visual_figura.js.
- Limitações: heurística para fundo uniforme, sem segmentação semântica, profundidade ou perspectiva; objetos da cor do fundo, sombras, furos e bordas ambíguas podem falhar. Normalização perde detalhes e pode aumentar falsos positivos. Integração no navegador, vídeos, fotos reais, bateria histórica e instaladores NÃO TESTADOS nesta rodada. Nenhuma alteração de dados ou quarentena.

## 13/12/2026 — rodada 12: comparação de contornos
- Base 9fb662c4c5cab588765805880e1e69a354793385. Novo módulo visual_contornos.js: mede 112 gradientes horizontais/verticais da assinatura de luminância 8×8, usando valor absoluto da similaridade cosseno. Permite contrastes proporcionais e inversão global; rejeita pares com energia de gradiente RMS abaixo de 4. Reutiliza giros e recortes com penalidades anteriores. Método original permanece padrão, sem alteração dos três motores existentes.
- Testes locais reais com Node 22.16.0: 8/8 testes novos aprovados, incluindo 1.000 pares determinísticos (simetria e intervalo 0–100) e um teste de equivalência ao método original. Dependências copiadas do GitHub com blobs idênticos (visual.js b98b90f0d08d47a5abe13f7f3d57cc4f593eb924; visual_avancado.js 1aca01af47e6ceaeaeb95ecd16fdddabe2fafa5b; visual_recortes.js d7926237c18633b6e8e3101309446a144c8575aa). Blobs novos testados: visual_contornos.js d1addcd844af2bc78c630b93f565b1d517ae4edd; teste_visual_contornos.js 7b04757ad2dd078255e17d2e79c0f0b19f423ac3. Comando: node --test teste_visual_contornos.js em PROGRAMA_V1/web.
- Ensaio sintético de assinaturas: variação proporcional de iluminação 96,05 (original) e 100 (contornos); contraste invertido 79,65 e 100; gradientes ortogonais 0 no novo método. As métricas não são calibradas entre si; não é demonstração de precisão em imagens reais.
- Integração de seletor na bancada de imagens e vídeos; não foi executada no navegador nesta rodada. A bateria histórica completa não foi reexecutada. Sem mudanças no banco, rede ou quarentena. Limitações: grade grosseira, sensível a perspectiva, deslocamento e mudanças não lineares; pode confundir formas similares e não segmenta figura/fundo. Pesquisa reversa online e homologação integral pendentes.

## 13/12/2026 — rodada 11: correspondência parcial de imagens
- Base 1e7f43bf13fae42e24b7c71fc5ec81ea3e128560. Novo visual_recortes.js, opção desligada por padrão. Examina 18 regiões quadradas de cada assinatura 8×8, em dois tamanhos (6×6 e 4×4) e nove posições por tamanho, nos dois sentidos (referência ou candidato). Até 37 comparações de regiões por quadro, incluindo comparação integral; com giros, até 148 avaliações. Penaliza recortes em 5 ou 10 pontos para favorecer correspondência integral. Exibe região vencedora e coordenadas na grade 8×8.
- Integração ao painel de fotos/vídeos existente; correção do estado de carregamento da referência, que antes podia continuar exibindo o resultado de uma execução anterior durante a nova leitura. Nenhuma alteração na rede, dados ou quarentena.
- Testes reais Node 22.16.0: 22/22 aprovados (8 novos e 14 anteriores), incluindo 500 verificações determinísticas novas de comparação parcial. Comando: em PROGRAMA_V1/web, node --test teste_visual.js teste_visual_avancado.js teste_visual_recortes.js.
- Teste isolado Chromium/Playwright com PNGs sintéticos: índice integral 72,4; com recortes 90,0, região superior direita (4,0; 4/8 por lado); direção inversa 90,0. Primeira execução do roteiro detectou estado antigo de conclusão durante a leitura; corrigido e repetido com sucesso. Sem erros JavaScript no teste final. Sintaxe do script de tela conferida com node --check.
- Blobs efetivamente testados: visual_recortes.js d7926237c18633b6e8e3101309446a144c8575aa; teste_visual_recortes.js 10d77c891f76bef5597d6fbbc884bd8048aa6122; visual_tela.js ca9e9097178cb5f55ae874624495e001654adbce.
- Limitações: recortes discretos na grade reduzida, não segmentação de objetos, nem perspectiva, recortes arbitrários ou busca online. Índice heurístico sem calibração em fotos reais; mais comparações podem elevar falsos positivos. UI isolada testada apenas com fotos; integração completa, vídeo com a nova opção e instaladores pendentes de homologação.

## 13/12/2026 — rodada 10: orientação e amostragem adaptativa
- Base 34d1480f0c2db62368d76af35c974642dbf7eba9. Preservado visual.js original. Novo visual_avancado.js oferece comparação opcional em 0°, 90°, 180° e 270°; padrão sem rotação para evitar equivalências indesejadas. Pontuação segue heurística original, não probabilidade.
- Na aba Vídeos, modos rápido/equilibrado/detalhado: 8/24/48 posições iniciais, mais até 4 posições próximas aos dois melhores quadros; padrão 24. Exibe orientação corretiva, instante e quantidade de amostras. Botão Parar conserva resultados já obtidos, com parada entre leituras; não interrompe imediatamente uma leitura já iniciada.
- Testes Node 22.16.0 em Linux: 14 aprovados (7 novos e 7 da rodada anterior), incluindo 1.000 padrões visuais anteriores e 1.000 durações novas para verificação dos limites de refinamento. Comando: em PROGRAMA_V1/web, node --test teste_visual.js teste_visual_avancado.js.
- Teste isolado em Chromium via Playwright: imagem PNG sintética girada 90° atingiu 100/100 após giro corretivo de 90°; WebM sintético de referência atingiu 100/100 em 0,04 s com 28 quadros amostrados. Cancelamento antes da primeira análise confirmou retorno a controles ativos. Houve ajustes no ambiente e no roteiro de teste (binário Chromium do sistema e acionamento de cancelamento antes de a análise rápida terminar); execução final aprovada. Não é teste em mídia real.
- Blobs dos arquivos efetivamente testados: visual_avancado.js 1aca01af47e6ceaeaeb95ecd16fdddabe2fafa5b; teste_visual_avancado.js b768a888dfaf1148b99ae810b7d4447f5982a4e4; visual_tela.js 30f94a9b5cd587ebba96e153a44410a6162efc97. HTML integrado e aplicação completa com núcleo compartilhado ainda não testados.
- Limitações: sem compensação de cortes, perspectiva ou ângulos arbitrários; refinamento pode perder cenas breves; codecs dependem do navegador; sem pesquisa reversa na internet. Sem alteração de dados ou quarentena. Instalação e regressão integral não homologadas.

## 13/12/2026 — rodada 9: comparação visual local
- Base a22a28ed2511c54a0b642e64d6c56d07abf46466. Nova bancada na aba Vídeos e atalho na tela inicial. Preservado o modo Foto → vídeo por descrição.
- Escolha uma foto e de 1 a 12 arquivos locais confiáveis, incluindo vídeos já liberados. Processamento no navegador, sem rede, sem envio ou persistência. Assinatura reduzida a 32×32 com preservação da proporção, agregada em 8×8 regiões; compara luminância centralizada e cor. Vídeos amostrados em 8 posições, melhor índice e tempo mostrados. Não é reconhecimento semântico, busca reversa na internet, prova de identidade ou análise exaustiva; pode perder quadros, não é invariante a rotação/corte. Limites: foto 20 MiB, vídeo 200 MiB; codecs dependem do navegador.
- Testes reais: Node 22.16.0, 7 testes aprovados incluindo 1.000 padrões determinísticos. Teste isolado de interface Chromium/Playwright com PNGs sintéticos e WebM de dois segundos: idêntica 100,0; vídeo 100,0 no quadro em 0,13 s; imagem invertida 30,0. A primeira tentativa de navegação file:// foi bloqueada pelo ambiente; repetida via conteúdo de teste em memória, aprovada. Não representa avaliação em mídias reais.
- Blobs dos scripts executados: visual.js b98b90f0d08d47a5abe13f7f3d57cc4f593eb924; visual_tela.js 8c979662cd8a74cf6545b6f3d24cfd7fbdd7c956; teste_visual.js 2b4ef87dd2acdbc69256a787b54a08efd8ce84ef. Comando de teste: em PROGRAMA_V1/web, node --test teste_visual.js.
- Aplicação completa com núcleo compartilhado, regressões anteriores, fontes online, precisão em fotos reais e instaladores não homologados nesta rodada. Nenhuma alteração no banco ou na política de quarentena.

## 13/12/2026 — rodada 8: respeito ao servidor e redirecionamentos
- Base ba0304a1b3e91a4e16fd30e48c8a33dce9c9c7bf. Novo módulo politica_rede.py. Interpreta Retry-After em segundos ou data HTTP, com pausa conservadora padrão de 30 s para 429 sem valor válido. Registra pausas por host dentro da instância do buscador; 503 com Retry-After também entra. Pausas de até 60 s são aguardadas; acima disso, o pedido é interrompido antes da conexão, sem troca de rota. Não reduz uma pausa previamente registrada.
- Redirecionamento de conteúdo verifica robots.txt no destino a cada salto, além da classe e HTTPS existentes. Redirecionamento do próprio robots.txt só dentro da mesma origem. Apenas 404/410 autorizam ausência; erros, documentos truncados ou codificação inválida recusam acesso. Resposta 429/503 do robots não fica congelada no cache.
- Teste local real em Python 3.13.5/Linux: 6 testes unitários aprovados, incluindo 10.000 valores numéricos de Retry-After. Arquivos testados (blobs Git): 417f00837948deef33a86a318553a8562b1f13e5 e 0e08002ae94c6ef8177630d7a17d3676ce193b02. Comando em V3_AMPLIACAO: python -m unittest -v teste_politica_rede.
- Integração de rede e regressões históricas não executadas nesta rodada. Política deliberadamente conservadora para robots; pode recusar sites que antes eram lidos. Pausas são por instância, não globais entre pesquisas; prazo absoluto de requisição, proteção contra ambiguidades de caminhos e cache com expiração ainda pendentes. Não houve alterações nos dados, UI, motores de mídia ou instaladores.

## 13/12/2026 — rodada 7: validação da rede
- Base ffe004699bfb7389e59698a8c243edf6a16c2b03. Novo módulo regras_rede.py, utilizado pela camada V3/V4: valida URL, host IDNA e porta; codifica caracteres Unicode no alvo HTTP sem duplicar escapes existentes; restringe dispensa de robots por esquema, host, porta e limite de caminho; exige IP/faixa explicitamente autorizado para loopback, link-local, multicast e outros IPs sensíveis.
- Bloqueio de rebaixamento HTTPS em redirecionamentos, TLS mínimo 1.2, fechamento de socket em falha de negociação e limpeza da rota ativa em erro. Exceções inesperadas viram erro_interno sem interromper a pesquisa inteira.
- Testes locais executados do módulo puro em Linux: 6 testes, todos aprovados na execução final, com 20.000 verificações negativas de escopo em um teste. Primeira execução: 1 falha por valor IDNA esperado incorreto no teste; corrigida a expectativa e repetida a bateria. Blobs dos arquivos executados: 306bea323be3b516686ad841b602a6e4f4b92c1f e 40baa0956b56f07566a998c71998c160dcc8a9e7.
- Comando: em V3_AMPLIACAO, python -m unittest -v teste_regras_rede.
- Integração da camada, DNS/proxy/TLS reais, regressões históricas e instaladores NÃO TESTADOS. Ainda faltam revisão de redirecionamentos com robots a cada salto, ambiguidades de caminho, DNS remoto via proxy, prazo absoluto, Retry-After e demais apontamentos de 07/12. Não é homologação de segurança. Não houve alteração de dados ou ampliação de permissões.

## 13/12/2026 — rodada 6: extração de mídias
- Base d8962350296bb4893c6d1045a7fcaf4d4744bfe2. Novo parser complementar de HTML estático, sem execução de JavaScript ou acesso à rede, integrado ao V4 independentemente de lxml. A extração rica continua disponível para título, texto e links.
- Reconhece data-src/data-lazy-src, metadados sociais, fontes de vídeo tipadas, links de manifestos HLS/DASH e descrição; evita interpretar indiscriminadamente tags source de áudio/imagem como vídeo. Consolida URLs exatas e descarta protocolos inválidos. Mantém a rede e a quarentena existentes.
- Seis testes isolados executados em Linux com HTML sintético, 6 aprovados. Git blobs locais dos arquivos testados: 9bce48f995c74ee68d9b8ade0f990d109ad508ee e 9eaadb4cb4b00740e84e88df7db52e995029d06a. A função de validação usada no teste isolado foi reproduzida do módulo qualidade.py.
- Comando: python -m unittest discover -s testes -p teste_midias.py -v, em PROGRAMA_V1.
- Limitações: integração completa do motor e fontes reais NÃO TESTADAS; identificação de manifestos é apenas metadado, não reprodução/download, não comparação visual, não extração de conteúdo protegido nem análise de JavaScript. Pode haver falsos positivos e negativos em HTML incompleto. Nenhuma mudança de esquema, nenhuma exclusão.

## 13/12/2026 — rodada 5: persistência atômica e comunicação das tarefas
- Base a39d1b87917493c3a69904e294db6468fdc81330. Novo módulo transacoes.py usa savepoints SQLite e trava reentrante; gravações isoladas preservam commit automático e fazem rollback em falhas. O esquema e os arquivos de dados existentes não foram modificados.
- Salvamento da pesquisa, achados, contadores e aprendizado local de fontes/domínios em uma transação. Consulta da pesquisa obtém snapshot consistente; exclusão solicitada de pesquisa e achados é atômica. Integração externa de aprendizado permanece fora da transação. Não altera a política existente de retenção de downloads.
- Cancelamento solicitado antes de o motor estar pronto é repassado ao motor; paginação de eventos usa limite fixo para não saltar eventos acrescentados entre leitura e cálculo do cursor.
- Testes locais isolados: 6 aprovados, 0 falhas, Linux/Python 3.13, SQLite temporário em WAL. Uma bateria inclui 100 transações concorrentes, 50 com falha intencional e rollback, 50 com commit, conferência de dados finais. O teste foi repetido após corrigir o fechamento da conexão de leitura; execução final sem ResourceWarning. Blobs testados: 75b90d2662377dc27d40fbe827090da3a93b399b (módulo) e 0655ad38b829d7dcc9da96d502d7c2f3dfa2abe9 (teste).
- Comando: em PROGRAMA_V1, python -W error::ResourceWarning -m unittest discover -s testes -p teste_transacoes.py -v.
- Integração completa com Banco, aplicação, cancelamento, interface, fontes reais, testes de regressão e instaladores: NÃO TESTADOS nesta rodada. Git direto indisponível por DNS; núcleo compartilhado externo permanece necessário. Não declarar homologação.

## 13/12/2026 — rodada 4: procedência e identidade dos achados
- Base 01d54d032732bee871e82a993682196586ef4541. A chave de deduplicação durante a pesquisa V4 preserva esquema, porta, caminho, consulta (inclusive ordem e valores vazios) e fragmento; normaliza host e porta padrão. Mais conservadora: algumas variantes antes unidas poderão permanecer separadas. O índice histórico SQLite não foi migrado.
- Ao promover metadados de referência a texto, mantém fontes, endereços alternativos, DOI e registro bibliográfico anterior, sem atribuir licença de metadados ao texto integral. Duplicatas de candidatos preservam registros bibliográficos disponíveis.
- Persistência dos campos novos no JSON extra existente, sem alteração de esquema. Dossiê exibe DOI, referências originais e endereços alternativos com links seguros, sem truncar a lista de fontes em seis itens.
- Testes locais reais: 6 testes isolados do módulo procedencia.py, todos aprovados em Linux, incluindo IPv6, portas, fragmentos, parâmetros e preservação de metadados. Blobs Git dos arquivos testados: cc516e1103a1ac0d5ee3528dcabe328e906e473b (módulo), 7fe48c05aaa68b3c451a4be338ca0fd03e4cce8a (teste).
- Integração com V4, banco histórico, dossiê completo, rede real e instaladores: NÃO TESTADOS. Clone direto indisponível por DNS; núcleo compartilhado permanece externo. Os números de testes de rodadas anteriores não foram revalidados.
- Comando isolado: em PROGRAMA_V1, python -m unittest discover -s testes -p teste_procedencia.py -v.

## 13/12/2026 — rodada 3: qualidade do motor V4
- Base 22bbc29e3e58770a40bf76fc9fac363c1a2eb191, inclui alterações recentes das telas V2. Não houve substituição do motor V3, das telas ou dos dados.
- Filtros de termos inteiros e frases normalizadas; palavras repetidas deixam de aumentar artificialmente a relevância.
- Deduplicação por DOI normalizado no mesmo tipo, sem agrupar somente por título; aliases registrados; textos vazios ou muito curtos deixam de gerar equivalência por shingles.
- Validação sintática de URLs de candidatos e links; a política de rede existente permanece responsável pela autorização. Consultas codificam barras.
- Orçamento verificado entre pedidos de fontes, tentativas relaxadas e páginas (inclusive pedidos malsucedidos de páginas); relógio monotônico e novos contadores no relatório. Não é prazo rígido durante pedido já em andamento nem limite exato de bytes de uma única resposta.
- 6 testes unitários isolados executados em Linux, 6 aprovados, sem falhas. Blob esperado do módulo: eaa816f7ba153d60987e11cba4adcc1f47692c47; teste: fc209661c55bc2446074755bf47afdb69a3829c2. Verificar hashes publicados. Integração Motor4 e regressões completas: NÃO TESTADAS. Clone direto bloqueado por DNS.
- Execução: em PROGRAMA_V1, python -m unittest discover -s testes -p teste_qualidade.py -v.
- Limitações: busca reversa multimodal, fontes ao vivo, tradução, empacotamento e execução integral não homologados. A normalização histórica de URLs no banco não foi migrada.

## 13/12/2026 — rodada 2: organização e integridade da quarentena
- Reorganização lógica antes da alteração: mapa de manutenção em [ESTRUTURA.md](ESTRUTURA.md), regras de exclusão de dados gerados e preservação dos caminhos ativos.
- Liberação de arquivo: confinamento à quarentena real/aula, verificação de SHA-256 dos bytes copiados antes de disponibilizar, nomes reservados do Windows, extensão restrita, publicação sem sobrescrever e remoção de temporário. Mantida a confirmação de risco alto existente; hash não é antivírus.
- 9 testes unitários em Linux, todos aprovados (incluindo 24 operações concorrentes em um teste); 0 falhas, 0 ignorados. Módulo e testes isolados, não aplicação completa. Hashes SHA-256 dos arquivos testados: liberacao.py 7ab190e2759cc1a9b982a983e911ba3c2920d5ab82dd11cf096ee5fa126aadfe; teste_liberacao.py 1206e4e3f4f74782af2694a3502d77991d4611fa32c74e902abe6eeecbdcbdaf.
- Limitações: publicação por hard link exige sistema de arquivos compatível (falha sem liberar se indisponível); Windows/macOS, API, interface e regressão integral NÃO TESTADOS. O núcleo compartilhado continua externo. Git direto indisponível por DNS neste ambiente.
- Atenção: bancos reais e WAL/SHM estão rastreados em repositório público. Não foram apagados, migrados ou lidos. Revisão de privacidade e backup são prioritários.

## 13/12/2026 — rodada de segurança e protocolo
Base: 90dbfd29cfaff0045f8fe3605b4bb29dbbe4b41c. Mantidos PROGRAMA_V1, V3_AMPLIACAO, TELAS_V2, MATERIAL_BASE e dados existentes.
- Dossiê: links de protocolos não HTTP(S), URLs com credenciais, controles, portas inválidas e barras invertidas deixam de ser clicáveis. Texto continua escapado.
- Fotos: confinamento por caminho real, limite individual de 5 MiB e verificação da assinatura PNG. Isso não é validação integral de imagem nem antivírus.
- Criados README bilíngue, página de apresentação e teste de regressão dedicado. Não foram inseridos downloads fictícios.
- Foram adicionados 5 testes unittest para URLs inválidas, escape HTML, arquivo ausente, excesso de tamanho, traversal e symlink. A execução anterior não tem log verificável neste registro; classificada como NÃO TESTADA até nova execução. Integração do dossiê também NÃO TESTADA.
- GitHub Actions, instalação, atualização, interface real, fontes online, segurança integral e regressões completas: NÃO TESTADOS nesta rodada. O núcleo externo não está na raiz do repositório; clone direto do container sem resolução DNS. Releases consultados: nenhum. Nenhum instalador homologado.

## Arquitetura e uso
PROGRAMA_V1/main.py é a aplicação V4. pq/motor4.py estende V3_AMPLIACAO/motor_pesquisa.py; camada_busca.py controla rede. pq/fontes.py reúne conectores; banco.py usa SQLite com bases real e aula separadas. pq/quarentena.py trata downloads; pq/dossie.py exporta HTML; web/ contém interface e tutorial. A interface de serviço local descrita no código usa POST /api/pq e porta padrão 47910. Não exponha o serviço à internet.

Em ambiente de desenvolvimento com o núcleo compartilhado autorizado, o BAT existente aponta para ../../_COMUM/_NUCLEO_ROBOS/.venv/Scripts/pythonw.exe. Não é pacote final. O fluxo previsto é iniciar, escolher alvo/tipo/fontes, ajustar limites, consultar achados, conferir referências e duplicidade, exportar dossiê e verificar quarentena antes de liberar arquivos. Não confundir dados fictícios do modo aula com resultados reais.

Teste isolado: a partir de PROGRAMA_V1, executar `python -m unittest discover -s testes -p teste_dossie_seguro.py -v`.

## Próximas prioridades (não implementadas nesta rodada)
1. Revisar e resolver a dependência do núcleo compartilhado sem substituir funcionalidades existentes; reproduzir execução limpa.
2. Executar testes históricos V3/V4, revisar pendências em V3_AMPLIACAO/REVISAO_SEGURANCA_07DEZ.md e validar rede autorizada, robots, limites e quarentena.
3. Melhorar pesquisa cruzada e procedência, fontes configuráveis e deduplicação, preservando os motores. Validar foto→vídeo com casos conhecidos.
4. Revisar tutorial, tooltips, tradução, responsividade, capturas reais e identidade de janela/instalador.
5. CI multiplataforma, empacotamento, instalação/atualização/rollback, hashes e releases reais. Licença própria e contato: não definidos.

## Histórico anterior
Ver [ESTADO.md](../ESTADO.md), [DESENHO.md](../DESENHO.md) e [feedback de 02/12](../PEDIDOS_DO_DOUG_02DEZ.md). Esses arquivos foram preservados.

## English status
Development build, not certified. Nine isolated quarantine release tests passed locally on Linux. Previous dossier test execution has no verified log. Full app integration, live sources, installation and cross-platform support remain untested. No verified compiled release. See the source tree and original history.
