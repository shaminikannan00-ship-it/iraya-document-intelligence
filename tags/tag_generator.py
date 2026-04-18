"""
Tag Generation — Iraya Energies Practical Exam
Retrieves extracted text from Azure SQL, generates 5-15 descriptive
tags using HuggingFace, and saves tags back to Azure SQL.
"""

import pyodbc
import logging
from transformers import pipeline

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


# ─────────────────────────────────────────────
# 1. Connect to Azure SQL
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
# 2. Retrieve text from Azure SQL
# ─────────────────────────────────────────────
def fetch_documents(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT id, filename, extracted_text FROM documents")
    rows = cursor.fetchall()
    log.info("Fetched %d document(s) from Azure SQL.", len(rows))
    return rows


# ─────────────────────────────────────────────
# 3. Generate tags using zero-shot-classification
# ─────────────────────────────────────────────
def generate_tags(text: str, classifier) -> str:
    # Candidate tags relevant to oil & gas / data mining domain
    candidate_labels = [
        "data mining", "machine learning", "artificial intelligence",
        "OCR", "natural language processing", "geoscience",
        "oil and gas", "basin analysis", "formation pressure",
        "formation temperature", "lithology", "seismic",
        "data visualization", "API connectivity", "unstructured data",
        "deep learning", "parameter extraction", "reservoir characterization",
        "carbon storage", "data sustainability"
    ]

    # Truncate text to first 512 chars for the model
    snippet = text[:512]

    result = classifier(
        snippet,
        candidate_labels=candidate_labels,
        multi_label=True,
    )

    # Pick top 10 tags with score > 0.3
    tags = [
        label for label, score in zip(result["labels"], result["scores"])
        if score > 0.3
    ][:10]

    # Ensure at least 5 tags
    if len(tags) < 5:
        tags = result["labels"][:5]

    return ", ".join(tags)


# ─────────────────────────────────────────────
# 4. Save tags back to Azure SQL
# ─────────────────────────────────────────────
def save_tags(conn, doc_id: int, tags: str):
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE documents SET generated_tags = ? WHERE id = ?",
        (tags, doc_id)
    )
    conn.commit()
    log.info("Tags saved for document id=%d", doc_id)


# ─────────────────────────────────────────────
# 5. Main
# ─────────────────────────────────────────────
if __name__ == "__main__":
    log.info("=== Tag Generation Starting ===")

    # Load zero-shot classification pipeline
    log.info("Loading facebook/bart-large-mnli model (downloading if first time)...")
    classifier = pipeline(
        "zero-shot-classification",
        model="facebook/bart-large-mnli",
    )
    log.info("Model loaded successfully!")

    # Connect to Azure SQL
    conn = get_azure_connection()
    log.info("Connected to Azure SQL.")

    # Fetch documents
    documents = fetch_documents(conn)

    # Generate and save tags for each document
    for doc_id, filename, extracted_text in documents:
        log.info("Generating tags for: %s", filename)
        tags = generate_tags(extracted_text, classifier)
        log.info("Generated tags: %s", tags)
        save_tags(conn, doc_id, tags)

        print(f"\n── Tags for '{filename}' ──────────────────")
        print(tags)
        print("──────────────────────────────────────────\n")

    conn.close()
    log.info("=== Tag Generation Complete ===")
