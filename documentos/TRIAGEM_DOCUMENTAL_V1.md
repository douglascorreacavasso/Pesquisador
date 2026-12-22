# Pesquisador · triagem documental experimental

O motor reordena até 300 achados textuais **já registrados** na consulta. Não dispara busca, não valida alegações, não classifica pessoas, não toca em downloads, quarentena, regras de rede ou ordem padrão. Não confunde cobertura com credibilidade: uma leitura direta com hash informa a procedência técnica da leitura, não garante independência, pertinência ou veracidade.

## API opcional

No servidor local já existente, habilite explicitamente `PQ_TRIAGEM_EXPERIMENTAL=1`. Envie ao `POST /api/pq`:

```json
{"acao":"triagem_experimental","id":13}
```

```json
{"acao":"triagem_feedback","id":13,"achado":92,"grau":2,"confirmado":true}
```

Grau 0: não útil para a consulta; 1: apoio parcial; 2: material que responde diretamente. Não é uma nota de “verdade”. A marcação precisa ser deliberada: visitar, favoritar, baixar e aceitar resultados não criam rótulo. Alterar a nota substitui o rótulo do aprendizado local; reenviar uma confirmação idêntica é idempotente. Registros ficam no SQLite da pesquisa e são removidos ao apagar a pesquisa. A aula tem banco separado e **não** envia episódios ao grafo operacional.

Após confirmar fora da aula, o adaptador `aprender` existente recebe um evento reduzido ao grau e ao tipo de feedback, sem consulta, texto, título, link ou nome. O GEP compartilhado externo não é necessário para a persistência local; se estiver indisponível, a triagem não afirma que o evento foi gravado no grafo externo. GEP não é lido como verdade nem usado para criar nota de reputação por domínio.

A triagem combina BM25 (título com peso dobrado), cobertura lexical e estados de leitura em um ajuste par a par, com pesos limitados. Os pares vêm da mesma consulta; o ajuste exclui pesquisas com o mesmo conjunto de termos da consulta atual. Precisa de pelo menos três tópicos e nove pares confirmados. Sem isso, retorna BM25. Um documento sem relação lexical não recebe promoção por ter hash. Permanece desligada por padrão; não substitui pesquisa rápida, API existente ou instalador. A alternativa pode ser verificada por qualquer cliente autorizado que já acesse o servidor.

## Prova desconectada

A ferramenta usa apenas corpus próprio em domínios reservados `.invalid`, sem páginas de terceiros, chamadas externas ou pesquisa de pessoas. 8 tópicos com 64 marcações no treino; reserva de 6 tópicos e 48 documentos diferentes, rótulos congelados. Um segundo controle reutiliza os 6 tópicos somente para medir distrações sem recheio artificial de termos (48 itens), sem recalibrar o modelo; não é uma segunda confirmação independente.

| Ordenação | nDCG@3 na reserva | nDCG@3 sem repetição | Recall@3 documentos fortes sem repetição |
|---|---:|---:|---:|
| Ordem simulada de gravação¹ | 0,356 | 0,411 | 33,3% |
| Relevância lexical V4 nativa | 0,290 | **0,542** | 41,7% |
| BM25 | 0,000 | 0,306 | 33,3% |
| BM25 + cobertura fixa | 0,000 | 0,416 | 50,0% |
| Feedback aprendido | **0,629** | 0,385 | **58,3%** |

¹ A sequência original do fixture simula uma chegada fora de ordem; não é resultado de um crawler em produção. No conjunto agressivo com recheio de termos, a triagem trouxe 12/12 documentos fortes no top 3, mas nenhum no primeiro lugar; o BM25 na reserva sofre com esta construção. Sem recheio, o ranking aprendido melhora cobertura forte, mas **piora a posição** em relação aos baselines mais fortes. Portanto, não promovido. Compara ordenações para o mesmo conjunto de achados; não mede recuperação na internet, diversidade real, veracidade ou performance em outros idiomas.

```sh
cd PROGRAMA_V1
PYTHONPATH=. python experimentos/prova_triagem.py /tmp/pq-triagem.json
PYTHONPATH=. python -m unittest testes.teste_triagem testes.teste_aprendizado testes.teste_qualidade testes.teste_cobertura testes.teste_evidencias testes.teste_rapida testes.teste_historico -v
```

46 testes focais passaram. O teste percorre o dispatcher `/api/pq` do `main.py` real com SQLite real; substitui somente a classe e transporte do núcleo de desktop externo. Não houve homologação de HTTP com o lançador externo nem teste contra um GEP externo real nesta rodada. Voltar para o ranking antigo é desligar a flag; nenhum dado existente é reescrito.
