# Dashboard Metrik Facebook 2014 + Chatbot

Dashboard Streamlit hasil migrasi dari Power BI `UTS BI.pbix`, dilengkapi chatbot tanya-jawab data.

- **Link dashboard:** https://dashboard-chatbot-naw4yml2hsnv5zkxudsdf6.streamlit.app/
- **Anggota:** Thoriiq, Kayla, Billa, Fachry

## Menjalankan lokal

```bash
pip install -r requirements.txt
streamlit run app.py
```

Buat `.streamlit/secrets.toml` (jangan di-commit):

```toml
LLM_PROVIDER = "gemini"
GEMINI_API_KEY = "<isi API key sendiri>"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

## Struktur

- `app.py` — entry point dashboard + chatbot
- `src/` — data, metrics, charts, filters, chatbot
- `data/hasil_powerbi.csv` — dataset 200 baris
- `.streamlit/config.toml` — tema
