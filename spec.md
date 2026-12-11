# SPEC: Streamlit Dashboard + Chatbot (migrasi dari Power BI)

## 1. Tujuan
Replikasi dashboard Power BI jadi aplikasi Streamlit tunggal, plus chatbot tanya-jawab soal data dashboard memakai LLM API (Gemini default, NVIDIA NeMo opsional). Tidak ada backend terpisah.

## 2. Scope
**In scope**
- Dashboard Streamlit yang meniru halaman, KPI, visual, dan filter Power BI
- Chatbot Q&A tentang data dashboard (mengikuti filter aktif)
- Deploy ke Streamlit Community Cloud

**Out of scope**
- Login/auth, database, write-back data, riwayat chat permanen

## 3. Input yang dibutuhkan (ISI DULU)
Sumber: `UTS BI.pbix` (2 halaman), diekstrak dari data model dan diverifikasi terhadap CSV sumber.

- [x] Halaman: **Dashboard 1** (metrik Facebook 2014) dan **Evaluasi XGBoost**.
- [x] KPI/card + rumus (DAX -> pandas):

  Halaman 1 (data terfilter):
  | Card | Rumus pandas |
  |---|---|
  | Total Interactions | `df["Total Interactions"].sum()` |
  | Average of Total Interactions | `df["Total Interactions"].mean()` |
  | Max of Total Interactions | `df["Total Interactions"].max()` |
  | R2 | measure yang sama dengan halaman 2 (selalu subset `Uji`) |

  Halaman 2 (selalu subset `Bagian_Data == "Uji"`):
  | Card | Rumus pandas |
  |---|---|
  | MAE | `uji["Error_Absolut"].mean()` |
  | RMSE | `((uji["Aktual"] - uji["Prediksi"]) ** 2).mean() ** 0.5` |
  | MAPE | `(abs(Aktual - Prediksi) / Aktual).mean()` (baris `Aktual != 0`, tampil persen) |
  | R2 | `1 - SSE / SST`; `SST` memakai rata-rata `Aktual` subset Uji |

  Catatan: DAX `R2` di halaman 1 juga mengunci `Bagian_Data = "Uji"`, jadi nilainya sama dengan halaman 2.
  Angka acuan tanpa filter: 41250 / 206.25 / 1974 / 200; MAE 236.491; RMSE 440.43; MAPE 200.84%; R2 -1.172.

- [x] Visual per halaman:

  Halaman 1:
  | Visual | Jenis | Data |
  |---|---|---|
  | Distribusi Interaksi | bar (column) | count baris per `Total Interactions (bins)`, urut count desc |
  | Komposisi format konten | donut | count baris per `Type`, urut count desc |
  | Rata-rata interaksi per Kategori | bar horizontal | avg `Total Interactions` per `Kategori_Label`, urut kategori asc |
  | Perbandingan Marketing | bar (column) | avg `Total Interactions` per `Paid_Label`, urut avg desc |

  Halaman 2:
  | Visual | Jenis | Data |
  |---|---|---|
  | Scatter Plot Perbandingan Aktual VS Prediksi | scatter | x `Aktual`, y `Prediksi`, titik per `ID_Baris_UTS`, hanya Uji |
  | Top 10 Dengan Error Absolut Terbesar | table | `ID_Baris_UTS, Type, Kategori_Label, Aktual, Prediksi, Error_Absolut`; TopN 10 by `Error_Absolut` desc |

- [x] Filter/slicer:
  - Halaman 1: slicer `Type` dan `Kategori_Label` (dimigrasi jadi filter sidebar global).
  - Halaman 2: page filter `Bagian_Data = "Uji"` (tetap, bukan filter sidebar).
  - Tabel Top 10: filter visual `TopN 10` by `Error_Absolut` desc.
  - Tidak ada slicer `Paid`.
  - Tombol back/navigasi tidak direplikasi. Layout: panel utama (tab `Dashboard 1` / `Evaluasi XGBoost`) di kolom kiri, chatbot tetap di kolom kanan. Chatbot bisa memindahkan tab lewat tool `show_page`.

- [x] CSV: `data/hasil_powerbi.csv` (200 baris, 13 kolom: `ID_Baris_UTS, Bagian_Data, Category, Lifetime Engaged Users, Lifetime Post Total Reach, Page total likes, Paid, Total Interactions, Type, Aktual, Prediksi, Residual, Error_Absolut`). 160 baris Training (Prediksi kosong), 40 baris Uji. `data.py` menurunkan:
  - `Kategori_Label = Category.map({1: "Action", 2: "Product", 3: "Inspiration"}).fillna("Lainnya")`
  - `Paid_Label = Paid.map({1: "Berbayar"}).fillna("Organik")`
  - `Total Interactions (bins) = (Total Interactions // 250) * 250`

