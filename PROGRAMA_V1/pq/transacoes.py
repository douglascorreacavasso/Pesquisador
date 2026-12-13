"""Transações SQLite reentrantes e gravações isoladas, sem mudar o esquema."""
from contextlib import contextmanager
from uuid import uuid4


@contextmanager
def transacao(con, trava):
    with trava:
        nome = 'pq_' + uuid4().hex
        con.execute('SAVEPOINT ' + nome)
        try:
            yield
            con.execute('RELEASE SAVEPOINT ' + nome)
        except BaseException:
            con.execute('ROLLBACK TO SAVEPOINT ' + nome)
            con.execute('RELEASE SAVEPOINT ' + nome)
            raise


def executar(con, trava, sql, args=()):
    with trava:
        propria = not con.in_transaction
        try:
            cursor = con.execute(sql, args)
            if propria:
                con.commit()
            return cursor.lastrowid
        except BaseException:
            if propria:
                con.rollback()
            raise
