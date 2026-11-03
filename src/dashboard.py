"""Dashboard interativo Streamlit + Plotly. Execute: streamlit run src/dashboard.py"""
from pathlib import Path
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'data/saida/opendatasus.sqlite'
st.set_page_config(page_title='Síndrome Gripal | 2023',page_icon='🩺',layout='wide')
st.title('Síndrome Gripal | 2023')
st.caption('Análise das notificações do OpenDataSUS enriquecidas com a base de municípios do IBGE')
if not DB.exists():
    st.error('Banco não encontrado. Execute primeiro: python src/etl.py')
    st.stop()

@st.cache_data

def load_data(mtime:float):
    with sqlite3.connect(DB) as conn:
        return pd.read_sql_query('''SELECT source_id, estado, estadoIBGE, municipio, municipioIBGE,
        CodigoMunicipioResolvido, MunicipioIBGE_Nome, UF_IBGE_Nome, UF_IBGE_Codigo,
        sexo, classificacaoFinal, FaixaEtaria, idade, dataNotificacao
        FROM NotificacoesTratadas''',conn)

df=load_data(DB.stat().st_mtime)
df['UF']=df['UF_IBGE_Nome'].fillna(df['estado']).fillna('Não informado')
df['Cidade']=df['MunicipioIBGE_Nome'].fillna(df['municipio']).fillna('Não informado')
st.sidebar.header('Filtros')
ufs=sorted(df['UF'].dropna().unique().tolist())
uf_selected=st.sidebar.multiselect('UF',ufs,default=[])
if uf_selected:df=df[df['UF'].isin(uf_selected)]
cities=sorted(df['Cidade'].dropna().unique().tolist())
city_selected=st.sidebar.multiselect('Município',cities,default=[])
if city_selected:df=df[df['Cidade'].isin(city_selected)]
sexo_selected=st.sidebar.multiselect('Sexo',sorted(df['sexo'].dropna().unique().tolist()))
if sexo_selected:df=df[df['sexo'].isin(sexo_selected)]
classification_selected=st.sidebar.multiselect('Classificação final',sorted(df['classificacaoFinal'].dropna().unique().tolist()))
if classification_selected:df=df[df['classificacaoFinal'].isin(classification_selected)]

k1,k2,k3=st.columns(3)
k1.metric('Total de notificações',f'{len(df):,}'.replace(',','.'))
k2.metric('Municípios com notificações',f'{df["CodigoMunicipioResolvido"].nunique():,}'.replace(',','.'))
k3.metric('UFs representadas',df['UF'].nunique())

left,right=st.columns(2)
with left:
    st.subheader('Notificações por UF')
    uf_counts=df.groupby('UF',dropna=False).size().reset_index(name='Notificações').sort_values('Notificações',ascending=False)
    st.plotly_chart(px.bar(uf_counts,x='Notificações',y='UF',orientation='h',title='Distribuição por UF').update_layout(yaxis={'categoryorder':'total ascending'}),use_container_width=True)
with right:
    st.subheader('Municípios com mais notificações')
    city_counts=df.groupby(['UF','Cidade'],dropna=False).size().nlargest(15).reset_index(name='Notificações')
    city_counts['Local']=city_counts['Cidade']+' / '+city_counts['UF']
    st.plotly_chart(px.bar(city_counts,x='Notificações',y='Local',orientation='h').update_layout(yaxis={'categoryorder':'total ascending'}),use_container_width=True)

st.subheader('Análise dinâmica por dimensão')
dimensions={'Classificação final':'classificacaoFinal','Sexo':'sexo','Faixa etária':'FaixaEtaria','UF':'UF','Município':'Cidade'}
choice=st.selectbox('Parâmetro de análise',list(dimensions))
col=dimensions[choice]
counts=df[col].fillna('Não informado').value_counts().head(25).reset_index()
counts.columns=[choice,'Notificações']
st.plotly_chart(px.bar(counts,x=choice,y='Notificações',title=f'Notificações por {choice.lower()}'),use_container_width=True)

st.subheader('Hierarquia geográfica: UF → Município')
geo=df.groupby(['UF','Cidade'],dropna=False).size().reset_index(name='Notificações')
st.dataframe(geo.sort_values(['UF','Notificações'],ascending=[True,False]),hide_index=True,use_container_width=True)
st.caption('Contagens representam notificações, não casos confirmados; filtros são aplicados a todos os indicadores.')
