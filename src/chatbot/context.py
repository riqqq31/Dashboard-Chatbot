"""Konteks ringkas dan tool aman untuk chatbot."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from ..data import BAGIAN_UJI, uji_rows
from ..metrics import (
    evaluation_metrics,
    fmt_decimal,
    fmt_int,
    fmt_percent,
    page_metrics,
)

SYSTEM_PROMPT = """Anda analis data untuk dashboard "Dashboard Metrik Facebook 2014".
Aturan:
- Jawab dalam bahasa Indonesia secara ringkas dan jelas.
- Gunakan HANYA angka dari KONTEKS atau hasil tool. Jangan mengarang angka.
- Jika pertanyaan di luar data/kolom yang tersedia, katakan tidak tahu.
- Sebut angka persis. MAPE dalam persen dan R2 3 desimal.
- Prediksi dan error hanya tersedia untuk baris Uji.
- Jangan menulis kode dan jangan mengarang kolom baru.
- Jika user minta menampilkan/membuka halaman evaluasi atau kembali ke dashboard,
  panggil tool show_page, lalu balas singkat bahwa halamannya sudah ditampilkan.
"""

GROUP_COLUMNS = [
    "Type",
    "Kategori_Label",
    "Paid_Label",
    "Bagian_Data",
    "Total Interactions (bins)",
]
KPI_NAMES = [
    "total_interactions",
    "average_interactions",
    "max_interactions",
    "jumlah_baris",
    "mae",
    "rmse",
    "mape",
    "r2",
]
METRICS = ["count", "sum", "average", "max"]
PAGE_TABS = {"dashboard": "Dashboard 1", "evaluasi": "Evaluasi XGBoost"}

TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "get_kpi",
        "description": (
            "Ambil satu KPI dashboard. Nilai mengikuti filter sidebar. "
            "MAE/RMSE/MAPE/R2 selalu memakai subset Uji."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "enum": KPI_NAMES,
                    "description": "Nama KPI yang diminta.",
                }
            },
            "required": ["name"],
        },
    },
    {
        "name": "group_by",
        "description": "Hitung agregat Total Interactions per kategori.",
        "parameters": {
            "type": "object",
            "properties": {
                "column": {"type": "string", "enum": GROUP_COLUMNS},
                "metric": {"type": "string", "enum": METRICS},
                "top_n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Jumlah baris hasil (default 10).",
                },
            },
            "required": ["column", "metric"],
        },
    },
    {
        "name": "filter_stats",
        "description": "Statistik Total Interactions untuk baris dengan nilai kolom tertentu.",
        "parameters": {
            "type": "object",
            "properties": {
                "column": {"type": "string", "enum": GROUP_COLUMNS},
                "value": {"type": "string", "description": "Nilai yang dicari."},
            },
            "required": ["column", "value"],
        },
    },
    {
        "name": "top_errors",
        "description": "Ambil N baris Uji dengan Error_Absolut terbesar.",
        "parameters": {
            "type": "object",
            "properties": {
                "n": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "description": "Jumlah baris (default 5).",
                }
            },
            "required": [],
        },
    },
    {
        "name": "show_page",
        "description": (
            "Tampilkan halaman dashboard di panel utama. Pakai saat user minta "
            "membuka dashboard evaluasi XGBoost atau kembali ke dashboard metrik."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "page": {
                    "type": "string",
                    "enum": ["dashboard", "evaluasi"],
                    "description": "Halaman yang ditampilkan.",
                }
            },
            "required": ["page"],
        },
    },
]


def _num(value: Any) -> float | int | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    if isinstance(value, int):
        return value
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    number = float(value)
    if number.is_integer():
        return int(number)
    return round(number, 3)


def _clamp(value: Any, minimum: int, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return minimum
    return max(minimum, min(maximum, number))


def _get_kpi(df: pd.DataFrame, args: dict[str, Any]) -> dict[str, Any]:
    name = str(args.get("name", ""))
    page = page_metrics(df)
    evaluation = evaluation_metrics(df)
    values: dict[str, tuple[float | int, str]] = {
        "total_interactions": (page["total"], fmt_int(page["total"])),
        "average_interactions": (page["average"], fmt_decimal(page["average"], 2)),
        "max_interactions": (page["max"], fmt_int(page["max"])),
        "jumlah_baris": (len(df), fmt_int(len(df))),
        "mae": (evaluation["mae"], fmt_decimal(evaluation["mae"], 3)),
        "rmse": (evaluation["rmse"], fmt_decimal(evaluation["rmse"], 2)),
        "mape": (evaluation["mape"], fmt_percent(evaluation["mape"])),
        "r2": (evaluation["r2"], fmt_decimal(evaluation["r2"], 3)),
    }
    if name not in values:
        raise ValueError(f"KPI tidak dikenal: {name}")
    value, formatted = values[name]
    return {"name": name, "value": _num(value), "formatted": formatted}


def _group_by(df: pd.DataFrame, args: dict[str, Any]) -> dict[str, Any]:
    column = str(args.get("column", ""))
    metric = str(args.get("metric", ""))
    if column not in GROUP_COLUMNS:
        raise ValueError(f"Kolom tidak diizinkan: {column}")
    if metric not in METRICS:
        raise ValueError(f"Metrik tidak diizinkan: {metric}")
    top_n = _clamp(args.get("top_n", 10), 1, 50)

    grouped = df.groupby(column, dropna=False)
    if metric == "count":
        result = grouped.size()
    else:
        result = grouped["Total Interactions"].agg(
            {"sum": "sum", "average": "mean", "max": "max"}[metric]
        )
    result = result.sort_values(ascending=False, kind="stable").head(top_n)

    return {
        "column": column,
        "metric": metric,
        "rows": [
            {"value": str(key), "result": _num(value)} for key, value in result.items()
        ],
    }


def _filter_stats(df: pd.DataFrame, args: dict[str, Any]) -> dict[str, Any]:
    column = str(args.get("column", ""))
    if column not in GROUP_COLUMNS:
        raise ValueError(f"Kolom tidak diizinkan: {column}")
    value = str(args.get("value", ""))
    subset = df[df[column].astype(str).str.casefold() == value.casefold()]
    interactions = subset["Total Interactions"]
    average = float(interactions.mean()) if len(subset) else math.nan
    return {
        "column": column,
        "value": value,
        "rows": int(len(subset)),
        "sum": _num(interactions.sum() if len(subset) else math.nan),
        "average": _num(average),
        "average_formatted": fmt_decimal(average, 2),
        "max": _num(interactions.max() if len(subset) else math.nan),
    }


def _top_errors(df: pd.DataFrame, args: dict[str, Any]) -> dict[str, Any]:
    n = _clamp(args.get("n", 5), 1, 20)
    uji = uji_rows(df).dropna(subset=["Prediksi"])
    top = uji.nlargest(n, "Error_Absolut")
    rows = [
        {
            "ID_Baris_UTS": row["ID_Baris_UTS"],
            "Type": row["Type"],
            "Kategori_Label": row["Kategori_Label"],
            "Aktual": _num(row["Aktual"]),
            "Prediksi": _num(row["Prediksi"]),
            "Error_Absolut": _num(row["Error_Absolut"]),
        }
        for _, row in top.iterrows()
    ]
    return {"n": len(rows), "rows": rows}


def execute_tool(df: pd.DataFrame, name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Jalankan tool pandas dengan whitelist; tidak ada eval/exec."""
    try:
        if name == "get_kpi":
            return _get_kpi(df, args)
        if name == "group_by":
            return _group_by(df, args)
        if name == "filter_stats":
            return _filter_stats(df, args)
        if name == "top_errors":
            return _top_errors(df, args)
        if name == "show_page":
            page = str(args.get("page", ""))
            if page not in PAGE_TABS:
                raise ValueError(f"Halaman tidak dikenal: {page}")
            return {"page": page, "tab": PAGE_TABS[page], "status": "Halaman ditampilkan."}
        return {"error": f"Tool tidak dikenal: {name}"}
    except (KeyError, TypeError, ValueError) as exc:
        return {"error": str(exc)}


