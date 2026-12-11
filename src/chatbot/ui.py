"""Chat UI Streamlit."""

from __future__ import annotations

from typing import Callable

import pandas as pd
import streamlit as st

from .context import TOOL_SPECS, build_system_prompt, execute_tool
from .provider import LLMProvider, provider_from_secrets

MAX_TOOL_ROUNDS = 4


def answer_question(
    provider: LLMProvider,
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    question: str,
    history: list[dict],
    on_page: Callable[[str], None] | None = None,
) -> str:
    """Jalankan loop tool calling, maksimal MAX_TOOL_ROUNDS."""
    messages: list[dict] = [
        {"role": "system", "content": build_system_prompt(df, full_df)}
    ]
    messages.extend({"role": item["role"], "content": item["content"]} for item in history)
    messages.append({"role": "user", "content": question})

    for _ in range(MAX_TOOL_ROUNDS):
        reply = provider.chat(messages, tools=TOOL_SPECS)
        if not reply.tool_calls:
            return (reply.text or "").strip() or "Maaf, saya tidak mendapat jawaban."

        messages.append(
            {
                "role": "assistant",
                "content": reply.text or "",
                "tool_calls": [
                    {"name": call.name, "args": call.args, "call_id": call.call_id}
                    for call in reply.tool_calls
                ],
                "raw": reply.raw,
            }
        )
        for call in reply.tool_calls:
            result = execute_tool(df, call.name, call.args)
            if on_page and result.get("tab"):
                on_page(result["tab"])
            messages.append(
                {
                    "role": "tool",
                    "name": call.name,
                    "result": result,
                    "call_id": call.call_id,
                }
            )

    return "Maaf, pertanyaan ini butuh terlalu banyak langkah. Coba lebih spesifik."


def friendly_error(exc: Exception) -> str:
    """Pesan error yang jelas tanpa membocorkan detail internal."""
    status = getattr(exc, "code", None) or getattr(exc, "status", None)
    text = str(exc).lower()
    if str(status) == "429" or "429" in text or "rate" in text or "quota" in text:
        return "Kuota/rate limit LLM tercapai. Coba lagi beberapa saat."
    if "timeout" in text or "timed out" in text:
        return "Koneksi ke LLM timeout. Coba lagi."
    if str(status) in {"500", "503"} or "unavailable" in text or "high demand" in text:
        return "Model LLM sedang sibuk. Coba lagi beberapa saat."
    if str(status) in {"401", "403"} or "api key" in text or "permission" in text:
        return "API key Gemini tidak valid atau tidak punya akses. Periksa secrets."
    return "Maaf, terjadi kesalahan saat menghubungi layanan LLM. Coba lagi."


def _queue_tab(tab: str) -> None:
    """Simpan permintaan pindah tab; diproses app.py sebelum st.tabs()."""
    st.session_state["pending_tab"] = tab


def render(df: pd.DataFrame, full_df: pd.DataFrame) -> None:
    """Render panel chatbot dengan history di session_state."""
    st.subheader("Chatbot Data Dashboard")
    st.caption(
        "Tanya KPI, kategori, atau error model. Minta \"tampilkan evaluasi\" "
        "untuk membuka dashboard XGBoost."
    )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    provider, config_error = provider_from_secrets()
    if provider is None:
        st.info(config_error or "Chatbot belum dikonfigurasi.")
        return

    with st.form("chat_form", clear_on_submit=True):
        question = st.text_input(
            "Pertanyaan",
            placeholder="Contoh: tampilkan dashboard evaluasi",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("Kirim", type="primary")

    if not submitted or not question.strip():
        return

    question = question.strip()
    history = list(st.session_state.chat_history)

    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Menyusun jawaban..."):
            try:
                answer = answer_question(
                    provider, df, full_df, question, history, on_page=_queue_tab
                )
            except Exception as exc:  # noqa: BLE001 - pesan disederhanakan untuk user
                answer = friendly_error(exc)
        st.markdown(answer)

    st.session_state.chat_history.extend(
        [
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer},
        ]
    )
    st.rerun()
