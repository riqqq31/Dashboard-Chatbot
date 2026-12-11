"""Filter sidebar yang memengaruhi dashboard dan chatbot."""

import pandas as pd
import streamlit as st


def apply_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Tampilkan slicer Type + Kategori dan kembalikan data terfilter."""
    st.sidebar.header("Filter")
    types = sorted(df["Type"].dropna().unique().tolist())
    kategori = sorted(df["Kategori_Label"].dropna().unique().tolist())

    selected_types = st.sidebar.multiselect("Type", types, default=types)
    selected_kategori = st.sidebar.multiselect("Kategori", kategori, default=kategori)

    if not selected_types or not selected_kategori:
        st.sidebar.warning("Pilih minimal satu nilai untuk setiap filter.")
        return df.iloc[0:0].copy()

    filtered = df[
        df["Type"].isin(selected_types) & df["Kategori_Label"].isin(selected_kategori)
    ].copy()
    st.sidebar.caption(f"{len(filtered)} dari {len(df)} baris")
    return filtered
