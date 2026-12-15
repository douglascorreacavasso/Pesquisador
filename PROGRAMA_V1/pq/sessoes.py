"""Diário local de pesquisas iniciadas; não armazena credenciais nem retoma a rede."""
ESQUEMA = """
CREATE TABLE IF NOT EXISTS sessoes_pesquisa(
    id TEXT PRIMARY KEY, instancia TEXT NOT NULL, alvo TEXT NOT NULL,
    iniciada TEXT NOT NULL, estado TEXT NOT NULL, pesquisa_id INTEGER
);
CREATE INDEX IF NOT EXISTS ix_sessoes_estado ON sessoes_pesquisa(estado, iniciada);
"""


def iniciar(bd, ident, instancia, alvo, quando):
    bd.x('INSERT INTO sessoes_pesquisa(id,instancia,alvo,iniciada,estado) VALUES(?,?,?,?,?)',
         (ident, instancia, alvo, quando, 'iniciada'))


def concluir(bd, ident, pesquisa_id):
    # Chamado na mesma transação que grava pesquisas e achados.
    bd.x("UPDATE sessoes_pesquisa SET estado='salva', pesquisa_id=? WHERE id=? AND estado='iniciada'",
         (pesquisa_id, ident))


def falhar(bd, ident):
    # Não invalida um resultado que já foi confirmado no banco.
    bd.x("UPDATE sessoes_pesquisa SET estado='falha' WHERE id=? AND estado='iniciada'", (ident,))


def pendentes(bd, instancia):
    return bd.q("SELECT id,alvo,iniciada,estado FROM sessoes_pesquisa "
                "WHERE estado='falha' OR (estado='iniciada' AND instancia<>?) "
                "ORDER BY iniciada DESC, rowid DESC LIMIT 50", (instancia,))


def pendentes_detalhadas(bd, instancia):
    """Uma consulta: estado do checkpoint e da importação, sem carregar o JSON."""
    return bd.q("SELECT s.id,s.alvo,s.iniciada,s.estado,c.quando AS checkpoint_quando, "
                "CASE WHEN c.sessao IS NULL THEN 0 ELSE 1 END AS tem_checkpoint, "
                "CASE WHEN i.sessao IS NULL THEN 'nao_importado' "
                "WHEN p.id IS NULL THEN 'excluido' ELSE 'importado' END AS importacao, "
                "p.id AS pesquisa_recuperada "
                "FROM sessoes_pesquisa s LEFT JOIN checkpoints_pesquisa c ON c.sessao=s.id "
                "LEFT JOIN importacoes_checkpoint i ON i.sessao=s.id "
                "LEFT JOIN pesquisas p ON p.id=i.pesquisa_id "
                "WHERE s.estado='falha' OR (s.estado='iniciada' AND s.instancia<>?) "
                "ORDER BY s.iniciada DESC, s.rowid DESC LIMIT 50", (instancia,))
