import os
import re
import html as html_lib
import base64
import pandas as pd
from dotenv import load_dotenv
from urllib.parse import quote_plus
from sqlalchemy import create_engine
from pathlib import Path
import streamlit as st

from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

# ---- Load secrets from .env ----

load_dotenv()

def get_config(key):
    try:
        value = st.secrets[key]
    except Exception:
        value = os.getenv(key)

    if not value:
        raise ValueError(f"Missing configuration: {key}")

    return value


db_user = get_config("DB_USER")
db_password = quote_plus(get_config("DB_PASSWORD"))
db_host = get_config("DB_HOST")
db_port = get_config("DB_PORT")
db_name = get_config("DB_NAME")
google_api_key = get_config("GOOGLE_API_KEY")

connection_string = (
    f"postgresql+psycopg2://{db_user}:{db_password}"
    f"@{db_host}:{db_port}/{db_name}"
)

engine = create_engine(connection_string)


allowed_tables = [
    "ev_category_yearly", "ev_state_yearly", "ev_charging_stations",
    "vw_ev_to_charger_ratio", "vw_yoy_growth", "vw_top5_growth_states",
    "vw_ev_category_market_share", "vw_national_cumulative_ev_adoption",
    "vw_rolling_3yr_avg_ev_adoption", "vw_gap_widening",
]

db = SQLDatabase(engine, include_tables=allowed_tables, view_support=True)

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=google_api_key, temperature=0)

sql_prompt = ChatPromptTemplate.from_template("""
You are an expert PostgreSQL query writer.

Database schema:
{table_info}

Write a syntactically correct PostgreSQL query that answers the user's question.

Rules:
- Only add a LIMIT clause if the question explicitly asks for a specific number of results (e.g. "top 5", "first 10", "limit 3").
- If no specific number is mentioned, do NOT add a LIMIT clause at all — return every matching row.
- Return ONLY the raw SQL query — no explanations, no markdown formatting, no "SQLQuery:" prefix.

Question: {question}
""")
sql_chain = sql_prompt | llm

def extract_text(response):
    content = response.content
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
        return "".join(parts).strip()
    return str(content).strip()

def clean_sql(raw_sql: str) -> str:
    sql = raw_sql.strip()
    sql = re.sub(r"^```sql", "", sql, flags=re.IGNORECASE).strip()
    sql = re.sub(r"^```", "", sql).strip()
    sql = re.sub(r"```$", "", sql).strip()
    match = re.search(r"SQLQuery:\s*(.*)", sql, flags=re.IGNORECASE | re.DOTALL)
    if match:
        sql = match.group(1).strip()
    return sql

