"""Aprendizado auxiliar após a gravação definitiva da pesquisa."""
import logging


def registrar(aprender, alvo, dominios, avisar=None):
    try:
        relevantes = [h for h, v in dominios.items() if v.get('no_alvo')][:12]
        nos = [('alvo:' + alvo[:60], alvo, 'pesquisa')]
        nos.extend(('dominio:' + h, h, 'fontes') for h in relevantes)
        ligacoes = [(0, i, 'usa') for i in range(1, len(nos))]
        aprender('pesquisa: ' + alvo, nos, ligacoes)
        return True
    except Exception as e:
        mensagem = 'Pesquisa salva; aprendizado auxiliar indisponível (' + type(e).__name__ + ').'
        logging.getLogger(__name__).warning(mensagem)
        if avisar is not None:
            try:
                avisar(mensagem)
            except Exception:
                logging.getLogger(__name__).warning('Não foi possível exibir o aviso de aprendizado.')
        return False
