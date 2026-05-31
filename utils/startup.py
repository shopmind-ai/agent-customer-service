import psycopg2
from config import DATABASE_URL, VECTOR_COLLECTION


def _tables_seeded(conn) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT EXISTS(SELECT 1 FROM information_schema.tables "
            "WHERE table_schema='public' AND table_name='ec_customers')"
        )
        if not cur.fetchone()[0]:
            return False
        cur.execute("SELECT COUNT(*) FROM ec_customers")
        return cur.fetchone()[0] > 0


def _vectors_ingested(conn) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT EXISTS(SELECT 1 FROM information_schema.tables "
            "WHERE table_schema='public' AND table_name='langchain_pg_collection')"
        )
        if not cur.fetchone()[0]:
            return False
        cur.execute(
            "SELECT COUNT(*) FROM langchain_pg_embedding e "
            "JOIN langchain_pg_collection c ON e.collection_id = c.uuid "
            "WHERE c.name = %s",
            (VECTOR_COLLECTION,),
        )
        return cur.fetchone()[0] > 0


def check_and_init():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not set.")

    conn = psycopg2.connect(DATABASE_URL)
    try:
        needs_seed = not _tables_seeded(conn)
        needs_ingest = not _vectors_ingested(conn)
    finally:
        conn.close()

    if needs_seed:
        print("[startup] Seeding e-commerce database...")
        from data.seed_db import seed
        seed()

    if needs_ingest:
        print("[startup] Ingesting knowledge base documents...")
        from data.ingest import ingest
        ingest()

    if not needs_seed and not needs_ingest:
        print("[startup] DB and vectors already initialized, skipping.")
