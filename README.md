# 🔋 India EV Adoption & Charging Infrastructure Gap Analytics

An end-to-end data analytics project that explores how electric vehicle (EV) adoption across Indian states compares to the rollout of public charging infrastructure — built as a full pipeline from raw data to a natural-language "ask your data" assistant.

**Live app:** https://india-ev-intelligence-assistant.streamlit.app
**Repo:** https://github.com/Jyoti752004/India-EV-Intelligence-Assistant

---

## 📌 Problem Statement

India's EV adoption is growing fast, but is public charging infrastructure keeping pace? This project combines EV registration data (Vahan) with public charging station (EVPCS) data to answer:

- Which states are adopting EVs the fastest?
- Where is the EV-to-charger ratio the most strained?
- Which states have a widening gap between EV growth and charger growth?
- How is adoption split across vehicle categories (2-wheeler, 3-wheeler, 4-wheeler)?

---

## 🖥️ What's Included

| Layer | What it does |
|---|---|
| **Python (cleaning)** | Cleans and standardizes raw EV registration and charging-station CSVs (`notebooks/01_clean_ev_data.ipynb`) |
| **PostgreSQL + SQL** | Loads clean data into a cloud-hosted Postgres database (via [Neon](https://neon.tech)) and answers analytical questions via views and advanced SQL (`SQL/analysis.sql`, `load_to_postgres.py`) |
| **Power BI** | A 2-page interactive dashboard — national trends, state-wise EV-to-charger ratio, growth rankings, and gap analysis (`PowerBI/ev_analytics.pbix`) |
| **Streamlit + LangChain + Gemini** | A deployed "Ask the Data" web app that turns plain-English questions into SQL, runs them live, and summarizes the result (`app.py`, `pages/1_Ask_the_Data.py`) |

---

## 🧰 Tech Stack

Python · Pandas · PostgreSQL (hosted on [Neon](https://neon.tech)) · SQL (views, aggregates, window functions) · Power BI · Streamlit · LangChain · Google Gemini 2.5 Flash · SQLAlchemy

---

## 🔁 Pipeline / Architecture

```
Raw CSVs (Vahan registrations, EVPCS charging stations)
        │
        ▼
Python cleaning & standardization (pandas, Jupyter notebook)
        │
        ▼
PostgreSQL (Neon, cloud-hosted)  ── raw tables + 7 analytical SQL views
        │           (yoy growth, rolling 3-yr avg, top-5 growth states,
        │            ev-to-charger ratio, category market share,
        │            national cumulative adoption, gap-widening states)
        ├────────────────────────────┐
        ▼                            ▼
   Power BI dashboard        Streamlit "Ask the Data" app
   (2 report pages)          (LangChain + Gemini → SQL → result + summary)
```

---

## 📊 Key Findings

> Based on 2020–2024 settled data (2025–26 figures are under-reported due to Vahan registration-processing lag, and are shown for trend shape only).

- Cumulative EV registrations and public charging stations have both grown steadily since 2020, but **not at the same rate** — the gap between them widens every year nationally.
- **Chandigarh, Delhi, and Tripura** have the most strained EV-to-charger ratios among major states/UTs, meaning far more EVs per available charger than the national picture suggests.
- Several smaller states (e.g. **Meghalaya, Lakshadweep, Arunachal Pradesh**) show the fastest year-over-year EV growth, but their charger rollout isn't keeping pace — producing the widest "gap scores" in the dataset. (Caveat: these are low-base-volume states, so a single new charger can swing the percentage sharply — read alongside absolute ratios, not in isolation.)
- Two-wheelers remain the dominant EV category nationally, with four-wheelers a growing but smaller share.

---

## 📁 Project Structure

```
ev_analytics/
├── app.py                     # Landing page (Streamlit)
├── pages/
│   └── 1_Ask_the_Data.py      # LangChain + Gemini Text-to-SQL assistant
├── load_to_postgres.py        # Loads cleaned CSVs into PostgreSQL
├── requirements.txt
├── ev_photo.jpg
├── notebooks/
│   └── 01_clean_ev_data.ipynb # Data cleaning (Python/Pandas)
├── data/
│   ├── raw/                   # Original Vahan & EVPCS CSVs
│   └── clean/                 # Cleaned, analysis-ready CSVs
├── SQL/
│   └── analysis.sql           # Views & analytical queries
├── PowerBI/
│   ├── ev_analytics.pbix      # Power BI dashboard file
│   └── EV Analytics Dashboard.pdf
└── .streamlit/
    └── config.toml            # App theme
```

---

## ⚙️ Setup & Installation

**1. Clone the repo**
```bash
git clone https://github.com/Jyoti752004/India-EV-Intelligence-Assistant.git
cd India-EV-Intelligence-Assistant/ev_analytics
```

**2. Create a virtual environment and install dependencies**
```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

**3. Set up PostgreSQL (hosted on Neon)**
- Create a free project at [neon.tech](https://neon.tech) and grab the connection details from its dashboard (host, database name, user, password, port — Neon shows these in a ready-made connection string).
- Run `load_to_postgres.py` to load the cleaned CSVs from `data/clean/` into your Neon database.
- Run the queries in `SQL/analysis.sql` to create the analytical views.

**4. Add your environment variables**

Create a `.env` file in `ev_analytics/` (never commit this file):
```
DB_USER=your_neon_db_user
DB_PASSWORD=your_neon_db_password
DB_HOST=your_neon_host.neon.tech
DB_PORT=5432
DB_NAME=your_db_name
GOOGLE_API_KEY=your_gemini_api_key
```
> Neon requires an SSL connection. If your database connection raises an SSL-related error, append `?sslmode=require` to the connection string used in `app.py` / `load_to_postgres.py`.

**5. Run the app locally**
```bash
streamlit run app.py
```

---

## 🗃️ Data Sources

- EV registration data: Vahan Dashboard (Ministry of Road Transport & Highways)
- Public charging station data: EVPCS (Electric Vehicle Public Charging Stations) installations
- Coverage: 2020–2026 (2025–26 figures are provisional/under-reported due to registration lag)

---

## 🚀 Possible Future Improvements

- Add authentication for the Streamlit app
- Cache repeated SQL queries to reduce API calls to Gemini
- Add chart export and a comparison mode across states
- Automate monthly data refresh from source

---

## 👤 Author

**Jyoti** — Data Analyst
Portfolio project built as part of a hands-on data analytics learning path (Python → SQL → Power BI → GenAI).
