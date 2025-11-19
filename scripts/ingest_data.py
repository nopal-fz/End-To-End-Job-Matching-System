import os
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DB_URL")
engine = create_engine(DB_URL)

if __name__ == "__main__":
    jobs = pd.read_csv("data/linkedin_jobs_indonesia.csv")

    # replace isi tabel jobs dengan data baru
    jobs.to_sql("linkedin_jobs", engine, if_exists="replace", index=False)

    print("Seed data loaded into PostgreSQL")