import os
import pandas as pd
import psycopg
from dotenv import load_dotenv

load_dotenv()

def load_mentions() -> pd.DataFrame:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL não definida no .env")

    query = """
        SELECT
            a.id AS article_id,
            a.title,
            a.url,
            a.source,
            COALESCE(a.published_at, a.collected_at) AS collected_at,
            a.published_at,
            m.bank,
            m.level,
            m.body_occurrences
        FROM bankradar.mentions m
        JOIN bankradar.articles a ON a.id = m.article_id
    """

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()
            columns = [desc.name for desc in cur.description]

    return pd.DataFrame(rows, columns=columns)