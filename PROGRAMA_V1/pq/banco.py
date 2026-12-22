# -*- coding: utf-8 -*-
"""Banco do Pesquisador V4 (sqlite, um arquivo por modo: real e aula). Claude, 02/12/2026."""
import json
import sqlite3
import threading
import time
from .transacoes import transacao, executar
from .sessoes import ESQUEMA as ESQUEMA_SESSOES
from .checkpoints import ESQUEMA as ESQUEMA_CHECKPOINTS
from .recuperacao import ESQUEMA as ESQUEMA_RECUPERACAO

ESQUEMA = """
CREATE TABLE IF NOT EXISTS pesquisas(id INTEGER PRIMARY KEY AUTOINCREMENT, alvo TEXT, quando TEXT, quero TEXT, fontes TEXT,
    segundos REAL DEFAULT 0, total INTEGER DEFAULT 0, novos INTEGER DEFAULT 0, parou_por TEXT DEFAULT '', relatorio TEXT DEFAULT '{}',
    exemplo INTEGER DEFAULT 0, nota TEXT DEFAULT '', estado TEXT DEFAULT 'pronta');
CREATE TABLE IF NOT EXISTS achados(id INTEGER PRIMARY KEY AUTOINCREMENT, pesquisa_id INTEGER, tipo TEXT, url TEXT, url_norm TEXT,
    titulo TEXT, trecho TEXT, fontes TEXT DEFAULT '[]', licenca TEXT, miniatura TEXT, dominio TEXT, relevancia REAL,
    ja_visto INTEGER DEFAULT 0, visto_em TEXT DEFAULT '', foto_site TEXT DEFAULT '', guardado INTEGER DEFAULT 0, extra TEXT DEFAULT '{}');
CREATE INDEX IF NOT EXISTS ix_ach_p ON achados(pesquisa_id);
CREATE INDEX IF NOT EXISTS ix_ach_u ON achados(url_norm);
CREATE TABLE IF NOT EXISTS dominios(host TEXT PRIMARY KEY, lidas INTEGER DEFAULT 0, no_alvo INTEGER DEFAULT 0, nota REAL DEFAULT 0, ultima TEXT);
CREATE TABLE IF NOT EXISTS fontes_aprendidas(nome TEXT PRIMARY KEY, def TEXT, criada TEXT, testes INTEGER DEFAULT 0, ok INTEGER DEFAULT 0,
    ultimo TEXT DEFAULT '', explicacao TEXT DEFAULT '', origem TEXT DEFAULT 'doug');
CREATE TABLE IF NOT EXISTS fontes_sugeridas(url TEXT PRIMARY KEY, pesquisa_id INTEGER, quando TEXT, estado TEXT DEFAULT 'nova');
CREATE TABLE IF NOT EXISTS uso_fontes(nome TEXT PRIMARY KEY, usos INTEGER DEFAULT 0, ok INTEGER DEFAULT 0, candidatos INTEGER DEFAULT 0, ultimo TEXT DEFAULT '', decisao TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS downloads(id INTEGER PRIMARY KEY AUTOINCREMENT, achado_id INTEGER, url TEXT, arquivo TEXT, sha256 TEXT, bytes INTEGER,
    tipo_declarado TEXT, tipo_real TEXT, extensao TEXT, estado TEXT, risco TEXT, analise TEXT DEFAULT '{}', quando TEXT, origem TEXT,
    licenca TEXT, segundos REAL, liberado_em TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS cfg(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS triagem_feedback(pesquisa_id INTEGER NOT NULL, achado_id INTEGER NOT NULL,
    topico TEXT NOT NULL,grau INTEGER NOT NULL CHECK(grau BETWEEN 0 AND 2),sinais TEXT NOT NULL,
    PRIMARY KEY(pesquisa_id,achado_id));
"""
JSONS = {'fontes', 'relatorio', 'extra', 'analise', 'def', 'quero'}


def agora():
    return time.strftime('%Y-%m-%d %H:%M:%S')


class Banco:
    def __init__(self, caminho):
        self.caminho = caminho
        self.trava = threading.RLock()
        self.con = sqlite3.connect(caminho, check_same_thread=False, timeout=15)
        self.con.row_factory = sqlite3.Row
        self.con.execute('PRAGMA journal_mode=WAL')
        self.con.executescript(ESQUEMA + ESQUEMA_SESSOES + ESQUEMA_CHECKPOINTS + ESQUEMA_RECUPERACAO)
        self.con.commit()

    def _lin(self, r):
        d = dict(r)
        for k in JSONS & d.keys():
            try:
                d[k] = json.loads(d[k]) if d[k] else ({} if k != 'fontes' else [])
            except Exception:
                pass
        return d

    def q(self, sql, args=()):
        with self.trava:
            return [self._lin(r) for r in self.con.execute(sql, args).fetchall()]

    def um(self, sql, args=()):
        r = self.q(sql, args)
        return r[0] if r else None

    def transacao(self):
        return transacao(self.con, self.trava)

    def x(self, sql, args=()):
        return executar(self.con, self.trava, sql, args)

    def inserir(self, tabela, d):
        d = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in d.items()}
        cols = ','.join(d)
        return self.x(f'INSERT INTO {tabela}({cols}) VALUES({",".join("?" * len(d))})', tuple(d.values()))

    def atualizar(self, tabela, ident, d, chave='id'):
        d = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in d.items()}
        self.x(f'UPDATE {tabela} SET {",".join(k + "=?" for k in d)} WHERE {chave}=?', tuple(d.values()) + (ident,))

    def cfg(self, k, padrao=None):
        r = self.um('SELECT v FROM cfg WHERE k=?', (k,))
        if not r:
            return padrao
        try:
            return json.loads(r['v'])
        except Exception:
            return padrao

    def cfg_gravar(self, k, v):
        self.x('INSERT INTO cfg(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v', (k, json.dumps(v, ensure_ascii=False)))
