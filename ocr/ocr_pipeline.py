"""
OCR Pipeline — Iraya Energies Practical Exam
Converts a PDF to images, extracts text via Tesseract,
cleans it, and stores results in a local SQLite database.
"""

import os
import re
import logging
import sqlite3
from pathlib import Path
from datetime import datetime

import pytesseract
from pdf2image import convert_from_path
from PIL import Image

# ── Configure logging ──────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

# ── Windows paths ──────────────────────────────────────────
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\poppler\poppler-25.12.0\Library\bin"

# ── Database path ──────────────────────────────────────────
DB_PATH = r"C:\iraya-exam\db\iraya_docs.db"


# ─────────────────────────────────────────────
# 1. PDF → Images
# ─────────────────────────────────────────────
def pdf_to_images(pdf_path: str, dpi: int = 300):
    log.info("Converting PDF to images: %s", pdf_path)
    images = convert_from_path(pdf_path, dpi=dpi, poppler_path=POPPLER_PATH)
    log.info("  → %d page(s) rendered", len(images))
    return images


# ─────────────────────────────────────────────
# 2. Images → Raw text (Tesseract)
# ─────────────────────────────────────────────
def images_to_text(images) -> str:
    pages = []
    for idx, img in enumerate(images, start=1):
        log.info("  OCR page %d/%d ...", idx, len(images))
        page_text = pytesseract.image_to_string(img, lang="eng")
        pages.append(page_text)
    return "\n\n".join(pages)


# ─────────────────────────────────────────────
# 3. Clean extracted text
# ─────────────────────────────────────────────
def clean_text(raw: str) -> str:
    # Remove non-printable characters
    text = re.sub(r"[^\x09\x0A\x0D\x20-\x7E\u00A0-\uFFFF]", "", raw)
    # Fix hyphenated line breaks (e.g. "sus-\ntainable" → "sustainable")
    text = re.sub(r"-\n(\w)", r"\1", text)
    # Collapse more than 2 blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Strip trailing whitespace per line
    text = "\n".join(line.rstrip() for line in text.splitlines())
    return text.strip()


# ─────────────────────────────────────────────
# 4. Database setup
# ─────────────────────────────────────────────
def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)


def ensure_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            filename       TEXT    NOT NULL,
            extracted_text TEXT    NOT NULL,
            generated_tags TEXT    DEFAULT '',
            created_at     TEXT    NOT NULL
        )
    """)
    conn.commit()
    log.info("Database schema ready.")


def insert_document(conn, filename: str, extracted_text: str) -> int:
    cur = conn.execute(
        """
        INSERT INTO documents (filename, extracted_text, generated_tags, created_at)
        VALUES (?, ?, '', ?)
        """,
        (filename, extracted_text, datetime.utcnow().isoformat()),
    )
    conn.commit()
    log.info("Document saved to DB with id=%d", cur.lastrowid)
    return cur.lastrowid


# ─────────────────────────────────────────────
# 5. Main pipeline
# ─────────────────────────────────────────────
def run_pipeline(pdf_path: str):
    filename = Path(pdf_path).name

    log.info("=== Starting OCR Pipeline ===")
    images   = pdf_to_images(pdf_path)
    raw_text = images_to_text(images)
    cleaned  = clean_text(raw_text)

    log.info("Extracted %d characters after cleaning.", len(cleaned))

    # Preview first 500 characters
    print("\n── Extracted Text Preview ──────────────────")
    print(cleaned[:500])
    print("────────────────────────────────────────────\n")

    conn   = get_connection()
    ensure_schema(conn)
    doc_id = insert_document(conn, filename, cleaned)
    conn.close()

    log.info("=== Pipeline Complete. Document ID: %d ===", doc_id)
    return doc_id


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    PDF_PATH = r"C:\iraya-exam\data\2022-Sustainable-data-mining.pdf"
    run_pipeline(PDF_PATH)
