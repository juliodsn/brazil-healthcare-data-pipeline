-- SQLite (executar depois de: python src/etl.py)
-- 1. Contagem por UF com filtro em lista de códigos IBGE (SP=35, RJ=33, MG=31)
SELECT m.Nome_UF AS UF, COUNT(*) AS Total_Notificacoes
FROM NotificacoesTratadas n
JOIN dim_Municipios m ON n.CodigoMunicipioResolvido = m.Codigo_Municipio_Completo
WHERE m.UF IN ('35','33','31')
GROUP BY m.Nome_UF ORDER BY Total_Notificacoes DESC;

-- 2. Cidades com mais de dez notificações
SELECT m.Nome_UF, m.Nome_Municipio, COUNT(*) AS Total_Notificacoes
FROM NotificacoesTratadas n
JOIN dim_Municipios m ON n.CodigoMunicipioResolvido = m.Codigo_Municipio_Completo
GROUP BY m.Nome_UF, m.Nome_Municipio
HAVING COUNT(*) > 10 ORDER BY Total_Notificacoes DESC;

-- 3. Criação da tabela somente de São Paulo (já realizada no ETL)
-- CREATE TABLE NotificacoesSaoPaulo AS
-- SELECT * FROM stg_NotificacoesSindromeGripal WHERE TRIM(estado) = 'São Paulo';

-- 4. Atualizar UF indefinida para ND (aplicar numa cópia, não nos dados originais)
-- UPDATE NotificacoesOperacoesSQL SET estadoIBGE = 'ND'
-- WHERE estadoIBGE IS NULL OR TRIM(estadoIBGE) = '' OR LOWER(TRIM(estadoIBGE)) IN ('indefinida','indefinido');

-- 5. Apagar exatamente dez registros ND (aplicar numa cópia, não nos dados originais)
-- DELETE FROM NotificacoesOperacoesSQL WHERE source_id IN (
--   SELECT source_id FROM NotificacoesOperacoesSQL WHERE estadoIBGE = 'ND' ORDER BY source_id LIMIT 10
-- );