def build_context(df: pd.DataFrame, full_df: pd.DataFrame) -> str:
    """Ringkasan skema, filter, KPI, dan top error untuk prompt."""
    page = page_metrics(df)
    evaluation = evaluation_metrics(df)
    total_bagian = full_df["Bagian_Data"].value_counts()
    active_bagian = df["Bagian_Data"].value_counts()
    uji_count = int(active_bagian.get(BAGIAN_UJI, 0))

    lines = [
        "SKEMA KOLOM:",
        "- ID_Baris_UTS: ID baris.",
        "- Bagian_Data: Training atau Uji.",
        "- Category: 1=Action, 2=Product, 3=Inspiration.",
        "- Type: Photo, Status, Link, Video.",
        "- Paid: 0=Organik, 1=Berbayar (lihat Paid_Label).",
        "- Total Interactions: jumlah interaksi (target).",
        "- Aktual: nilai aktual, sama dengan Total Interactions.",
        "- Prediksi: prediksi model, hanya terisi pada baris Uji.",
        "- Residual = Aktual - Prediksi; Error_Absolut = |Residual|.",
        "- Lifetime ...: metrik tambahan, tidak dipakai visual dashboard.",
        "- Total Interactions (bins): batas bawah bin 250.",
        "",
        (
            f"DATASET: {len(full_df)} baris "
            f"(Training {int(total_bagian.get('Training', 0))}, "
            f"Uji {int(total_bagian.get(BAGIAN_UJI, 0))})."
        ),
        (
            f"SETELAH FILTER SIDEBAR: {len(df)} baris "
            f"(Training {int(active_bagian.get('Training', 0))}, Uji {uji_count})."
        ),
        f"Nilai yang lolos filter: Type={sorted(df['Type'].unique().tolist())}; "
        f"Kategori={sorted(df['Kategori_Label'].unique().tolist())}.",
        "",
        "KPI HALAMAN 1 (data terfilter):",
        f"- Total Interactions: {fmt_int(page['total'])}",
        f"- Rata-rata: {fmt_decimal(page['average'], 2)}",
        f"- Maksimum: {fmt_int(page['max'])}",
        f"- Jumlah baris: {fmt_int(page['count'])}",
        "",
        f"KPI EVALUASI (Uji ∩ filter, {uji_count} baris):",
        f"- MAE: {fmt_decimal(evaluation['mae'], 3)}",
        f"- RMSE: {fmt_decimal(evaluation['rmse'], 2)}",
        f"- MAPE: {fmt_percent(evaluation['mape'])}",
        f"- R2: {fmt_decimal(evaluation['r2'], 3)}",
    ]

    top = _top_errors(df, {"n": 5})
    if top["rows"]:
        lines.append("")
        lines.append("TOP 5 ERROR ABSOLUT (Uji):")
        for row in top["rows"]:
            lines.append(
                f"- {row['ID_Baris_UTS']} ({row['Type']}, {row['Kategori_Label']}): "
                f"Aktual {row['Aktual']}, Prediksi {row['Prediksi']}, "
                f"Error {row['Error_Absolut']}"
            )
    else:
        lines.append("")
        lines.append("Tidak ada baris Uji pada filter aktif.")

    return "\n".join(lines)


def build_system_prompt(df: pd.DataFrame, full_df: pd.DataFrame) -> str:
    return SYSTEM_PROMPT + "\n\nKONTEKS DATA SAAT INI:\n" + build_context(df, full_df)
