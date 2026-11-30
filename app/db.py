import os
import pyodbc
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    driver = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    
    # Read the server from .env, default to localhost\SQLEXPRESS if not found    server = os.getenv("DB_SERVER", "localhost\\SQLEXPRESS")
    
    # Replace double backslashes with single backslashes just in case
    # python-dotenv reads them literally as two characters.
    server = server.replace("\\\\", "\\")
    
    database = os.getenv("DB_NAME", "ClinicDB")
    
    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str)