"""KPI dashboard (terjemahan measure DAX ke pandas)."""

from __future__ import annotations

import math

import pandas as pd

from .data import BAGIAN_UJI


def page_metrics(df: pd.DataFrame) -> dict[str, float]:
    """KPI halaman 1 pada data terfilter."""
    if df.empty:
        return {
            "total": math.nan,
            "average": math.nan,
            "max": math.nan,
            "count": 0,
        }
    interactions = df["Total Interactions"]
    return {
        "total": float(interactions.sum()),
        "average": float(interactions.mean()),
        "max": float(interactions.max()),
        "count": int(len(df)),
    }


def evaluation_metrics(df: pd.DataFrame) -> dict[str, float]:
    """MAE/RMSE/MAPE/R2, selalu dihitung pada subset Uji (seperti DAX)."""
    uji = df[df["Bagian_Data"] == BAGIAN_UJI].dropna(
        subset=["Aktual", "Prediksi", "Error_Absolut"]
    )
    if uji.empty:
        return {"mae": math.nan, "rmse": math.nan, "mape": math.nan, "r2": math.nan}

    error = uji["Aktual"] - uji["Prediksi"]
    mae = float(uji["Error_Absolut"].mean())
    rmse = float((error**2).mean() ** 0.5)

    nonzero = uji[uji["Aktual"] != 0]
    mape = (
        float((nonzero["Aktual"] - nonzero["Prediksi"]).abs().div(nonzero["Aktual"]).mean())
        if not nonzero.empty
        else math.nan
    )

    sse = float((error**2).sum())
    sst = float(((uji["Aktual"] - uji["Aktual"].mean()) ** 2).sum())
    r2 = float(1 - sse / sst) if sst else math.nan

    return {"mae": mae, "rmse": rmse, "mape": mape, "r2": r2}


_TRANSLATE = str.maketrans({",": ".", ".": ","})


def fmt_int(value: float) -> str:
    """Format bilangan bulat: 41250 -> 41.250."""
    if pd.isna(value):
        return "–"
    return f"{value:,.0f}".translate(_TRANSLATE)


def fmt_decimal(value: float, digits: int = 3) -> str:
    """Format desimal dengan pemisah Indonesia."""
    if pd.isna(value):
        return "–"
    return f"{value:,.{digits}f}".translate(_TRANSLATE)


def fmt_percent(value: float, digits: int = 2) -> str:
    """Format rasio sebagai persen: 2.0084 -> 200,84%."""
    if pd.isna(value):
        return "–"
    return f"{value * 100:,.{digits}f}%".translate(_TRANSLATE)
