import pandas as pd
from sqlalchemy import text
from src.config import DB_NAME,RAW_CSV_PATH,get_engine


def load_raw_to_staging()->None:
    print(f"Reading {RAW_CSV_PATH}...")
    df=pd.read_csv(RAW_CSV_PATH)

    #Convert date/datetime strings cleanly (Nat becomes NULL in MySQL)
    df["signup_date"]=pd.to_datetime(df["signup_date"],errors="coerce").dt.date
    datetime_cols=[
        "first_order_date",
        "last_order_date",
        "first_session_date",
        "last_session_date",
    ]
    for col in datetime_cols:
        df[col]=pd.to_datetime(df[col],errors="coerce")

    #Ensure database exists 
    root_engine=get_engine(include_db=False)
    with root_engine.begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}"))

    #Load into staging table
    engine=get_engine(include_db=True)
    df.to_sql(
        name="stg_ecommerce",
        con=engine,
        if_exists="replace",
        index=False,
        chunksize=1000,
    )
    print(f"Loaded {len(df):,} rows into {DB_NAME}.stg_ecommerce successfully")

if __name__=="__main__":
    load_raw_to_staging()