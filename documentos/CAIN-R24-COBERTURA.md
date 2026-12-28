# Pesquisador V4.0.1-cain-r24 — candidato local

A pesquisa normal não é repetida. Após conclusão bem-sucedida do fluxo que já
existe, se a cobertura documental textual não estiver completa (incluindo ausência
de achados), CAIN R24 real propõe passos abstratos de revisão: revisar escopo
ou inventário de material local, inspecionar metadados disponíveis, registrar
trechos ausentes ou sugerir solicitar cópia autorizada, sempre seguido de revisão
humana. Nada é executado: nenhuma busca, conexão externa, Tor, URL, download,
mudança de permissões ou solicitação a terceiros. Não afirma veracidade,
independência ou material recuperado; cobertura original, hashes e achados são
preservados. Pesquisa cancelada, sem documentos ou com cobertura plena não usa CAIN
(sem documentos com objetivo textual explícito aciona plano de escopo, não execução).
A interface mostra os passos no resumo da pesquisa e o retorno rápido inclui o plano.

Motor CAIN R24 com SHA-256 de upstream, processo Node 22+ local recebe somente
categorias abstratas; verificação independente dos passos permitidos pelo receptor.
Memória separada cain24-revisao.sqlite guarda recibos de planos estruturalmente
verificados e grafo autêntico R17 incluído na base R24; não confunde verificação do
plano com sucesso de pesquisa. Ordenação futura influenciada pelos pesos locais,
sem fundir redes/grafos. Modo Aula calcula exemplo sem persistir CAIN. Fallback se
Node ou banco indisponível, relatório normal continua. Sem treino neural novo.

Provas locais em fixtures fictícios: 5 testes CAIN + 8 regressões de cobertura,
4 categorias com 2 alternativas cada, sem mutação, sem URL no plano, abstenção em
cancelamento e cobertura completa, fallback, dedup/isolamento. Launcher real
main.py --autoteste-cain arquivo-novo.json executa prova offline sem dados reais.
Métodos reais Pesquisador._guardar e a_pesquisa testados com Banco SQLite em pasta
temporária, rede negada e GEP não inicializado; 2 propostas persistidas em base
CAIN separada, Modo Aula não as incrementa, cobertura original sem_leitura=1.
Sintaxe JS aprovada. Sem teste de GUI física ou sites.

Candidato baseado no GitHub fe2e25e; versão QA desktop de 24/12 possui fontes
diferentes e foi preservada. Não houve instalação registrada localizada e não foi
promovido o candidato. O núcleo comum externo existente não foi alterado.
