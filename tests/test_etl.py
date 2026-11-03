import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from etl import read_municipalities,read_notifications,create_enriched,ROOT

def test_municipality_codes_are_unique():
    df=read_municipalities(ROOT/'data/entrada/municipios')
    assert df['Codigo_Municipio_Completo'].is_unique
    assert df['Codigo_Municipio_Completo'].str.fullmatch(r'\d{7}').all()

def test_notification_ids_are_unique():
    df,_=read_notifications(ROOT/'data/entrada/notificacoes')
    assert df['source_id'].is_unique
    assert df['source_id'].notna().all()

def test_enrichment_preserves_rows():
    df,_=read_notifications(ROOT/'data/entrada/notificacoes')
    mun=read_municipalities(ROOT/'data/entrada/municipios')
    assert len(create_enriched(df,mun))==len(df)
