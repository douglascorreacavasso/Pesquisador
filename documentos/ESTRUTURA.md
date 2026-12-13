# Organização do Pesquisador

## Estrutura operacional
- `PROGRAMA_V1/main.py`: aplicação V4 e API local. Preservar caminhos e contrato.
- `PROGRAMA_V1/pq/`: motores, fontes, persistência, exportação e quarentena.
- `PROGRAMA_V1/web/`: interface, estilo, ícone e tutorial.
- `PROGRAMA_V1/testes/`: regressões V4. Testes isolados podem rodar sem núcleo externo.
- `V3_AMPLIACAO/`: rede, motor V3, configuração e testes, importados pela V4.
- `documentos/`: manual, histórico consolidado e mapa de manutenção.
- `TELAS_V2/`: protótipos históricos, não capturas homologadas.
- `MATERIAL_BASE/`: referência externa; não é runtime. Respeitar licenças.
- `index.html`, `README.md`: apresentação e entrada.

## Separação de dados
DADOS, tor_dados, saídas, caches e builds são artefatos locais. .gitignore passa a evitar novas inclusões acidentais, mas não remove arquivos já rastreados. Foram identificados bancos SQLite reais e arquivos WAL/SHM no repositório público. Não foi examinado seu conteúdo. Faça backup SQLite consistente (API de backup ou banco fechado), inventário de sensibilidade e revisão de acesso antes de remover/migrar. A remoção em novo commit não apaga o histórico Git. Revogar credenciais eventualmente expostas. Não reescrever histórico ou apagar dados sem autorização específica.

A reorganização é incremental: não mover V3/V4 nem renomear dados nesta etapa, pois imports relativos, caminhos do núcleo compartilhado e dados existentes dependem deles. Os documentos antigos e as imagens permanecem nos caminhos originais para não quebrar referências.

## Verificação
Na pasta PROGRAMA_V1: python -m unittest discover -s testes -p teste_liberacao.py -v. O teste roda isolado, sem rede nem arquivos reais. Para teste de integração, o núcleo compartilhado e os ambientes alvo precisam estar disponíveis.
