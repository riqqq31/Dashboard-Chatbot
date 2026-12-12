"""Entry point dashboard + chatbot."""

from __future__ import annotations

import streamlit as st

from src.charts import (
    actual_vs_predicted,
    avg_by_category,
    interaction_histogram,
    paid_comparison,
    top_errors_table,
    type_donut,
)
from src.chatbot import ui as chatbot_ui
from src.data import load_data, uji_rows
from src.filters import apply_sidebar_filters
from src.metrics import (
    evaluation_metrics,
    fmt_decimal,
    fmt_int,
    fmt_percent,
    page_metrics,
)

st.set_page_config(page_title="Dashboard Facebook 2014", layout="wide")

try:
    df = load_data()
except FileNotFoundError:
    st.error("Dataset `data/hasil_powerbi.csv` tidak ditemukan.")
    st.stop()

filtered = apply_sidebar_filters(df)

# Tab aktif tidak boleh diubah setelah widget tab dibuat, jadi permintaan
# pindah halaman dari chatbot dipindahkan ke state tab sebelum st.tabs().
if "pending_tab" in st.session_state:
    st.session_state["main_tabs"] = st.session_state.pop("pending_tab")

main_col, chat_col = st.columns([3, 1], gap="large")

with main_col:
    tab_dashboard, tab_evaluation = st.tabs(
        ["Dashboard 1", "Evaluasi XGBoost"],
        key="main_tabs",
        default="Dashboard 1",
        on_change="rerun",
    )

    with tab_dashboard:
        st.title("Dashboard Metrik Facebook 2014")

        page = page_metrics(filtered)
        evaluation = evaluation_metrics(filtered)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Interaksi", fmt_int(page["total"]), border=True)
        col2.metric("Rata-rata Interaksi", fmt_decimal(page["average"], 2), border=True)
        col3.metric("Interaksi Maksimum", fmt_int(page["max"]), border=True)
        col4.metric(
            "R2",
            fmt_decimal(evaluation["r2"], 3),
            help="Measure R2 selalu dihitung pada baris Uji.",
            border=True,
        )

        if filtered.empty:
            st.info("Tidak ada data untuk filter ini.")
        else:
            row1 = st.columns([482, 458, 692])
            with row1[0]:
                st.plotly_chart(interaction_histogram(filtered), key="chart_histogram")
            with row1[1]:
                st.plotly_chart(type_donut(filtered), key="chart_donut")
            with row1[2]:
                st.plotly_chart(avg_by_category(filtered), key="chart_kategori")

            row2 = st.columns([482, 458, 692])
            with row2[2]:
                st.plotly_chart(paid_comparison(filtered), key="chart_paid")

    with tab_evaluation:
        evaluation = evaluation_metrics(filtered)
        uji = uji_rows(filtered)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("MAE", fmt_decimal(evaluation["mae"], 3), border=True)
        col2.metric("RMSE", fmt_decimal(evaluation["rmse"], 2), border=True)
        col3.metric("MAPE", fmt_percent(evaluation["mape"]), border=True)
        col4.metric("R2", fmt_decimal(evaluation["r2"], 3), border=True)

        if uji.empty:
            st.info("Tidak ada baris Uji untuk filter ini.")
        else:
            left, right = st.columns([385, 510])
            with left:
                st.plotly_chart(actual_vs_predicted(uji), key="chart_scatter")
            with right:
                st.subheader("Top 10 Dengan Error Absolut Terbesar")
                st.dataframe(
                    top_errors_table(uji).round(3),
                    hide_index=True,
                )

with chat_col:
    with st.container(border=True):
        chatbot_ui.render(filtered, df)
