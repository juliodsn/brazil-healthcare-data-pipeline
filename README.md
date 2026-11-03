# OpenDataSUS | Análise de Síndrome Gripal

Projeto de engenharia e análise de dados desenvolvido em Python para processamento de notificações de Síndrome Gripal disponibilizadas pelo OpenDataSUS, com enriquecimento geográfico a partir da base de municípios do IBGE.

A solução contempla um pipeline ETL com pandas, persistência em SQLite, consultas SQL e um dashboard interativo desenvolvido com Streamlit e Plotly.

## Tecnologias

- Python e pandas
- SQLite e SQL
- Streamlit e Plotly
- Dados públicos do OpenDataSUS e IBGE

## Funcionalidades

- Leitura e consolidação de arquivos CSV
- Importação de municípios a partir de arquivo Excel
- Tratamento, padronização e enriquecimento de dados
- Persistência dos resultados em banco relacional
- Consultas e agregações SQL
- Visualização interativa por estado e município

## Execução

Instale as dependências:

```powershell
py -m pip install -r requirements.txt
```

Disponibilize os arquivos de entrada nos diretórios esperados pelo ETL e execute:

```powershell
py src/etl.py
```

Para iniciar o dashboard:

```powershell
py -m streamlit run src/dashboard.py
```

Os arquivos de entrada e o banco gerado não são versionados neste repositório. Consulte as fontes oficiais do OpenDataSUS e do IBGE para obter os dados necessários.
