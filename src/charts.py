"""Visual dashboard (Plotly Express)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

TOP_ERROR_COLUMNS = [
    "ID_Baris_UTS",
    "Type",
    "Kategori_Label",
    "Aktual",
    "Prediksi",
    "Error_Absolut",
]


def _style(fig: go.Figure, title: str, height: int = 330) -> go.Figure:
    fig.update_layout(
        title={"text": title, "x": 0.5, "xanchor": "center"},
        margin={"l": 10, "r": 10, "t": 55, "b": 10},
        height=height,
        separators=",.",
    )
    return fig


def interaction_histogram(df: pd.DataFrame) -> go.Figure:
    """Distribusi jumlah baris per bin interaksi, urut count desc."""
    counts = (
        df["Total Interactions (bins)"]
        .value_counts()
        .rename_axis("bins")
        .reset_index(name="jumlah")
    )
    counts = counts.sort_values(
        ["jumlah", "bins"], ascending=[False, True], kind="stable"
    )
    counts["bins"] = counts["bins"].astype("int64").astype(str)

    fig = px.bar(counts, x="bins", y="jumlah")
    fig.update_xaxes(type="category", title_text="Total Interactions (bins)")
    fig.update_yaxes(title_text="Jumlah")
    return _style(fig, "Distribusi Interaksi")


def type_donut(df: pd.DataFrame) -> go.Figure:
    """Komposisi jumlah posting per Type."""
    counts = df["Type"].value_counts().rename_axis("Type").reset_index(name="jumlah")
    counts = counts.sort_values("jumlah", ascending=False, kind="stable")

    fig = px.pie(
        counts,
        names="Type",
        values="jumlah",
        hole=0.45,
        category_orders={"Type": counts["Type"].tolist()},
    )
    fig.update_traces(textinfo="percent")
    return _style(fig, "Komposisi format konten")


def avg_by_category(df: pd.DataFrame) -> go.Figure:
    """Rata-rata interaksi per Kategori, urut kategori ascending."""
    agg = df.groupby("Kategori_Label", as_index=False)["Total Interactions"].mean()
    agg = agg.sort_values("Kategori_Label", ascending=True)

    fig = px.bar(agg, x="Total Interactions", y="Kategori_Label", orientation="h")
    fig.update_xaxes(title_text="Rata-rata Total Interactions")
    fig.update_yaxes(categoryorder="category ascending", autorange="reversed", title_text=None)
    return _style(fig, "Rata-rata interaksi per Kategori")


def paid_comparison(df: pd.DataFrame) -> go.Figure:
    """Rata-rata interaksi per Paid_Label, urut rata-rata desc."""
    agg = df.groupby("Paid_Label", as_index=False)["Total Interactions"].mean()
    agg = agg.sort_values("Total Interactions", ascending=False)

    fig = px.bar(
        agg,
        x="Paid_Label",
        y="Total Interactions",
        category_orders={"Paid_Label": agg["Paid_Label"].tolist()},
    )
    fig.update_xaxes(title_text=None)
    fig.update_yaxes(title_text="Rata-rata Total Interactions")
    return _style(fig, "Perbandingan Marketing")


def actual_vs_predicted(df_uji: pd.DataFrame) -> go.Figure:
    """Scatter Aktual vs Prediksi untuk baris Uji."""
    fig = px.scatter(
        df_uji,
        x="Aktual",
        y="Prediksi",
        hover_name="ID_Baris_UTS",
        hover_data=["Type", "Kategori_Label"],
        opacity=0.75,
    )
    fig.update_xaxes(title_text="Aktual")
    fig.update_yaxes(title_text="Prediksi")
    return _style(fig, "Scatter Plot Perbandingan Aktual VS Prediksi")


def top_errors_table(df_uji: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """N baris dengan Error_Absolut terbesar."""
    return df_uji.nlargest(n, "Error_Absolut")[TOP_ERROR_COLUMNS]
