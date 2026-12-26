import os
import psycopg2
import config
from ingestion.index_text import index_text
from ingestion.index_images import index_images


def _purge(source):
    conn = psycopg2.connect(dbname=config.DB["database"], host=config.DB["host"],
                            port=config.DB["port"], user=config.DB["user"],
                            password=config.DB["password"])
    for table in ("data_chunks", "data_images"):
        try:
            with conn, conn.cursor() as cur:
                cur.execute(f"DELETE FROM {table} WHERE metadata_->>'source' = %s",
                            (source,))
        except psycopg2.errors.UndefinedTable:
            pass
    conn.close()


def ingest(pdf_path):
    _purge(os.path.basename(pdf_path))
    n_text, n_tab = index_text(pdf_path)
    n_img = index_images(pdf_path)
    return n_text, n_tab, n_img
