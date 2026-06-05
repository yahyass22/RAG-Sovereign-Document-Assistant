<p align="center">
  <img src="docs/assistant header.png" width="100%" alt="Sovereign Document Assistant Header">
</p>

<p align="center">
  <h1 align="center">Sovereign Document Intelligence</h1>
  <p align="center">
    <strong>Enterprise-grade RAG for regulated institutions.</strong><br>
    Secure your sensitive PDF and CSV data with absolute residency and total control.
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Security-Institutional-blue?style=for-the-badge&logo=shield" alt="Institutional Security">
  <img src="https://img.shields.io/badge/Identity-Sovereign-slate?style=for-the-badge&logo=world" alt="Sovereign Identity">
  <img src="https://img.shields.io/badge/Privacy-Local--First-emerald?style=for-the-badge&logo=lock" alt="Local First">
</p>

---

### 🏛️ The Business Problem

Regulated institutions like **banks, hospitals, and public-sector teams** face a critical friction: the need for advanced document Q&A and AI productivity vs. the strict requirements for **data residency and privacy**. Sending sensitive internal documents to public LLMs is often a non-starter for compliance and security teams.

### 🛡️ The Sovereign Solution

Sovereign Document Assistant (SDA) is a **local-first RAG engine** designed to bridge this gap. By keeping parsing, embedding, and retrieval entirely within your controlled infrastructure, SDA ensures that your most sensitive data never leaves your domain. It provides the power of frontier LLMs with the safety of local execution.

---

<table align="center">
  <tr>
    <td width="50%" valign="top">
      <h4>🏛️ Institutional Security</h4>
      <p>Air-gapped ingestion and local-only processing. Your files are parsed and indexed without external telemetry or data leaks.</p>
    </td>
    <td width="50%" valign="top">
      <h4>🌐 Sovereign Identity</h4>
      <p>Total data residency. Your knowledge remains in your local ChromaDB, managed entirely by your internal protocols.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h4>📄 Auditable Evidence</h4>
      <p>Precise row and page-level grounding. Every answer is backed by verifiable source citations directly from your uploaded documents.</p>
    </td>
    <td width="50%" valign="top">
      <h4>🔒 Privacy-First Retrieval</h4>
      <p>Context-only generation. Only small, retrieved chunks reach the LLM endpoint; the full source file never leaves your machine.</p>
    </td>
  </tr>
</table>

---

## What It Does

- **Secure Ingestion**: Extracts text locally from PDFs with `pypdf` and parses CSVs with standard Python modules.
- **Local Embeddings**: Generates vector representations locally with `sentence-transformers`.
- **Private Vector Store**: Stores vectors locally in `ChromaDB` under `./chroma_db`.
- **Grounded Answers**: Sends only the most relevant context to your configured OpenAI-compatible LLM endpoint.
- **Full Transparency**: Shows source evidence with page numbers (PDFs) and row numbers (CSVs).
- **Pattern Redaction**: Applies lightweight redaction for sensitive patterns (IBAN, CNIE, Phone) before generation.

## Current UI

- Streamlit chat interface with a modern, institution-ready aesthetic.
- PDF/CSV file attachment through the chat box.
- Follow-up input stays visible at the bottom after chat starts.
- Suggested starter prompts for quick document analysis.
- Active source line shows currently indexed file and chunk metadata.
- Source expanders show retrieved evidence for auditability.

## Architecture

```text
PDF / CSV upload
  -> local text extraction / CSV row parsing
  -> local chunking
  -> local sentence-transformer embeddings
  -> local ChromaDB vector store
  -> query embedding
  -> top-k local retrieval
  -> optional redaction
  -> OpenAI-compatible LLM generation
  -> grounded answer + source evidence
```

## Project Structure

```text
.
├── app.py                  # Streamlit UI and app orchestration
├── rag_engine.py           # PDF/CSV indexing, embeddings, ChromaDB, retrieval
├── llm_provider.py         # OpenAI-compatible LLM client and secure prompt
├── privacy.py              # Endpoint policy checks and lightweight redaction
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .streamlit/config.toml  # Streamlit light theme config
├── assets/                 # Local SVG avatars
├── chroma_db/              # Local persisted vector store, gitignored
└── docs/
    ├── USER_GUIDE.md
    └── ARCHITECTURE.md
```

## Requirements

- Python 3.11 recommended.
- Windows PowerShell examples are shown below.
- A configured OpenAI-compatible generation endpoint.
- Enough disk space for the virtual environment and local embedding model cache.

## Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Create `.env` from the template:

```powershell
Copy-Item .env.example .env
```

## Configuration

Default `.env` shape:

```env
OPENAI_API_KEY=replace_with_your_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL_NAME=gpt-4o-mini
OPENAI_REQUEST_TIMEOUT_SECONDS=45

EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
CHROMA_PERSIST_DIR=./chroma_db
CHROMA_COLLECTION_NAME=secure_enterprise_documents

LLM_MODE=api
ALLOW_EXTERNAL_LLM=true
ENABLE_REDACTION=true
```

## Run

```powershell
streamlit run app.py
```

## Documentation

- [docs/USER_GUIDE.md](docs/USER_GUIDE.md): end-user workflow and demo script.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): technical architecture and module responsibilities.

## Verification

```powershell
.\.venv\Scripts\python.exe -c "from streamlit.testing.v1 import AppTest; app = AppTest.from_file('app.py'); app.run(timeout=60); print(len(app.exception))"
```
