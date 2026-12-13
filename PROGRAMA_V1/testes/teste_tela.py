# -*- coding: utf-8 -*-
"""Teste da tela como usuário (Playwright, Chromium): splash, tutorial obrigatório até o fim, balões, todas as abas,
clicar em TODOS os botões visíveis de cada aba (menos os que apagam), modo aula (entrar, fazer, sair) e celular.
Uso: python teste_tela.py URL PASTA_PRINTS [abas separadas por vírgula]
Claude, 02/12/2026 (mesmo arquivo nos três programas: Pesquisador, CMP e Marketing)."""
import json
import os
import sys
import time
from playwright.sync_api import sync_playwright

URL, PRINTS = sys.argv[1], sys.argv[2]
ABAS = sys.argv[3].split(',') if len(sys.argv) > 3 else []
os.makedirs(PRINTS, exist_ok=True)
PULAR = ('apagar', 'Apagar', '🗑', 'Excluir', 'Padrão', 'Restaurar', 'Sair')
erros, falhas, resultado = [], [], {}


def clicar_tudo(pg, aba):
    feitos, n = set(), 0
    for rodada in range(2):
        bts = pg.locator(f'#aba-{aba} button:visible, #aba-{aba} a.bt:visible')
        for i in range(bts.count()):
            b = bts.nth(i)
            try:
                txt = (b.inner_text(timeout=500) or '').strip()
                chave = txt + '|' + (b.get_attribute('data-dica') or '')
                if chave in feitos or any(p in txt for p in PULAR) or b.is_disabled():
                    continue
                if b.evaluate('e => e.tagName') == 'A' and (b.get_attribute('target') == '_blank'):
                    feitos.add(chave)
                    continue
                feitos.add(chave)
                pg.once('dialog', lambda d: d.dismiss())
                b.click(timeout=2500)
                n += 1
                pg.wait_for_timeout(250)
                if pg.locator('#modal:not([hidden])').count():
                    pg.click('#modal-fechar')
                if pg.locator('.pd-aulas-fundo').count():
                    pg.click('#pd-fechar-aulas')
                if pg.locator('#pd-inicio:not([hidden])').count():
                    pg.click('#pd-bt-entrar')
                if pg.locator('.tour-capa').count():
                    pg.keyboard.press('Escape')
                pg.click(f'[data-aba="{aba}"]', timeout=2000)
            except Exception as e:
                falhas.append(f'{aba}: botão "{txt[:30]}" -> {str(e)[:120]}')
    return n


with sync_playwright() as p:
    nav = p.chromium.launch()
    pg = nav.new_page(viewport={'width': 1366, 'height': 860})
    pg.on('console', lambda m: m.type == 'error' and erros.append(m.text[:200]))
    pg.on('pageerror', lambda e: erros.append('JS: ' + str(e)[:200]))
    pg.on('response', lambda r: r.status >= 500 and erros.append(f'{r.status} {r.url}'))
    pg.goto(URL)
    pg.wait_for_selector('.pd-splash', timeout=5000)
    resultado['splash'] = True
    pg.wait_for_selector('.tour-bal', timeout=15000)
    passos = 0
    while pg.locator('.tour-bal').count() and passos < 60:
        pg.locator('.tour-bal button.principal').click()
        passos += 1
        pg.wait_for_timeout(350)
    resultado['tutorial_passos'] = passos
    pg.wait_for_selector('#pd-inicio:not([hidden])', timeout=8000)
    pg.screenshot(path=os.path.join(PRINTS, '01_inicio.png'))
    resultado['recentes'] = pg.locator('#pd-rec li').count()
    pg.click('#pd-bt-entrar')
    pg.reload()
    pg.wait_for_timeout(2600)
    resultado['tutorial_nao_volta'] = pg.locator('.tour-bal').count() == 0
    if pg.locator('#pd-inicio:not([hidden])').count():
        pg.click('#pd-bt-entrar')
    # balão de dica
    pg.hover('#abas button >> nth=1')
    pg.wait_for_timeout(600)
    resultado['balao'] = pg.locator('.pd-dica.ver').inner_text()[:60]
    abas = ABAS or [b.get_attribute('data-aba') for b in pg.locator('#abas button').all()]
    sem_dica = pg.evaluate("""() => [...document.querySelectorAll('button,a.bt,input,select')].filter(e => e.offsetParent && !e.dataset.dica && !e.closest('[data-dica]') && !e.closest('label') && e.type!=='hidden').map(e => (e.id||e.textContent||e.placeholder||'').trim().slice(0,30))""")
    resultado['sem_dica_na_tela_inicial'] = sem_dica[:20]
    cliques = {}
    for a in abas:
        pg.click(f'[data-aba="{a}"]')
        pg.wait_for_timeout(700)
        pg.screenshot(path=os.path.join(PRINTS, f'aba_{a}.png'), full_page=False)
        cliques[a] = clicar_tudo(pg, a)
    resultado['cliques'] = cliques
    # modo aula
    pg.click('#bt-aulas')
    pg.wait_for_selector('.pd-aulas')
    resultado['aulas'] = pg.locator('.pd-aula').count()
    pg.locator('.pd-aula button').first.click()
    pg.wait_for_timeout(800)
    resultado['em_aula'] = pg.evaluate('Padrao.emAula()')
    pg.screenshot(path=os.path.join(PRINTS, '20_aula.png'))
    pg.click('#pd-hud-aulas')
    pg.wait_for_selector('.pd-aulas')
    pg.locator('.pd-aula button').last.click()          # pular para a última aula
    pg.wait_for_timeout(600)
    resultado['pulou_para'] = pg.locator('#pd-hud').inner_text()[:80]
    pg.click('#pd-hud-sair')
    pg.wait_for_timeout(800)
    resultado['saiu_da_aula'] = not pg.evaluate('Padrao.emAula()')
    # celular
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.wait_for_timeout(500)
    resultado['rolagem_horizontal_celular'] = pg.evaluate('document.documentElement.scrollWidth > innerWidth + 2')
    pg.screenshot(path=os.path.join(PRINTS, '30_celular.png'))
    nav.close()

resultado['erros_console'] = erros[:30]
resultado['falhas_clique'] = falhas[:30]
print(json.dumps(resultado, ensure_ascii=False, indent=1))
