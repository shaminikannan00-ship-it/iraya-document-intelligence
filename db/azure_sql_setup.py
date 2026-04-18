"""
Azure SQL Database Setup — Iraya Energies Practical Exam
Creates the documents table and migrates OCR data from SQLite to Azure SQL.
"""

import sqlite3
import pyodbc
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

# ── Azure SQL Connection ───────────────────────────────────
AZURE_SQL_CONFIG = {
    "server":   "iraya-sql-server.database.windows.net",
    "database": "iraya-db",
    "username": "irayadmin",
    "password": "Iraya@2026!",
    "driver":   "{ODBC Driver 18 for SQL Server}",
}

# ── Local SQLite path ──────────────────────────────────────
SQLITE_DB_PATH = r"C:\iraya-exam\db\iraya_docs.db"


# ─────────────────────────────────────────────
# 1. Azure SQL Connection
# ─────────────────────────────────────────────
def get_azure_connection():
    conn_str = (
        f"DRIVER={AZURE_SQL_CONFIG['driver']};"
        f"SERVER={AZURE_SQL_CONFIG['server']};"
        f"DATABASE={AZURE_SQL_CONFIG['database']};"
        f"UID={AZURE_SQL_CONFIG['username']};"
        f"PWD={AZURE_SQL_CONFIG['password']};"
        f"Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
    )
    return pyodbc.connect(conn_str)


# ─────────────────────────────────────────────
# 2. Create Table in Azure SQL
# ─────────────────────────────────────────────
def create_table(conn):
    cursor = conn.cursor()
    cursor.execute("""
        IF NOT EXISTS (
            SELECT * FROM sysobjects 
            WHERE name='documents' AND xtype='U'
        )
        CREATE TABLE documents (
            id             INT IDENTITY(1,1) PRIMARY KEY,
            filename       NVARCHAR(255)     NOT NULL,
            extracted_text NVARCHAR(MAX)     NOT NULL,
            generated_tags NVARCHAR(MAX)     DEFAULT '',
            created_at     NVARCHAR(50)      NOT NULL
        )
    """)
    conn.commit()
    log.info("Azure SQL table 'documents' ready.")


# ─────────────────────────────────────────────
# 3. Read data from SQLite
# ─────────────────────────────────────────────
def read_from_sqlite():
    conn = sqlite3.connect(SQLITE_DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT filename, extracted_text, generated_tags, created_at FROM documents")
    rows = cursor.fetchall()
    conn.close()
    log.info("Read %d document(s) from SQLite.", len(rows))
    return rows


# ─────────────────────────────────────────────
# 4. Insert data into Azure SQL
# ─────────────────────────────────────────────
def insert_into_azure(conn, rows):
    cursor = conn.cursor()
    for row in rows:
        filename, extracted_text, generated_tags, created_at = row
        cursor.execute("""
            INSERT INTO documents (filename, extracted_text, generated_tags, created_at)
            VALUES (?, ?, ?, ?)
        """, (filename, extracted_text, generated_tags, created_at))
    conn.commit()
    log.info("Inserted %d document(s) into Azure SQL.", len(rows))


# ─────────────────────────────────────────────
# 5. Verify data
# ─────────────────────────────────────────────
def verify_data(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT id, filename, created_at, LEN(extracted_text) as text_length FROM documents")
    rows = cursor.fetchall()
    print("\n── Azure SQL Documents ──────────────────────")
    for row in rows:
        print(f"  ID: {row[0]} | File: {row[1]} | Created: {row[2]} | Text length: {row[3]} chars")
    print("─────────────────────────────────────────────\n")


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
if __name__ == "__main__":
    log.info("=== Azure SQL Setup Starting ===")

    log.info("Connecting to Azure SQL...")
    azure_conn = get_azure_connection()
    log.info("Connected successfully!")

    create_table(azure_conn)

    rows = read_from_sqlite()

    insert_into_azure(azure_conn, rows)

    verify_data(azure_conn)

    azure_conn.close()
    log.info("=== Azure SQL Setup Complete ===")
