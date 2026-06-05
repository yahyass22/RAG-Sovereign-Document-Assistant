# Sovereign Document Assistant

Local-first RAG document assistant built with Streamlit for querying PDF and CSV files. The app indexes uploaded files locally, retrieves relevant chunks from a local ChromaDB vector store, and uses an OpenAI-compatible chat completion endpoint to generate grounded answers.

The prototype is positioned for regulated Moroccan institutions such as banks, hospitals, insurers, public-sector teams, and internal operations groups that need document Q&A without sending full files to a public chatbot.

## What It Does

- Accepts PDF and CSV uploads from the chat input.
- Extracts text locally from PDFs with `pypdf`.
- Parses CSV rows locally with Python's standard `csv` module.
- Splits extracted text into chunks.
- Generates embeddings locally with `sentence-transformers`.
- Stores vectors locally in ChromaDB under `./chroma_db`.
- Retrieves the top relevant chunks for each question.
- Sends only retrieved context to the configured OpenAI-compatible LLM endpoint.
- Shows source evidence with page numbers for PDFs and row numbers for CSVs.
- Applies lightweight redaction before generation when enabled.

## Current UI

- Streamlit chat interface.
- PDF/CSV file attachment through the chat box.
- Follow-up input stays visible at the bottom after chat starts.
- Suggested starter prompts:
  - Summarize this document
  - Extract key obligations
  - Find financial limits
  - List responsible teams
- Active source line shows the currently indexed file and indexed chunk count.
- Source expanders show retrieved evidence.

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
- Windows PowerShell examples are shown below because this project was built on Windows.
- A configured OpenAI-compatible generation endpoint.
- Enough disk space for the virtual environment and local embedding model cache.

Python 3.14 is not recommended for this project because some dependencies can fail to build on it. Python 3.11 is the safest target.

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

Edit `.env` with your endpoint settings.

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

### External API Mode

Use this for demos with synthetic or non-confidential documents:

```env
LLM_MODE=api
ALLOW_EXTERNAL_LLM=true
```

### Strict Local Mode

Use this when the generation endpoint is local or private:

```env
OPENAI_BASE_URL=http://localhost:1234/v1
OPENAI_MODEL_NAME=local-model-name
OPENAI_API_KEY=local-not-needed
LLM_MODE=strict_local
ALLOW_EXTERNAL_LLM=false
```

`strict_local` blocks non-local endpoints unless `OPENAI_BASE_URL` points to localhost.

## Run

```powershell
streamlit run app.py
```

Or with the project virtual environment:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open:

```text
http://127.0.0.1:8501
```

## How To Use

1. Start the Streamlit app.
2. Attach a PDF or CSV using the chat input.
3. Wait for local indexing to complete.
4. Ask a question about the uploaded file.
5. Open `Sources` under the assistant response to inspect retrieved evidence.
6. Upload another file to replace the active index.

See [docs/USER_GUIDE.md](docs/USER_GUIDE.md) for a more detailed walkthrough.

## Privacy And Security Positioning

This is a local-first prototype, not a certified compliance product.

Local by design:

- File parsing runs locally.
- Chunking runs locally.
- Embeddings run locally.
- Vector storage runs locally.
- Retrieval runs locally.

Generation boundary:

- The configured LLM endpoint receives only retrieved chunks, not the full uploaded file.
- If the endpoint is external, retrieved context still leaves the machine.
- Use synthetic, public, or redacted documents when using an external endpoint.
- For real confidential data, use a local/private OpenAI-compatible endpoint and institution-approved controls.

Prototype redaction covers common patterns:

- Emails
- Moroccan phone-like numbers
- IBAN-like strings
- 24-digit RIB-like strings
- Card-like numbers
- CNIE-like IDs

This redaction is helpful for demos but is not a replacement for enterprise DLP.

## Known Limitations

- Scanned PDFs are not OCR'd. They must contain selectable text.
- CSV support converts rows into text records; it is not a spreadsheet analysis engine.
- Only one active uploaded file/index is used at a time.
- The UI uses Streamlit's native widgets; some deep visual customization is limited by Streamlit internals.
- External LLM endpoints can time out depending on provider/model latency.
- Redaction is pattern-based and not exhaustive.

## Troubleshooting

### ImportError after code changes

Restart Streamlit. Streamlit can keep old module state after files change.

```powershell
Get-CimInstance Win32_Process -Filter "name = 'python.exe' OR name = 'pythonw.exe'" | Where-Object { $_.CommandLine -like '*streamlit*app.py*' }
```

Stop stale processes if needed, then restart the app.

### Python compile fails with no space left on device

The virtual environment and ML dependencies are large. Free disk space or run syntax checks without bytecode:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -c "from pathlib import Path; compile(Path('app.py').read_text(), 'app.py', 'exec'); print('syntax_ok')"
```

### LLM timeout

Increase timeout or use a faster model:

```env
OPENAI_REQUEST_TIMEOUT_SECONDS=60
```

### Empty PDF result

The PDF is probably scanned or image-only. Run OCR first, then upload the OCR'd PDF.

## Documentation

- [docs/USER_GUIDE.md](docs/USER_GUIDE.md): end-user workflow and demo script.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): technical architecture, module responsibilities, and data flow.

## Verification Commands

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -c "from pathlib import Path; [compile(Path(p).read_text(encoding='utf-8'), p, 'exec') for p in ('app.py','rag_engine.py','llm_provider.py','privacy.py')]; print('syntax_ok')"
```

```powershell
.\.venv\Scripts\python.exe -c "from streamlit.testing.v1 import AppTest; app = AppTest.from_file('app.py'); app.run(timeout=60); print(len(app.exception))"
```