def render_hero(title: str, subtitle: str, image_path: str):
    """Hero banner built as plain HTML so the background color is guaranteed to show."""
    if os.path.exists(image_path):
        with open(image_path, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()
        img_html = (
            f'<img src="data:image/jpeg;base64,{img_b64}" '
            f'style="width:100%; height:100%; object-fit:cover; border-radius:10px;">'
        )
    else:
        img_html = (
            '<div style="width:100%; height:100%; display:flex; align-items:center; '
            'justify-content:center; color:#8FA69B; font-size:13px; text-align:center;">'
            "Add a photo named 'ev_photo.jpg' in this folder to show it here.</div>"
        )

    st.markdown(f"""
    <div style="background:#EAF6F0; border:1px solid #C9E6D7; border-radius:12px;
                padding:32px; display:flex; align-items:center; justify-content:space-between;
                gap:32px; flex-wrap:wrap; margin-bottom:28px;">
        <div style="flex:1 1 400px; min-width:0;">
            <div style="display:flex; align-items:center; gap:12px; margin-bottom:8px;">
                <span style="font-size:34px; line-height:1;">🔋</span>
                <span style="font-size:32px; font-weight:800; color:#1C2621;">{html_lib.escape(title)}</span>
            </div>
            <p style="margin:0; font-size:16px; color:#5E6F67;">{html_lib.escape(subtitle)}</p>
        </div>
        <div style="flex:0 0 280px; width:280px; height:170px; border-radius:10px; overflow:hidden;">
            {img_html}
        </div>
    </div>
    """, unsafe_allow_html=True)

def format_number(value, column_name=None):
    if pd.isna(value):
        return "—"

    # Display year without commas
    if column_name and column_name.lower() in ["year"]:
        return str(int(value))

    if isinstance(value, (int, float)) or pd.api.types.is_number(value):
        if float(value).is_integer():
            return f"{value:,.0f}"
        else:
            return f"{value:,.2f}"

    return str(value)

def render_kpi_card(label: str, value, accent: bool = False):
    """One KPI tile, built as plain HTML so the background color is guaranteed to show."""
    color = "#C97A4A" if accent else "#1C2621"
    st.markdown(f"""
    <div style="background:#EAF6F0; border:1px solid #C9E6D7; border-radius:10px;
                padding:18px; min-height:92px;">
        <div style="font-size:12.5px; color:#74857E; margin-bottom:4px;">{html_lib.escape(str(label))}</div>
        <div style="font-size:22px; font-weight:800; color:{color};">{html_lib.escape(str(value))}</div>
    </div>
    """, unsafe_allow_html=True)


def render_smart_kpis(question: str, df: pd.DataFrame):
    """Display only meaningful KPI cards based on the user's question and query results."""

    if df.empty:
        return

    question_lower = question.lower()

    # Identify useful columns
    numeric_cols = df.select_dtypes(include="number").columns.tolist()

    year_cols = [
        col for col in df.columns
        if str(col).lower() in ["year", "reporting_year"]
    ]

    category_cols = [
        col for col in df.select_dtypes(
            include=["object", "category", "string"]
        ).columns
        if col not in year_cols
    ]

    # Exclude year and percentage/ratio columns from registration metrics
    metric_cols = [
        col for col in numeric_cols
        if str(col).lower() not in ["year", "reporting_year"]
    ]

    if not metric_cols:
        return

    # Identify the most relevant numeric column
    preferred_metrics = [
        col for col in metric_cols
        if any(word in str(col).lower() for word in [
            "ev_count", "ev_registration", "registration",
            "adoption", "vehicle_count", "charger_count",
            "charging_station", "total"
        ])
    ]

    metric_col = preferred_metrics[0] if preferred_metrics else metric_cols[0]

    # Decide whether the question asks for a highest/lowest result
    highest_question = any(word in question_lower for word in [
        "highest", "maximum", "largest", "most", "top",
        "leading", "greatest"
    ])

    lowest_question = any(word in question_lower for word in [
        "lowest", "minimum", "smallest", "least"
    ])

    total_question = any(word in question_lower for word in [
        "total", "overall", "combined"
    ])

    kpis = []

    # CASE 1: Highest or lowest state/category
    if highest_question or lowest_question:

        if lowest_question:
            selected_row = df.loc[df[metric_col].idxmin()]
        else:
            selected_row = df.loc[df[metric_col].idxmax()]

        # Identify the entity, such as state or category
        if category_cols:
            entity_col = category_cols[0]

            kpis.append((
                f"Top {entity_col}" if highest_question else f"Lowest {entity_col}",
                selected_row[entity_col]
            ))

        # Display the selected metric
        metric_label = str(metric_col).replace("_", " ").title()

        kpis.append((
            metric_label,
            format_number(selected_row[metric_col], str(metric_col))
        ))

        # Display reporting year if available
        if year_cols:
            year_col = year_cols[0]

            kpis.append((
                "Reporting Year",
                format_number(selected_row[year_col], str(year_col))
            ))

    # CASE 2: Total or overall value
    elif total_question:

        # A single-row result commonly represents an SQL aggregate
        if len(df) == 1:
            for col in metric_cols:
                col_label = str(col).replace("_", " ").title()

                kpis.append((
                    col_label,
                    format_number(df.iloc[0][col], str(col))
                ))

        # For multiple rows, avoid summing potentially grouped or
        # overlapping results without knowing their meaning.
        elif len(metric_cols) == 1 and any(
            word in str(metric_col).lower()
            for word in ["total", "overall"]
        ):
            kpis.append((
                str(metric_col).replace("_", " ").title(),
                format_number(df[metric_col].sum(), str(metric_col))
            ))

    # CASE 3: Questions about averages
    elif any(word in question_lower for word in [
        "average", "mean"
    ]):

        kpis.append((
            f"Average {str(metric_col).replace('_', ' ').title()}",
            format_number(df[metric_col].mean())
        ))

    # Display cards only when meaningful KPIs were identified
    if kpis:
        st.subheader("Key numbers")

        columns = st.columns(len(kpis))

        for col, (label, value) in zip(columns, kpis):
            with col:
                render_kpi_card(label, value)

def render_result_table(df: pd.DataFrame):
    """Styled table with a serial-number column and a bold, light-green header."""

    header_cells = (
        "<th style='text-align:left; padding:10px 14px; "
        "background:#DCF2E8; color:#1F4A3B; font-weight:700; "
        "border-bottom:2px solid #B9E3D0;'>#</th>"
    )

    # Create column headers
    header_cells += "".join(
        f"<th style='text-align:left; padding:10px 14px; "
        f"background:#DCF2E8; color:#1F4A3B; font-weight:700; "
        f"border-bottom:2px solid #B9E3D0;'>"
        f"{html_lib.escape(str(col))}</th>"
        for col in df.columns
    )

    # Create table rows
    rows_html = ""

    for i, (_, row) in enumerate(df.iterrows(), start=1):
        cells = (
            f"<td style='padding:9px 14px; "
            f"border-bottom:1px solid #E7F1EC; color:#8FA69B;'>{i}</td>"
        )

        cells += "".join(
            f"<td style='padding:9px 14px; border-bottom:1px solid #E7F1EC;'>"
            f"{html_lib.escape(format_number(row[col], str(col)))}</td>"
            for col in df.columns
        )

        rows_html += f"<tr>{cells}</tr>"

    table_html = f"""
    <div style="max-height:420px; overflow:auto;
                border:1px solid #DCEEE6; border-radius:8px;">
        <table style="width:100%; border-collapse:collapse;
                      font-size:14px; background:#FFFFFF;">
            <thead><tr>{header_cells}</tr></thead>
            <tbody>{rows_html}</tbody>
        </table>
    </div>
    """

    st.markdown(table_html, unsafe_allow_html=True)

    csv_bytes = df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇ Download as CSV",
        data=csv_bytes,
        file_name="ev_query_result.csv",
        mime="text/csv",
    )


