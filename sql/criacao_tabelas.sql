-- DDL conceitual dos campos-chave; a carga Python cria automaticamente todas
-- as colunas dos CSVs de origem, mantendo integralmente o esquema observado.
-- Este script documenta as chaves relacionais da solução.
CREATE TABLE IF NOT EXISTS dim_Municipios (
    Codigo_Municipio_Completo TEXT PRIMARY KEY,
    UF TEXT,
    Nome_UF TEXT,
    Nome_Municipio TEXT
);
CREATE TABLE IF NOT EXISTS stg_NotificacoesSindromeGripal (
    source_id TEXT PRIMARY KEY,
    estado TEXT,
    estadoIBGE TEXT,
    municipio TEXT,
    municipioIBGE TEXT,
    dataNotificacao TEXT,
    idade INTEGER
);
CREATE TABLE IF NOT EXISTS NotificacoesTratadas (
    source_id TEXT PRIMARY KEY,
    CodigoMunicipioResolvido TEXT,
    FaixaEtaria TEXT,
    FOREIGN KEY (CodigoMunicipioResolvido) REFERENCES dim_Municipios(Codigo_Municipio_Completo)
);
-- Não executar este DDL simplificado antes do ETL: é uma referência dos campos-chave.
