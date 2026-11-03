"""Exemplos de operações SQL na cópia de notificações, sem alterar a tabela original."""
import sqlite3
from pathlib import Path
DB=Path(__file__).resolve().parents[1]/'data/saida/opendatasus.sqlite'
with sqlite3.connect(DB) as conn:
    conn.execute('DROP TABLE IF EXISTS NotificacoesOperacoesSQL')
    conn.execute('CREATE TABLE NotificacoesOperacoesSQL AS SELECT * FROM stg_NotificacoesSindromeGripal')
    conn.execute("""UPDATE NotificacoesOperacoesSQL SET estadoIBGE='ND'
                    WHERE estadoIBGE IS NULL OR TRIM(estadoIBGE)=''
                    OR LOWER(TRIM(estadoIBGE)) IN ('indefinida','indefinido','não informado')""")
    conn.execute("""DELETE FROM NotificacoesOperacoesSQL WHERE source_id IN (
                    SELECT source_id FROM NotificacoesOperacoesSQL
                    WHERE estadoIBGE='ND' ORDER BY source_id LIMIT 10)""")
    print('Registros restantes:',conn.execute('SELECT COUNT(*) FROM NotificacoesOperacoesSQL').fetchone()[0])
