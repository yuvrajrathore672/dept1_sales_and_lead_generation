from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row

from dotenv import load_dotenv
load_dotenv()
import os

db_url = os.getenv('DATABASE_URL')

def connect_db():
    if not db_url:
        raise RuntimeError("Database url not found")
    return ConnectionPool(conninfo=db_url,min_size=1,max_size=5,
                          kwargs={"autocommit": True, "row_factory": dict_row},
                          check=ConnectionPool.check_connection)


pool = connect_db()