# Architecture

Sovereign Document Assistant is a Streamlit RAG application with local ingestion, local embeddings, local vector storage, and OpenAI-compatible generation.

## High-Level Flow

```text
User uploads PDF/CSV
  -> app.py receives file from Streamlit chat input
  -> rag_engine.py extracts text or rows
  -> rag_engine.py splits text into chunks
  -> sentence-transformers creates local embeddings
  -> ChromaDB stores vectors locally
  -> user asks a question
  -> query is embedded locally
  -> ChromaDB returns top-k chunks
  -> privacy.py optionally redacts retrieved context
  -> llm_provider.py calls OpenAI-compatible endpoint
  -> app.py renders answer and sources
```

## Module Responsibilities

### `app.py`

Streamlit UI and application orchestration.

Responsibilities:

- Sets Streamlit page config.
- Defines visual styling.
- Manages session state.
- Handles chat messages.
- Accepts PDF/CSV uploads through `st.chat_input`.
- Calls `index_pdf` or `index_csv` depending on file type.
- Calls `answer_query` for user questions.
- Renders sources and privacy details.

Important session state keys:

- `messages`: chat history.
- `collection`: active Chroma collection object.
- `document_ready`: whether a file has been indexed.
- `index_summary`: current file metadata.
- `pending_prompt`: queues the first prompt so the UI switches into chat mode cleanly.
- `top_k`: number of chunks retrieved per query.
- `chunk_size`: chunk length used during indexing.
- `chunk_overlap`: overlap between chunks.

### `rag_engine.py`

Core retrieval pipeline.

Responsibilities:

- Extracts selectable text from PDFs.
- Parses CSV files into row text.
- Splits text into overlapping chunks.
- Loads the local embedding model.
- Embeds documents and queries locally.
- Persists vectors to `ChromaDB`.
- Retrieves top-k relevant chunks.
- Formats retrieved context for generation.
- Returns answer, sources, privacy report, and raw retrieved chunks.

Default retrieval settings:

- `DEFAULT_CHUNK_SIZE = 500`
- `DEFAULT_CHUNK_OVERLAP = 50`
- `DEFAULT_TOP_K = 3`

### `llm_provider.py`

OpenAI-compatible generation layer.

Responsibilities:

- Reads endpoint config from `.env`.
- Enforces endpoint policy through `privacy.evaluate_llm_policy`.
- Creates an OpenAI SDK client for any compatible endpoint.
- Sends bounded prompts that require answers from context only.
- Uses low temperature for more deterministic responses.

Security prompt behavior:

- Do not use outside knowledge.
- Do not guess.
- If answer is absent, return the fallback sentence.

### `privacy.py`

Prototype privacy controls.

Responsibilities:

- Detects whether an endpoint is local.
- Blocks external endpoints when strict local mode is enabled.
- Applies lightweight regex redaction.
- Returns privacy reports for UI display.

Redaction patterns include:

- Email addresses
- Moroccan phone-like numbers
- IBAN-like strings
- 24-digit RIB-like strings
- Card-like numbers
- CNIE-like IDs

## Data Storage

### ChromaDB

Vectors are persisted locally under:

```text
./chroma_db
```

The collection name comes from:

```env
CHROMA_COLLECTION_NAME=secure_enterprise_documents
```

The app currently resets the active collection when indexing a new uploaded file.

### Uploaded Files

Uploaded files are processed in memory through Streamlit's uploaded file object. The app does not intentionally save uploaded source files to disk.

## PDF Handling

PDF extraction uses `pypdf`.

Limitations:

- Works best with selectable text PDFs.
- Does not perform OCR.
- Scanned PDFs should be OCR'd before upload.

Metadata generated per chunk:

- `source`: original file name.
- `page`: PDF page number.
- `chunk`: chunk index within the page.

## CSV Handling

CSV parsing uses Python's standard `csv` module.

Behavior:

- Attempts delimiter sniffing.
- Attempts header detection.
- Decodes with `utf-8-sig`, `utf-8`, then `latin-1`.
- Converts each row into searchable text like:

```text
Row 2: name: Alice; amount: 100
```

Metadata generated per chunk:

- `source`: original file name.
- `page`: CSV row number, displayed as row in the UI.
- `chunk`: chunk index within the row text.

## Environment Variables

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | API key for external provider, or placeholder for local endpoint. |
| `OPENAI_BASE_URL` | OpenAI-compatible endpoint base URL. |
| `OPENAI_MODEL_NAME` | Chat model name. |
| `OPENAI_REQUEST_TIMEOUT_SECONDS` | Request timeout. |
| `EMBEDDING_MODEL_NAME` | Local sentence-transformer model. |
| `CHROMA_PERSIST_DIR` | Local ChromaDB persistence path. |
| `CHROMA_COLLECTION_NAME` | ChromaDB collection name. |
| `LLM_MODE` | `api` or `strict_local`. |
| `ALLOW_EXTERNAL_LLM` | Allows or blocks non-local endpoints. |
| `ENABLE_REDACTION` | Enables regex redaction before generation. |

## Security Boundary

Local operations:

- File extraction
- CSV parsing
- Chunking
- Embedding
- Vector storage
- Retrieval

Potential external operation:

- Generation call to `OPENAI_BASE_URL`

Only retrieved context is sent to the LLM endpoint, but if that endpoint is external, the retrieved content still leaves the machine.


## Future Improvements

- Multi-file indexing and source filtering.
- OCR support for scanned PDFs.
- Table-aware PDF extraction.
- CSV numeric analysis tools.
- Local model presets for Ollama, LM Studio, and vLLM.
- Admin UI for retrieval settings.
- Exportable source citations.
- Stronger enterprise DLP integration.