## 4. Stack
| Layer | Pilihan |
|---|---|
| UI | Streamlit |
| Chart | Plotly Express (default) |
| Data | pandas, CSV di `data/` |
| LLM | Gemini via `google-genai` (default); NeMo via endpoint OpenAI-compatible NVIDIA |
| Secrets | `st.secrets` (prod), `.streamlit/secrets.toml` (lokal, di-gitignore), fallback environment variable |
| Deploy | Docker (disarankan, mendukung semua host) atau Streamlit Community Cloud; Vercel tidak didukung |

## 5. Struktur folder
```
.
├── app.py                  # entry point, layout + tab/halaman
├── requirements.txt
├── .gitignore
├── .streamlit/
│   ├── config.toml         # theme
│   └── secrets.toml        # JANGAN di-commit
├── data/
│   └── *.csv
└── src/
    ├── data.py             # load + cleaning + cache
    ├── metrics.py          # KPI (terjemahan DAX -> pandas)
    ├── charts.py           # fungsi build tiap visual
    ├── filters.py          # sidebar filter -> df terfilter
    └── chatbot/
        ├── provider.py     # abstraksi LLM (gemini / nemo)
        ├── context.py      # bangun konteks dari data terfilter
        └── ui.py           # st.chat_message UI
```

## 6. Requirement fungsional
**Dashboard**
- FR-1: Semua KPI Power BI muncul dengan nilai sama (toleransi pembulatan).
- FR-2: Filter sidebar memengaruhi semua visual dan KPI.
- FR-3: Tiap visual mengikuti jenis chart aslinya; tooltip aktif.
- FR-4: Data di-cache (`st.cache_data`).

**Chatbot**
- FR-5: User bisa tanya soal data/dashboard dalam bahasa Indonesia.
- FR-6: Jawaban berbasis data terfilter yang sedang aktif.
- FR-7: Chat history disimpan di `st.session_state` (hilang saat refresh).
- FR-8: Kalau pertanyaan di luar data, bot bilang tidak tahu, jangan ngarang angka.
- FR-9: Error API ditangani (timeout, rate limit) dengan pesan jelas.
- FR-10: Chatbot bisa membuka halaman evaluasi XGBoost / kembali ke dashboard lewat tool `show_page`; chat tetap di kolom kanan.

## 7. Desain chatbot
Jangan kirim seluruh CSV ke LLM dan jangan `exec()` kode hasil LLM.

Pendekatan: **context ringkas + function calling**
1. `context.py` bikin ringkasan: skema kolom, KPI saat ini, filter aktif, statistik agregat (top-N, tren).
2. Kasih LLM beberapa tool terdefinisi (contoh: `get_kpi(name)`, `group_by(column, metric, top_n)`, `filter_stats(column, value)`, `top_errors(n)`, `show_page(page)`) yang dieksekusi di pandas (kecuali `show_page` yang hanya mengubah tab aktif).
3. LLM jawab berdasarkan hasil tool, bukan tebakan.

System prompt minimal: peran analis data, jawab bahasa Indonesia, hanya pakai data dari konteks/tool, sebut angka persis.

## 8. Abstraksi provider
```python
@dataclass
class ToolCall:
    name: str
    args: dict
    call_id: str | None = None

@dataclass
class LLMReply:
    text: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: object | None = None  # metadata provider, mis. thought signature Gemini

class LLMProvider(Protocol):
    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMReply: ...
```
Pilih provider lewat `LLM_PROVIDER` di secrets (`gemini` | `nemo`). Loop tool maksimal 4 iterasi, dieksekusi di pandas (tanpa `exec`).

## 9. Secrets
```toml
LLM_PROVIDER = "gemini"
GEMINI_API_KEY = "..."
GEMINI_MODEL = "gemini-3.5-flash-lite"
NVIDIA_API_KEY = "..."
```
Urutan pembacaan: `st.secrets` → environment variable (`LLM_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`). Jadi di Docker/host lain cukup set env, tanpa file secrets.

## 10. Acceptance criteria
- [ ] Semua KPI cocok dengan Power BI
- [ ] Semua halaman/visual ada
- [ ] Filter bekerja global
- [ ] Chatbot jawab 10 pertanyaan uji dengan angka benar
- [ ] Tidak ada API key di repo
- [ ] Live di Streamlit Community Cloud

## 11. Risiko
- DAX kompleks (time intelligence, CALCULATE) perlu diterjemahkan manual
- Free tier LLM kena rate limit
- Streamlit rerun tiap interaksi: wajib cache
