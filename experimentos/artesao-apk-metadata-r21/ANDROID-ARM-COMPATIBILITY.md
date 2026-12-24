# PLAYER / Pesquisador — matriz de compatibilidade Android ARM

Auditoria de 24/12/2026. Sem iniciar máquinas virtuais, instalar software ou baixar jogo. 

## Provas locais

Windows 10 Pro, Ryzen 7 5700X x64, 31,9 GiB RAM total, 14,9 GiB livre no instante da consulta. `emulator -version`: 37.3.10.0 build 16970787. `emulator -accel-check`: código 0, WHPX 10.0.19045 disponível. Única imagem instalada: AOSP API35 default x86_64, revisão 2. Existem executáveis ARM32 e aarch64 distribuídos no SDK; o aarch64 possui Authenticode Google LLC válido. Invocação direta de --version e -accel help retornou 0xC0000135, dependência ausente: não comprova execução ARM. Nenhum boot foi tentado.
Catálogo XML oficial do SDK, HTTP 200: sete imagens AOSP default arm64-v8a API30–36. API35 rev2 tem 769.099.654 bytes. Esta é apenas evidência de publicação, não de funcionamento no host.

## Alternativas e limites

| Caminho | Compatibilidade e limite | Próximo passo |
|---|---|---|
| Android Emulator AOSP x86_64 existente | Ambiente real testado em APK autoral; sem ARM confirmado | manter intacto |
| Android SDK AOSP ARM64 | imagem oficial disponível e executável assinado; x64 não acelera VM ARM; boot não provado | somente desenvolvimento Android permitido, depois de Unity e avaliação de custo |
| Google APIs/Play com tradução oficial | Google documenta tradução ARM em imagens específicas; uso limitado a desenvolvimento/depuração | não extrair/redistribuir tradução; elegibilidade e ABI precisam ser comprovadas |
| BlueStacks 5 | ABI ARM32/ARM64/x86, APK/XAPK local e ADB documentados; termos pessoal/não comercial; não instalado | apenas com autorização e finalidade compatível; não embutir binários |
| QEMU TCG | emulação de CPU ARM em x64/Windows documentada; falta imagem/stack Android homologado | opção experimental cara, não usar ROM improvisada |
| Cuttlefish ARM Linux | AOSP ARM64 oficial, KVM, ADB e visor web; exige host Linux ARM64 e /dev/kvm | melhor opção aberta se houver host ARM autorizado, testar primeiro APK autoral |
| Genymotion Desktop | Windows x64, tradução ARM não universal; serviço e termos/conta | não selecionar nesta rodada |

## Gate de implantação

Criar interface de backend independente no PLAYER, com preflight real: arquitetura host, ABI do convidado e lista 32/64, API, suporte GPU, ADB local isolado, ausência de login, teardown e limite de RAM/CPU. Exigir teste de APK próprio com biblioteca JNI ARM64 e ARMv7 separadas antes de qualquer app de terceiros; testar tela, gesto e instalação/desinstalação. Não confundir simulador x86 validado com capacidade ARM. Sem alterar o runtime produtivo.
APK de terceiro continua exigindo origem autorizada, assinatura criptográfica validada, package, versão, ABI/API, completude de splits e direitos de uso. A ficha Slime ARM não satisfaz x86_64. Zero de 16 APKs validados, baixados ou instalados.

## Fontes oficiais

- [Aceleração Android Emulator](https://developer.android.com/studio/run/emulator-acceleration)
- [Google documentação de tradução](https://android-developers.googleblog.com/2020/03/run-arm-apps-on-android-emulator.html)
- [Termos Android SDK](https://developer.android.com/studio/terms)
- [Catálogo AOSP XML](https://dl.google.com/android/repository/sys-img/android/sys-img2-3.xml)
- [BlueStacks ABIs](https://support.bluestacks.com/hc/en-us/articles/360058929011-What-is-Application-Binary-Interface-ABI-in-BlueStacks-5), [APK/XAPK](https://support.bluestacks.com/hc/en-us/articles/360057712191-How-to-install-an-app-from-the-BlueStacks-Store-Play-Store-or-using-an-APK-on-BlueStacks-5), [ADB](https://support.bluestacks.com/hc/en-us/articles/23925869130381-How-to-enable-Android-Debug-Bridge-on-BlueStacks-5), [termos](https://www.bluestacks.com/terms-and-privacy.html)
- [QEMU ARM](https://www.qemu.org/docs/master/system/target-arm.html), [TCG](https://www.qemu.org/docs/master/about/emulation.html)
- [Cuttlefish AOSP](https://source.android.com/docs/devices/cuttlefish/get-started)
- [Genymotion apps](https://docs.genymotion.com/usage/desktop/install_apps/)
