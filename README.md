# 🏥 Brazil Healthcare Data Pipeline

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas) ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite) ![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)

A reproducible batch ETL and analytics project for Brazil's 2023 influenza-like illness notifications, enriched with official IBGE municipality reference data.

## 🎯 Objective

Turn heterogeneous public healthcare records into a consistent relational dataset for geographic and demographic analysis.

## 🏗️ Architecture

```mermaid
flowchart LR
    A[OpenDataSUS CSV] --> C[Python ETL]
    B[IBGE municipality files] --> C
    C --> D[SQLite staging and enriched tables]
    C --> E[Validation summary JSON]
    D --> F[SQL queries]
    D --> G[Streamlit and Plotly dashboard]
```

## ⚙️ Implemented capabilities

- Read and consolidate CSV notification files; import IBGE Excel or CSV reference data.
- Detect duplicate files by SHA-256 and deduplicate notification IDs.
- Normalize dates, numeric fields and municipality codes.
- Enrich records by municipality code, with deterministic state/city-name fallback.
- Persist staging, municipality dimension and enriched tables, plus SQL views and indexes.
- Generate validation metrics and explore the results with an interactive dashboard.

## 📂 Repository structure

```text
src/etl.py           # Ingestion, normalization, enrichment, persistence
src/dashboard.py     # Interactive analytics
sql/                 # SQL schema, queries and operations
tests/test_etl.py     # Synthetic regression tests
requirements.txt      # Runtime dependencies
```

## 🚀 Run locally

Python 3.10+ is recommended. Create a virtual environment, then install dependencies:

```bash
python -m pip install -r requirements.txt
```

Place the source files in the following directories:

- `data/entrada/notificacoes/`: notification CSV files.
- `data/entrada/municipios/`: IBGE municipality XLS, XLSX or CSV file.

```bash
python src/etl.py
python -m streamlit run src/dashboard.py
```

The generated SQLite database and validation summary are written to `data/saida/`. Input files and generated data are not versioned.

## 🧪 Testing

```bash
python -m pip install pytest
python -m pytest -q
```

Tests use synthetic records to exercise deduplication, municipality resolution, row preservation and age groups without external datasets.

## 📊 Data sources

- [OpenDataSUS](https://opendatasus.saude.gov.br/) — public health notifications.
- [IBGE](https://www.ibge.gov.br/) — official municipality reference data.

Use aggregated results responsibly; this educational project is not a clinical or epidemiological decision system.

## 🛣️ Roadmap

- [ ] Add schema contracts, rejected-row reporting and CI.
- [ ] Introduce incremental ingestion and Parquet storage.
- [ ] Implement a PySpark/Delta Lake version on Databricks.
- [ ] Add orchestration and data-quality monitoring.

The current implementation is a local pandas/SQLite batch pipeline, not a deployed lakehouse.
