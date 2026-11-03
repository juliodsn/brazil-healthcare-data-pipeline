"""ETL reproduzível dos dados de Síndrome Gripal (2023) e municípios IBGE."""
from __future__ import annotations
import argparse
import hashlib
import json
import logging
import re
import sqlite3
import unicodedata
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT_NOTIF = ROOT / 'data/entrada/notificacoes'
INPUT_MUN = ROOT / 'data/entrada/municipios'
OUTPUT = ROOT / 'data/saida'
DB = OUTPUT / 'opendatasus.sqlite'
DATE_COLS = ['dataNotificacao','dataInicioSintomas','dataEncerramento','dataPrimeiraDose','dataSegundaDose',*[f'dataColetaTeste{i}' for i in range(1,5)]]
NUMERIC_COLS = ['idade','totalTestesRealizados','codigoDosesVacina']
RENAMES = {'Código Município Completo':'Codigo_Municipio_Completo','Nome_Município':'Nome_Municipio','Nome_Mesorregião':'Nome_Mesorregiao','Nome_Microrregião':'Nome_Microrregiao'}


def load_csv(path: Path, encoding: str) -> pd.DataFrame:
    return pd.read_csv(path, sep=';', quotechar='"', dtype='string', encoding=encoding,
                       keep_default_na=False, na_values=[''], low_memory=False)


def read_municipalities(folder: Path) -> pd.DataFrame:
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in {'.xls','.xlsx','.csv'})
    if not files:
        raise FileNotFoundError(f'Inclua o arquivo de municípios .xls/.xlsx/.csv em {folder}')
    # Prioriza o arquivo original Excel quando presente.
    files.sort(key=lambda p: (p.suffix.lower() == '.csv', p.name))
    path = files[0]
    logging.info('Municípios: %s', path.name)
    if path.suffix.lower() in {'.xls','.xlsx'}:
        try:
            df = pd.read_excel(path, dtype='string', engine='xlrd' if path.suffix.lower() == '.xls' else 'openpyxl')
        except ImportError as exc:
            raise RuntimeError('Leitura do Excel requer xlrd (.xls) ou openpyxl (.xlsx). Execute: py -m pip install -r requirements.txt') from exc
    else:
        try: df = load_csv(path, 'utf-8-sig')
        except UnicodeError: df = load_csv(path, 'cp1252')
    df.columns = [str(c).strip().strip('"') for c in df.columns]
    df = df.rename(columns=RENAMES)
    required = {'Codigo_Municipio_Completo','Nome_Municipio','UF','Nome_UF'}
    if not required.issubset(df.columns):
        raise ValueError(f'Colunas IBGE ausentes: {sorted(required-set(df.columns))}')
    for col in df.columns:
        df[col] = df[col].astype('string').str.strip().str.strip('"')
    df['Codigo_Municipio_Completo'] = df['Codigo_Municipio_Completo'].str.replace(r'\.0$', '',regex=True).str.zfill(7)
    df = df[df['Codigo_Municipio_Completo'].str.fullmatch(r'\d{7}', na=False)]
    df = df.drop_duplicates('Codigo_Municipio_Completo', keep='first').reset_index(drop=True)
    return df


def read_notifications(folder: Path) -> tuple[pd.DataFrame, list[str]]:
    files = sorted(p for p in folder.rglob('*.csv') if p.is_file())
    if not files:
        raise FileNotFoundError(f'Inclua os CSVs de notificações em {folder}')
    frames, hashes, used = [], set(), []
    for path in files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in hashes:
            logging.warning('Arquivo duplicado ignorado: %s',path.name)
            continue
        hashes.add(digest)
        df = load_csv(path, 'utf-8-sig')
        df.columns = [str(c).strip().strip('"') for c in df.columns]
        if 'source_id' not in df.columns:
            logging.warning('Arquivo sem source_id ignorado: %s',path.name)
            continue
        df['arquivo_origem'] = path.name
        frames.append(df)
        used.append(path.name)
        logging.info('Arquivo %s: %s linhas',path.name,len(df))
    if not frames: raise ValueError('Nenhum CSV válido encontrado')
    df = pd.concat(frames,ignore_index=True)
    for col in df.columns:
        df[col] = df[col].astype('string').str.strip().str.strip('"')
        df[col] = df[col].replace('',pd.NA)
    for col in DATE_COLS:
        if col in df:
            df[col] = pd.to_datetime(df[col],errors='coerce',format='mixed',dayfirst=False).dt.strftime('%Y-%m-%d')
    for col in NUMERIC_COLS:
        if col in df: df[col] = pd.to_numeric(df[col],errors='coerce').astype('Int64')
    df = df.dropna(subset=['source_id']).drop_duplicates('source_id',keep='first').reset_index(drop=True)
    return df, used


def norm(value: object) -> str:
    if pd.isna(value): return ''
    return re.sub(r'\s+', ' ', ''.join(c for c in unicodedata.normalize('NFKD',str(value).casefold()) if not unicodedata.combining(c))).strip()


