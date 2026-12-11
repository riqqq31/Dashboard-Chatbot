# tasks.md

## Fase 0 — Persiapan (selesai, hasil ekstraksi pbix)
- [x] T0a: Data CSV `data/hasil_powerbi.csv` (13 kolom sumber, 200 baris; 160 Training / 40 Uji)
- [x] T0b: DAX + format measure (MAE, RMSE, MAPE, R2) tercatat di `spec.md` §3
- [x] T0c: Inventory halaman, KPI, visual, filter terisi di `spec.md` §3
- [ ] Bikin API key Gemini (Google AI Studio)

## Fase 1 — Skeleton
- [x] T1: Struktur folder, `requirements.txt` (pin), `.gitignore`, `.streamlit/config.toml`
- [x] T2: `src/data.py` load CSV + turunkan `Kategori_Label`, `Paid_Label`, bins, cached
- [x] T3: `app.py` kerangka 2 tab dashboard + sidebar filter

## Fase 2 — Dashboard
- [x] T4: `src/filters.py` sidebar `Type` + `Kategori_Label` -> df terfilter
- [x] T5: `src/metrics.py` 8 KPI (4 halaman 1, 4 evaluasi) + format angka
- [x] T6: `src/charts.py` + render visual halaman 1 dan halaman 2
- [x] T7: Verifikasi KPI vs angka acuan (default, Type=Photo, Type=Video)

## Fase 3 — Chatbot
- [x] T8: `provider.py` (Gemini, protokol `LLMReply`) + `provider_from_secrets`
- [x] T9: `context.py` ringkasan skema + KPI + filter aktif
- [x] T10: Tool `get_kpi`, `group_by`, `filter_stats`, `top_errors` (pandas, tanpa exec)
- [x] T11: `ui.py` chat UI `st.chat_message` + history di session_state
- [x] T12: Error handling (secrets, timeout, rate limit, pertanyaan di luar data)
- [x] T12b: Chatbot ditaruh di halaman 1 (Dashboard 1), tab Chatbot dihapus
- [x] T12c: Layout 2 kolom (dashboard kiri, chatbot kanan); tool `show_page` untuk buka Evaluasi/balik Dashboard
- [ ] T13 (opsional): provider NeMo

## Fase 4 — Deploy
- [x] T14: Push ke GitHub (tanpa secrets) — https://github.com/riqqq31/Dashboard-Chatbot
- [x] T14b: Docker (`Dockerfile`, `.dockerignore`) + secrets fallback ke environment variable
- [ ] T15: Deploy: `docker build/run` (atau host Docker: Render/Railway/Fly), isi `GEMINI_API_KEY` lewat env
- [x] T16: Uji 10 pertanyaan chatbot dengan `gemini-3.5-flash-lite`; angka cocok
