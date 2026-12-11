"""Load dan cleaning dataset dashboard."""

from pathlib import Path

import pandas as pd
import streamlit as st

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "hasil_powerbi.csv"
BAGIAN_UJI = "Uji"


@st.cache_data
def load_data(path: str = str(DATA_PATH)) -> pd.DataFrame:
    """Baca CSV sumber dan turunkan kolom yang dihitung di Power BI."""
    df = pd.read_csv(path)
    df["Kategori_Label"] = (
        df["Category"].map({1: "Action", 2: "Product", 3: "Inspiration"}).fillna("Lainnya")
    )
    df["Paid_Label"] = df["Paid"].map({1: "Berbayar"}).fillna("Organik")
    df["Total Interactions (bins)"] = (df["Total Interactions"] // 250) * 250
    return df


def uji_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Ambil baris evaluasi (hanya bagian Uji)."""
    return df[df["Bagian_Data"] == BAGIAN_UJI]
