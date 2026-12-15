"""Synthetic regression tests: no external healthcare datasets required."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from etl import read_municipalities, read_notifications, create_enriched


@pytest.fixture
def source_files(tmp_path):
    municipalities = tmp_path / "municipalities"
    notifications = tmp_path / "notifications"
    municipalities.mkdir()
    notifications.mkdir()
    pd.DataFrame([
        {"Codigo_Municipio_Completo": "3550308", "Nome_Municipio": "São Paulo", "UF": "35", "Nome_UF": "São Paulo"},
        {"Codigo_Municipio_Completo": "3304557", "Nome_Municipio": "Rio de Janeiro", "UF": "33", "Nome_UF": "Rio de Janeiro"},
    ]).to_csv(municipalities / "municipalities.csv", sep=";", index=False)
    rows = [
        {"source_id": "synthetic-1", "municipioIBGE": "3550308", "estado": "São Paulo", "municipio": "São Paulo", "idade": "25"},
        {"source_id": "synthetic-2", "municipioIBGE": "", "estado": "Rio de Janeiro", "municipio": "Rio de Janeiro", "idade": "65"},
        {"source_id": "synthetic-3", "municipioIBGE": "", "estado": "São Paulo", "municipio": "Unknown", "idade": ""},
        {"source_id": "synthetic-1", "municipioIBGE": "3550308", "estado": "São Paulo", "municipio": "São Paulo", "idade": "25"},
    ]
    path = notifications / "notifications.csv"
    pd.DataFrame(rows).to_csv(path, sep=";", index=False)
    (notifications / "duplicate.csv").write_bytes(path.read_bytes())
    return municipalities, notifications


def test_municipality_codes_are_unique(source_files):
    df = read_municipalities(source_files[0])
    assert df["Codigo_Municipio_Completo"].is_unique
    assert df["Codigo_Municipio_Completo"].str.fullmatch(r"\d{7}").all()


def test_notification_ids_are_unique(source_files):
    df, files = read_notifications(source_files[1])
    assert df["source_id"].is_unique
    assert df["source_id"].notna().all()
    assert len(df) == 3
    assert len(files) == 1


def test_enrichment_preserves_rows(source_files):
    df, _ = read_notifications(source_files[1])
    mun = read_municipalities(source_files[0])
    enriched = create_enriched(df, mun)
    assert len(enriched) == len(df)
    assert enriched["source_id"].is_unique


def test_enrichment_resolves_codes_and_fallback(source_files):
    df, _ = read_notifications(source_files[1])
    mun = read_municipalities(source_files[0])
    enriched = create_enriched(df, mun).set_index("source_id")
    assert enriched.loc["synthetic-1", "Codigo_Municipio_Completo"] == "3550308"
    assert enriched.loc["synthetic-2", "Codigo_Municipio_Completo"] == "3304557"
    assert pd.isna(enriched.loc["synthetic-3", "Codigo_Municipio_Completo"])
    assert enriched.loc["synthetic-1", "FaixaEtaria"] == "18-29"
    assert enriched.loc["synthetic-2", "FaixaEtaria"] == "60+"
    assert enriched.loc["synthetic-3", "FaixaEtaria"] == "Não informado"
