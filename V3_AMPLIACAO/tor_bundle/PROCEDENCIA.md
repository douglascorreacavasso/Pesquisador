# Procedência do Tor embutido (baixado em 30/11/2026, com o aval "Autorizado" do doug)

- Arquivo: tor-expert-bundle-windows-x86_64-16.0.3.tar.gz (23.806.019 bytes)
- Origem: https://dist.torproject.org/torbrowser/16.0.3/ (página oficial: https://www.torproject.org/download/tor/)
- SHA-256: b70cabe2b93b5b1fd144466e42afaabe7a1a470228912657b3b5776e9cb7a9f1 (igual ao da lista assinada sha256sums-signed-build.txt)
- Assinatura da lista: boa, chave "Tor Browser Developers (signing key)", impressão digital da chave principal EF6E 286D DA85 EA2A 4BA7 DE68 4E2C 6E87 9329 8290 (subchave 022D A248 432D 2A0E 0F54 E65E 316C 1FAC D62D 07D9). A chave veio do WKD do torproject.org; a assinatura não é "certificada por terceiros" (aviso do gpg).
- Windows Defender: NÃO conferiu (MpCmdRun respondeu "Product/Feature disabled": o Defender está desativado neste PC). A confiança vem do hash + assinatura.
- O que roda: só tor\tor.exe, como CLIENTE (porta 9250), iniciado e fechado pelo Pesquisador (tor_embutido.py).
