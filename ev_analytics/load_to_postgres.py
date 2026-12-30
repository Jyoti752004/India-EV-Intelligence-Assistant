import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from urllib.parse import quote_plus
import pandas as pd

load_dotenv()

password = quote_plus(os.getenv("DB_PASSWORD"))

DB_URL = (
    f"postgresql+psycopg2://{os.getenv('DB_USER')}:{password}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)

engine = create_engine(DB_URL)

tables = {
    "ev_category_yearly": "data/clean/ev_category_yearly_clean.csv",
    "ev_state_yearly": "data/clean/ev_state_yearly_clean.csv",
    "ev_charging_stations": "data/clean/ev_charging_stations_clean.csv",
}

for table_name, path in tables.items():
    df = pd.read_csv(path)
    df.to_sql(table_name, engine, if_exists="replace", index=False)
    print(f"Loaded {len(df)} rows into {table_name}")

print("Done.")