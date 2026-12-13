# Revisão de segurança e qualidade do Pesquisador V3 (07/12/2026, Claude, infraestrutura)

Lidos: camada_busca.py (com a mudança do GDELT de 06/12), motor_pesquisa.py, tor_embutido.py, pesquisar.py, configuracao.py, testes_camada_busca.py.
Nenhum outro programa importa camada_busca/motor_pesquisa (procurei em E:\PROJETOS, D:\PROGRAMAS\MY_AI e FORJA).
NADA foi alterado no código ainda: a lista abaixo é o plano. Cada correção ganha um teste novo; as 3 baterias (46 + 18 + 25) têm de continuar passando.

## Falhas reais (podem derrubar a pesquisa inteira ou abrir brecha)
1. buscar_pagina só pega ErroRede. ValueError/UnicodeError (nome > 255 letras no SOCKS, usuário/senha longos, host com acento, caminho com acento) derrubam a pesquisa inteira. Correção: pegar qualquer exceção e virar decisao 'erro_interno', como a documentação promete.
2. Caminho com letra acentuada (ex.: /wiki/São_Paulo cru no href) faz http.client lançar UnicodeEncodeError. Correção: percent-encode do caminho e da consulta antes do pedido.
3. Nome de site com acento (IDN) quebra o cabeçalho Host. Correção: converter para punycode na classificação; nome inválido vira 'bloqueado'.
4. IPv6 com zona (fe80::1%eth0) lança ValueError em classificar_url. Correção: tirar o %zona antes de conferir.
5. Lista branca por NOME deixa o nome apontar para 127.0.0.1, 169.254.x (metadados), 0.0.0.0: um DNS mal-intencionado alcançaria os programas locais do doug (Flask sem senha). Correção: loopback, link-local, 0.0.0.0 e multicast só se o próprio IP/faixa estiver na lista branca.
6. Sem prazo total por pedido: um site que manda 1 byte a cada 29 s segura a pesquisa por horas. Correção: relógio de guarda que fecha a conexão no prazo (tempo_max_pedido, ex.: 90 s) e registra 'tempo_esgotado'.
7. Rebaixamento https -> http em redirecionamento é aceito. Correção: bloquear ('redirecionamento_bloqueado').
8. TLS: se o aperto de mão falhar, o socket cru fica aberto (vazamento). Correção: fechar no erro; fixar TLS 1.2 mínimo.
9. CONNECT do proxy HTTP aceita qualquer linha que contenha " 200". Correção: exigir "HTTP/1.x 200"; validar host sem espaço/CRLF.
10. robots_dispensado compara só o começo do texto: um prefixo sem barra final ('https://api.openverse.org') valeria para 'https://api.openverse.org.falso.com'. Correção: comparar esquema+host+porta exatos e só o caminho por prefixo.
11. robots.txt servido com tipo estranho (octet-stream etc.) faz a página nunca ser lida. Correção: ao buscar robots.txt aceitar qualquer tipo e ler como texto; cache de 24 h (RFC 9309).
12. 429/503 com Retry-After: registra mas não desacelera o site. Correção: pausa por site (até 60 s espera; acima disso o site fica em pausa nesta pesquisa: 'site_em_pausa').
13. _rota_atual não é zerada quando dá erro no meio (falta finally).
14. SOCKS: tipo de endereço desconhecido na resposta é aceito em silêncio. Correção: erro claro.

## Tor embutido
15. Conferir o SHA-256 do tor.exe antes de iniciar (fixo: a6fddb8087ece9e931b565a7289ed9e4da593c4d76db2ce16406884e83dd82b9, extraído do pacote com assinatura conferida em 30/11). Se mudar, não inicia.
16. iniciar() duas vezes abre dois Tor. Correção: se já estiver rodando, devolve o que já existe.
17. log cresce sem fim: guardar só as últimas 200 linhas.
18. torrc: acrescentar 'SocksPolicy accept 127.0.0.1, reject *'.
19. pesquisar.py: o Tor inicia fora do try; Ctrl+C durante o início deixa o tor.exe órfão. Mover para dentro do try.

## Motor e saída
20. Termos excluídos/obrigatórios casam por pedaço de palavra ('ar' exclui tudo). Correção: casar por palavra inteira.
21. Ao juntar duplicada, a lógica de acrescentar fonte está trocada (pode repetir a mesma URL). Correção: acrescenta a URL só se ainda não estiver.
22. quote(alvo) deixa '/' cru. Correção: quote(alvo, safe='').
23. pesquisar.py abre arquivos sem fechar e grava direto: usar with e gravação atômica (.tmp -> replace); limpar quebras de linha dos títulos no relatório .md.
24. Validação da configuração: chave com erro de digitação (ex.: 'onion_ligada') hoje é ignorada em silêncio; tipos errados idem; lista branca larga demais ('0.0.0.0/0') aceita. Correção: validar_config() com erro claro.
