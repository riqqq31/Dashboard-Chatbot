# AGENTS.md

Baca `spec.md` dulu sebelum ngapa-ngapain. Kerjakan sesuai `tasks.md`, urut.

## Aturan
- Implementasi minimal dan setia ke spec. Jangan nambah fitur, halaman, atau library yang nggak diminta.
- Satu task selesai, baru lanjut ke berikutnya. Berhenti dan tanya kalau ada yang ambigu.
- Jangan pernah hardcode API key. Pakai `st.secrets`.
- Jangan `exec()`/`eval()` kode dari output LLM.
- Semua load data pakai `@st.cache_data`.
- Angka KPI harus dihitung dari data, bukan ditulis manual.
- Kode simpel dan terbaca; type hints di fungsi publik; komentar seperlunya.
- Update `requirements.txt` tiap nambah dependency (pin versi).

## Definition of done per task
- Jalan lokal: `streamlit run app.py` tanpa error
- Sesuai bagian terkait di `spec.md`