st.set_page_config(
    page_title="India EV Adoption — Ask the Data",
    page_icon="🔋",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
        [data-testid="stSidebarNav"] {
            display: none;
        }
    </style>
""", unsafe_allow_html=True)

def render_auto_chart(df: pd.DataFrame):
    """Automatically select and display a suitable chart from SQL results."""

    if df.empty or len(df.columns) < 2:
        st.caption("Not enough data to generate a chart.")
        return

    numeric_cols = df.select_dtypes(include="number").columns.tolist()

    year_cols = [
        col for col in df.columns
        if str(col).lower() in ["year", "date", "month"]
    ]

    category_cols = [
        col for col in df.select_dtypes(
            include=["object", "category", "string"]
        ).columns
        if col not in year_cols
    ]

    metric_cols = [
        col for col in numeric_cols
        if str(col).lower() not in ["year"]
    ]

    # 1. Year/date + numeric value → Line chart
    if year_cols and metric_cols:
        x_col = year_cols[0]
        y_col = metric_cols[0]

        chart_df = df[[x_col, y_col]].dropna().sort_values(x_col)

        if str(x_col).lower() == "year":
            chart_df[x_col] = chart_df[x_col].astype(int).astype(str)

        if len(chart_df) >= 2:
            st.subheader("Data Visualization")
            st.caption(f"Line chart: {y_col} over {x_col}")

            st.line_chart(
                chart_df,
                x=x_col,
                y=y_col,
                use_container_width=True
            )
            return

    # 2. Category + percentage/share → Pie chart
    if category_cols and metric_cols:
        percentage_cols = [
            col for col in metric_cols
            if any(word in str(col).lower()
                   for word in ["share", "percent", "pct"])
        ]

        if percentage_cols and len(df) <= 12:
            category_col = category_cols[0]
            value_col = percentage_cols[0]

            chart_df = df[[category_col, value_col]].dropna()

            if not chart_df.empty and (chart_df[value_col] >= 0).all():
                st.subheader("Data Visualization")
                st.caption(f"Pie chart: {value_col} by {category_col}")

                pie_spec = {
                    "mark": {"type": "arc", "innerRadius": 55},
                    "encoding": {
                        "theta": {
                            "field": value_col,
                            "type": "quantitative"
                        },
                        "color": {
                            "field": category_col,
                            "type": "nominal",
                            "legend": {"title": category_col}
                        },
                        "tooltip": [
                            {"field": category_col, "type": "nominal"},
                            {"field": value_col, "type": "quantitative"}
                        ]
                    }
                }

                st.vega_lite_chart(
                    chart_df,
                    pie_spec,
                    use_container_width=True
                )
                return

    # 3. Category + numeric value → Bar chart
    if category_cols and metric_cols:
        category_col = category_cols[0]
        value_col = metric_cols[0]

        chart_df = df[[category_col, value_col]].dropna()

        if not chart_df.empty:
            chart_df = chart_df.reset_index(drop=True)

            st.subheader("Data Visualization")
            st.caption(f"Bar chart: {value_col} by {category_col}")

            st.bar_chart(
                chart_df,
                x=category_col,
                y=value_col,
                sort=False,
                use_container_width=True
            )
            return

    # 4. Two numeric columns → Scatter chart
    if len(metric_cols) >= 2:
        x_col = metric_cols[0]
        y_col = metric_cols[1]

        chart_df = df[[x_col, y_col]].dropna()

        if len(chart_df) >= 2:
            st.subheader("Data Visualization")
            st.caption(f"Scatter chart: {x_col} vs {y_col}")

            st.scatter_chart(
                chart_df,
                x=x_col,
                y=y_col,
                use_container_width=True
            )
            return

    st.caption(
        "No suitable chart found for this query. "
        "Please refer to the result table."
    )

st.markdown("""
<style>
[data-testid="stSidebarNav"] {display: none;}
</style>
""", unsafe_allow_html=True)

# Custom navigation — Ask the Data page only
with st.sidebar:
    st.markdown("## 🔋 EV Intelligence")
    st.divider()

    st.page_link(
        "app.py",
        label="Home"
    )

    st.page_link(
        "pages/1_Ask_the_Data.py",
        label="💬 AI Data Assistant",
    )

    st.divider()
    st.caption("India EV Intelligence Assistant")


st.markdown("""
<style>
/* Green outline around generated SQL query */
div[data-testid="stElementContainer"]:has(div[data-testid="stCode"]) {
    border: 2px solid #4FA683 !important;
    border-radius: 8px !important;
    overflow: hidden !important;
}

/* Light green background */
div[data-testid="stCode"] {
    background-color: #F3F7F5 !important;
    border-radius: 8px !important;
}
</style>
""", unsafe_allow_html=True)

if "df" not in st.session_state:
    st.session_state.df = None

if "sql_query" not in st.session_state:
    st.session_state.sql_query = None

if "summary_text" not in st.session_state:
    st.session_state.summary_text = None

if "question" not in st.session_state:
    st.session_state.question = None

if "chart_requested" not in st.session_state:
    st.session_state.chart_requested = False

BASE_DIR = Path(__file__).resolve().parent.parent
image_path = BASE_DIR / "ev_photo.jpg"

# ---- Hero ----
render_hero(
    "India EV Adoption & Charging Gap",
    "Ask a question in plain English about India's EV adoption and charging infrastructure data.",
    str(image_path),
)

# ---- Smart KPI Cards ----
if st.session_state.df is not None and st.session_state.question:
    render_smart_kpis(
        st.session_state.question,
        st.session_state.df
    )
else:
    st.caption("Ask a question below to see relevant key numbers here.")

st.divider()

SUGGESTED_QUESTIONS = [
    "Which states contribute the largest share of India's total EV adoption?",
    "Which EV categories are driving adoption in different states?",
    "Which states have consistently remained among the top EV-adopting states?",
    "How concentrated is India's EV adoption among its top 5 states?",
    "How does each state's contribution to national EV adoption change over time?"
]

# ---- Ask section ----
question = st.selectbox(
    "Your question",
    options=SUGGESTED_QUESTIONS,
    index=None,
    placeholder="Type your question or select a suggestion above...",
    accept_new_options=True
)

if st.button("Ask", type="primary") and question:
    with st.spinner("Thinking..."):
        try:
            raw_response = sql_chain.invoke({"question": question, "table_info": db.get_table_info()})
            sql_query = clean_sql(extract_text(raw_response))
            df = pd.read_sql_query(sql_query, engine)

            summary_prompt = f"""
            You are a professional Data Analyst specializing in India's Electric Vehicle (EV) market.

            User Question: {question}

            SQL Query Results:
            {df.to_string(index=False)}

            Analyze the results and provide a short, meaningful summary.
            Instructions: answer the question directly, highlight the most important finding,
            mention highest/lowest values when relevant, keep it to 1-2 sentences, simple
            professional English, no invented numbers, no mention of SQL/tables/databases,
            no bullet points, return only the summary text.
            """
            summary_response = llm.invoke(summary_prompt)
            summary_text = extract_text(summary_response)

            st.session_state.sql_query = sql_query
            st.session_state.df = df
            st.session_state.summary_text = summary_text
            st.session_state.question = question
            st.session_state.chart_requested = False

            st.rerun()
        except Exception as e:
            st.error(f"Something went wrong: {e}")

# ---- Generated SQL / Result / Summary / Chart ----
if st.session_state.df is not None:

    st.subheader("Generated SQL Query")
    st.code(st.session_state.sql_query, language="sql")

    st.subheader("Result")
    render_result_table(st.session_state.df)

    st.info(f"📊 **Quick summary:** {st.session_state.summary_text}")

    st.divider()

    # Create Chart button
    if st.button("📊 Create Chart", type="secondary"):
        st.session_state.chart_requested = True

    # Display chart only after the button is clicked
    if st.session_state.chart_requested:
        render_auto_chart(st.session_state.df)

st.caption("Data: Vahan registrations & public EVPCS installations, 2020–2026 · PostgreSQL + Gemini 2.5 Flash")
