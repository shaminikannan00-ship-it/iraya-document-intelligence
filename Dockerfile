# ── Base image ────────────────────────────────────────────
FROM python:3.11-slim

# ── Metadata ───────────────────────────────────────────────
LABEL maintainer="Iraya Energies Practical Exam"
LABEL description="OCR Pipeline using Tesseract + pdf2image"

# ── System dependencies ────────────────────────────────────
# Tesseract OCR + Poppler (pdf2image dependency) + clean up
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# ── Working directory ──────────────────────────────────────
WORKDIR /app

# ── Python dependencies ────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Copy OCR script ────────────────────────────────────────
COPY ocr/ocr_pipeline_docker.py ./ocr/ocr_pipeline_docker.py

# ── Copy input PDF ─────────────────────────────────────────
COPY data/2022-Sustainable-data-mining.pdf ./data/2022-Sustainable-data-mining.pdf

# ── Create output directory for DB ────────────────────────
RUN mkdir -p /app/db

# ── Run the OCR pipeline ───────────────────────────────────
CMD ["python", "ocr/ocr_pipeline_docker.py"]
