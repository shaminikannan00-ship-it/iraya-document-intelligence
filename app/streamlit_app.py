"""
Streamlit Frontend — Iraya Energies Practical Exam
Displays extracted text, generated tags, search functionality,
and Q&A using HuggingFace model from Azure SQL database.
"""

import streamlit as st
import pyodbc
from transformers import pipeline

# ── Page Config ────────────────────────────────────────────
st.set_page_config(
    page_title="Iraya Document Intelligence",
    page_icon="🛢️",
    layout="wide",
)

# ── Azure SQL Connection ───────────────────────────────────
AZURE_SQL_CONFIG = {
    "server":   "iraya-sql-server.database.windows.net",
    "database": "iraya-db",
    "username": "irayadmin",
    "password": "Iraya@2026!",
    "driver":   "{ODBC Driver 18 for SQL Server}",
}


# ─────────────────────────────────────────────
# DB Helper
# ─────────────────────────────────────────────
@st.cache_resource
def get_connection():
    conn_str = (
        f"DRIVER={AZURE_SQL_CONFIG['driver']};"
        f"SERVER={AZURE_SQL_CONFIG['server']};"
        f"DATABASE={AZURE_SQL_CONFIG['database']};"
        f"UID={AZURE_SQL_CONFIG['username']};"
        f"PWD={AZURE_SQL_CONFIG['password']};"
        f"Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
    )
    return pyodbc.connect(conn_str)


@st.cache_data
def fetch_all_documents():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, filename, extracted_text, generated_tags, created_at FROM documents")
    rows = cursor.fetchall()
    return rows


def search_documents(keyword: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, filename, extracted_text, generated_tags, created_at FROM documents WHERE extracted_text LIKE ?",
        (f"%{keyword}%",)
    )
    return cursor.fetchall()


# ─────────────────────────────────────────────
# Load QA Model
# ─────────────────────────────────────────────
@st.cache_resource
def load_qa_model():
    return pipeline(
        "zero-shot-classification",
        model="facebook/bart-large-mnli",
    )


# ─────────────────────────────────────────────
# UI
# ─────────────────────────────────────────────

# Header
st.title("🛢️ Iraya Document Intelligence System")
st.markdown("**Intelligent Document Tagging & Querying** — Powered by OCR + HuggingFace LLM + Azure SQL")
st.divider()

# Sidebar
st.sidebar.image("https://iraya.ai/wp-content/uploads/2021/09/iraya-logo.png", width=150)
st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Go to",
    ["📄 Documents", "🔍 Search", "🤖 Ask a Question"]
)

# ─────────────────────────────────────────────
# Page 1: Documents
# ─────────────────────────────────────────────
if page == "📄 Documents":
    st.header("📄 Extracted Documents")

    with st.spinner("Loading documents from Azure SQL..."):
        documents = fetch_all_documents()

    if not documents:
        st.warning("No documents found in the database.")
    else:
        st.success(f"Found {len(documents)} document(s) in Azure SQL")

        for doc in documents:
            doc_id, filename, extracted_text, generated_tags, created_at = doc

            with st.expander(f"📑 {filename}  |  ID: {doc_id}  |  {created_at[:10]}"):

                # Tags section
                st.subheader("🏷️ Generated Tags")
                if generated_tags:
                    tags = [t.strip() for t in generated_tags.split(",")]
                    tag_html = " ".join(
                        f'<span style="background-color:#1f4e79;color:white;padding:4px 10px;border-radius:12px;margin:3px;display:inline-block;font-size:13px">{tag}</span>'
                        for tag in tags
                    )
                    st.markdown(tag_html, unsafe_allow_html=True)
                else:
                    st.info("No tags generated yet.")

                st.divider()

                # Extracted text section
                st.subheader("📝 Extracted Text")
                st.text_area(
                    label="",
                    value=extracted_text,
                    height=300,
                    key=f"text_{doc_id}"
                )

# ─────────────────────────────────────────────
# Page 2: Search
# ─────────────────────────────────────────────
elif page == "🔍 Search":
    st.header("🔍 Search Documents")

    keyword = st.text_input(
        "Enter a keyword to search in extracted text:",
        placeholder="e.g. formation pressure, OCR, basin..."
    )

    if keyword:
        with st.spinner(f"Searching for '{keyword}'..."):
            results = search_documents(keyword)

        if results:
            st.success(f"Found {len(results)} result(s) for **'{keyword}'**")
            for doc in results:
                doc_id, filename, extracted_text, generated_tags, created_at = doc

                with st.expander(f"📑 {filename}  |  ID: {doc_id}"):
                    # Highlight keyword in text
                    snippet_start = extracted_text.lower().find(keyword.lower())
                    if snippet_start != -1:
                        snippet = extracted_text[max(0, snippet_start-100):snippet_start+300]
                        st.markdown(f"**...{snippet}...**")

                    st.divider()
                    st.markdown(f"**Tags:** {generated_tags}")
        else:
            st.warning(f"No results found for **'{keyword}'**")

# ─────────────────────────────────────────────
# Page 3: Ask a Question
# ─────────────────────────────────────────────
elif page == "🤖 Ask a Question":
    st.header("🤖 Ask a Question")
    st.markdown("Ask any question about the documents. The AI will find the most relevant answer.")

    with st.spinner("Loading documents..."):
        documents = fetch_all_documents()

    if not documents:
        st.warning("No documents found.")
    else:
        question = st.text_input(
            "Your question:",
            placeholder="e.g. What geological parameters were extracted?"
        )

        if question:
            with st.spinner("Thinking... 🤔"):
                # Use document text as context
                doc_id, filename, extracted_text, generated_tags, created_at = documents[0]

                # Use zero-shot classification to find relevant answer
                classifier = load_qa_model()

                # Generate candidate answers from text chunks
                chunks = [
                    extracted_text[i:i+200]
                    for i in range(0, min(len(extracted_text), 2000), 200)
                ]

                result = classifier(
                    question,
                    candidate_labels=chunks,
                    multi_label=False,
                )

                best_answer = result["labels"][0]

            st.subheader("💡 Most Relevant Answer:")
            st.info(best_answer)

            st.divider()
            st.markdown(f"**Source document:** {filename}")
            st.markdown(f"**Tags:** {generated_tags}")

# Footer
st.divider()
st.markdown(
    "<center><small>Iraya Energies — Intelligent Document Tagging & Querying System | Built with Streamlit + HuggingFace + Azure SQL</small></center>",
    unsafe_allow_html=True
)