def create_enriched(df: pd.DataFrame, mun: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out['CodigoMunicipioResolvido'] = out['municipioIBGE'].astype('string').str.replace(r'\.0$','',regex=True).str.strip().str.zfill(7)
    out.loc[~out['CodigoMunicipioResolvido'].str.fullmatch(r'\d{7}',na=False),'CodigoMunicipioResolvido'] = pd.NA
    lookup = mun[['Codigo_Municipio_Completo','Nome_Municipio','Nome_UF','UF']].rename(columns={
        'Nome_Municipio':'MunicipioIBGE_Nome','Nome_UF':'UF_IBGE_Nome','UF':'UF_IBGE_Codigo'})
    out = out.merge(lookup,how='left',left_on='CodigoMunicipioResolvido',right_on='Codigo_Municipio_Completo',validate='many_to_one')
    # Fallback determinístico para notificações sem código IBGE: (nome da UF, município).
    # Nunca associa municípios homônimos de UFs diferentes.
    mapping = mun[['Codigo_Municipio_Completo','Nome_Municipio','Nome_UF','UF']].copy()
    mapping['_uf'] = mapping['Nome_UF'].map(norm)
    mapping['_cidade'] = mapping['Nome_Municipio'].map(norm)
    mapping = mapping.drop_duplicates(['_uf','_cidade'],keep=False)
    key_to_code = mapping.set_index(['_uf','_cidade'])['Codigo_Municipio_Completo'].to_dict()
    unresolved = out['Codigo_Municipio_Completo'].isna()
    keys = list(zip(out.loc[unresolved,'estado'].map(norm),out.loc[unresolved,'municipio'].map(norm)))
    codes = pd.Series([key_to_code.get(k) for k in keys],index=out.index[unresolved],dtype='string')
    out.loc[unresolved,'CodigoMunicipioResolvido'] = codes
    # Reconstroi o enriquecimento para os códigos recuperados por nome.
    by_code = lookup.set_index('Codigo_Municipio_Completo')
    for field in ['Codigo_Municipio_Completo','MunicipioIBGE_Nome','UF_IBGE_Nome','UF_IBGE_Codigo']:
        if field == 'Codigo_Municipio_Completo':
            out.loc[unresolved,field] = codes.where(codes.isin(by_code.index))
        else:
            out.loc[unresolved,field] = codes.map(by_code[field])
    age = pd.to_numeric(out['idade'],errors='coerce')
    out['FaixaEtaria'] = pd.cut(age,[-1,11,17,29,39,49,59,200],labels=['0-11','12-17','18-29','30-39','40-49','50-59','60+']).astype('string').fillna('Não informado')
    return out


def sql_ready(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.columns:
        if pd.api.types.is_extension_array_dtype(out[c].dtype):out[c] = out[c].astype(object)
    return out.where(pd.notna(out),None)


def run(base: Path = ROOT) -> dict:
    global INPUT_NOTIF, INPUT_MUN, OUTPUT, DB
    INPUT_NOTIF = base/'data/entrada/notificacoes'; INPUT_MUN=base/'data/entrada/municipios'
    OUTPUT=base/'data/saida'; DB=OUTPUT/'opendatasus.sqlite'
    OUTPUT.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(level=logging.INFO,format='%(levelname)s | %(message)s')
    mun=read_municipalities(INPUT_MUN)
    notif,files=read_notifications(INPUT_NOTIF)
    enriched=create_enriched(notif,mun)
    sp=notif[notif['estado'].str.casefold().eq('são paulo').fillna(False)].copy()
    ops=notif.copy()
    if 'estadoIBGE' in ops:
        missing=ops['estadoIBGE'].isna() | ops['estadoIBGE'].astype('string').str.strip().str.casefold().isin(['indefinida','indefinido','não informado','nao informado'])
        ops.loc[missing,'estadoIBGE']='ND'
        remove=ops.index[ops['estadoIBGE'].eq('ND').fillna(False)][:10]
        ops=ops.drop(index=remove).reset_index(drop=True)
    with sqlite3.connect(DB) as conn:
        sql_ready(mun).to_sql('dim_Municipios',conn,if_exists='replace',index=False,chunksize=1000)
        sql_ready(notif).to_sql('stg_NotificacoesSindromeGripal',conn,if_exists='replace',index=False,chunksize=1000)
        sql_ready(enriched).to_sql('NotificacoesTratadas',conn,if_exists='replace',index=False,chunksize=1000)
        sql_ready(sp).to_sql('NotificacoesSaoPaulo',conn,if_exists='replace',index=False,chunksize=1000)
        sql_ready(ops).to_sql('NotificacoesOperacoesSQL',conn,if_exists='replace',index=False,chunksize=1000)
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_municipio ON dim_Municipios(Codigo_Municipio_Completo)')
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_source ON stg_NotificacoesSindromeGripal(source_id)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_trat_mun ON NotificacoesTratadas(CodigoMunicipioResolvido)')
        conn.execute('CREATE VIEW IF NOT EXISTS vw_NotificacoesPowerBI AS SELECT * FROM NotificacoesTratadas')
        conn.commit()
    metrics={'arquivos_processados':files,'notificacoes':len(notif),'municipios_cadastrados':len(mun),
             'notificacoes_com_municipio_resolvido':int(enriched['Codigo_Municipio_Completo'].notna().sum()),
             'municipios_com_notificacoes':int(enriched['Codigo_Municipio_Completo'].nunique()),
             'notificacoes_estado_sao_paulo':len(sp),'registros_apos_operacoes_sql':len(ops),
             'banco':str(DB)}
    (OUTPUT/'resumo_validacao.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
    logging.info('RESUMO: %s',json.dumps(metrics,ensure_ascii=False))
    return metrics


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Carga OpenDataSUS e IBGE em SQLite')
    parser.add_argument('--projeto',type=Path,default=ROOT)
    args=parser.parse_args()
    run(args.projeto.resolve())
