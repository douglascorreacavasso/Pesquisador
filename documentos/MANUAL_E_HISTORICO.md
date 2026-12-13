# Pesquisador — manual técnico e histórico

Autor: Douglas Corrêa Cavasso. V4 em desenvolvimento; não homologado.

## 13/12/2026 — rodada de segurança e protocolo
Base: 90dbfd29cfaff0045f8fe3605b4bb29dbbe4b41c. Mantidos PROGRAMA_V1, V3_AMPLIACAO, TELAS_V2, MATERIAL_BASE e dados existentes.
- Dossiê: links de protocolos não HTTP(S), URLs com credenciais, controles, portas inválidas e barras invertidas deixam de ser clicáveis. Texto continua escapado.
- Fotos: confinamento por caminho real, limite individual de 5 MiB e verificação da assinatura PNG. Isso não é validação integral de imagem nem antivírus.
- Criados README bilíngue, página de apresentação e teste de regressão dedicado. Não foram inseridos downloads fictícios.
- Teste local do novo módulo isolado: 5 testes unittest, 5 aprovados, Linux; URLs inválidas, escape HTML, arquivo ausente, excesso de tamanho, traversal e symlink. Integração do dossiê com interface real ainda NÃO TESTADA.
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
Development build, not certified. Five isolated helper tests passed locally on Linux. Full app integration, live sources, installation and cross-platform support remain untested. No verified compiled release. See the source tree and original history.
