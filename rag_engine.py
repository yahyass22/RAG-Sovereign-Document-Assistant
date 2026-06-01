from __future__ import annotations

import hashlib
import csv
import io
import os
import re
from dataclasses import dataclass
from typing import Any

import chromadb
from dotenv import load_dotenv
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

from llm_provider import generate_answer, get_llm_config
from privacy import prepare_context_for_llm


DEFAULT_CHUNK_SIZE = 500
DEFAULT_CHUNK_OVERLAP = 50
DEFAULT_TOP_K = 3
FALLBACK_ANSWER = "I cannot find that information in the secure document data."

_embedding_model: SentenceTransformer | None = None
_embedding_model_name: str | None = None


@dataclass(frozen=True)
class DocumentChunk:
    """A locally generated document chunk with flat ChromaDB metadata."""

    id: str
    text: str
    metadata: dict[str, str | int | float | bool]


def normalize_text(text: str) -> str:
    """Normalize whitespace while keeping text readable for retrieval."""
    return re.sub(r"\s+", " ", text).strip()


def extract_pages_from_pdf(uploaded_file: Any) -> list[dict[str, str | int]]:
    """Extract text page-by-page from a Streamlit-uploaded PDF file."""
    try:
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)

        reader = PdfReader(uploaded_file)
        pages: list[dict[str, str | int]] = []
        for page_number, page in enumerate(reader.pages, start=1):
            page_text = normalize_text(page.extract_text() or "")
            if page_text:
                pages.append({"page": page_number, "text": page_text})

        if not pages:
            raise ValueError(
                "No selectable text was found. Scanned PDFs need OCR before indexing."
            )

        return pages
    except Exception as exc:
        raise RuntimeError(f"Failed to read PDF file: {exc}") from exc


def extract_text_from_pdf(uploaded_file: Any) -> str:
    """Extract all readable text from an uploaded PDF."""
    pages = extract_pages_from_pdf(uploaded_file)
    return "\n\n".join(str(page["text"]) for page in pages)


def _decode_uploaded_text(uploaded_file: Any) -> str:
    """Decode an uploaded text file with a practical UTF-8 first strategy."""
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)

    raw = uploaded_file.getvalue() if hasattr(uploaded_file, "getvalue") else uploaded_file.read()
    if isinstance(raw, str):
        return raw

    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError("Could not decode the uploaded CSV file.")


def _normalize_csv_headers(headers: list[str], width: int) -> list[str]:
    normalized: list[str] = []
    seen: dict[str, int] = {}
    for index in range(width):
        header = normalize_text(headers[index]) if index < len(headers) else ""
        header = header or f"Column {index + 1}"
        count = seen.get(header, 0)
        seen[header] = count + 1
        normalized.append(f"{header} {count + 1}" if count else header)
    return normalized


def extract_rows_from_csv(uploaded_file: Any) -> list[dict[str, str | int]]:
    """Extract CSV rows as searchable text records."""
    try:
        csv_text = _decode_uploaded_text(uploaded_file)
        sample = csv_text[:4096]
        try:
            dialect = csv.Sniffer().sniff(sample)
        except csv.Error:
            dialect = csv.excel

        reader = csv.reader(io.StringIO(csv_text), dialect)
        rows = [row for row in reader if any(cell.strip() for cell in row)]
        if not rows:
            raise ValueError("The CSV file is empty.")

        width = max(len(row) for row in rows)
        try:
            has_header = csv.Sniffer().has_header(sample)
        except csv.Error:
            has_header = len(rows) > 1
        if has_header and len(rows) == 1:
            has_header = False

        headers = _normalize_csv_headers(rows[0] if has_header else [], width)
        data_rows = rows[1:] if has_header else rows
        row_offset = 2 if has_header else 1
        extracted_rows: list[dict[str, str | int]] = []

        for index, row in enumerate(data_rows, start=row_offset):
            values = row + [""] * (width - len(row))
            parts = [
                f"{header}: {normalize_text(value)}"
                for header, value in zip(headers, values)
                if normalize_text(value)
            ]
            if parts:
                extracted_rows.append({"page": index, "text": f"Row {index}: " + "; ".join(parts)})

        if not extracted_rows:
            raise ValueError("No readable rows were found in the CSV file.")

        return extracted_rows
    except Exception as exc:
        raise RuntimeError(f"Failed to read CSV file: {exc}") from exc


def split_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Split text into overlapping chunks for semantic retrieval."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if overlap < 0:
        raise ValueError("overlap cannot be negative.")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size.")

    clean_text = normalize_text(text)
    if not clean_text:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(clean_text):
        end = start + chunk_size
        chunk = clean_text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(clean_text):
            break
        start = end - overlap

    return chunks


def split_pages_into_chunks(
    pages: list[dict[str, str | int]],
    source_name: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[DocumentChunk]:
    """Split extracted PDF pages into metadata-rich chunks."""
    document_chunks: list[DocumentChunk] = []

    for page in pages:
        page_number = int(page["page"])
        page_text = str(page["text"])
        for chunk_index, chunk_text in enumerate(
            split_text(page_text, chunk_size=chunk_size, overlap=overlap), start=1
        ):
            digest = hashlib.sha256(
                f"{source_name}:{page_number}:{chunk_index}:{chunk_text}".encode("utf-8")
            ).hexdigest()[:24]
            document_chunks.append(
                DocumentChunk(
                    id=f"chunk-{digest}",
                    text=chunk_text,
                    metadata={
                        "source": source_name,
                        "page": page_number,
                        "chunk": chunk_index,
                    },
                )
            )

    if not document_chunks:
        raise ValueError("No valid chunks were generated from the PDF.")

    return document_chunks


def get_embedding_model(model_name: str | None = None) -> SentenceTransformer:
    """Load the lightweight local embedding model once per process."""
    global _embedding_model, _embedding_model_name

    load_dotenv()
    resolved_model_name = model_name or os.getenv(
        "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
    )

    if _embedding_model is None or _embedding_model_name != resolved_model_name:
        try:
            _embedding_model = SentenceTransformer(resolved_model_name)
            _embedding_model_name = resolved_model_name
        except Exception as exc:
            raise RuntimeError(f"Failed to load local embedding model: {exc}") from exc

    return _embedding_model


def embed_texts(texts: list[str], model_name: str | None = None) -> list[list[float]]:
    """Generate local embeddings for text without sending documents to an API."""
    if not texts:
        return []

    try:
        model = get_embedding_model(model_name)
        embeddings = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return embeddings.tolist()
    except Exception as exc:
        raise RuntimeError(f"Failed to generate local embeddings: {exc}") from exc


def get_chroma_collection(
    collection_name: str | None = None,
    persist_dir: str | None = None,
    reset_existing: bool = False,
) -> Any:
    """Initialize a local persistent ChromaDB collection."""
    load_dotenv()
    resolved_collection_name = collection_name or os.getenv(
        "CHROMA_COLLECTION_NAME", "secure_enterprise_documents"
    )
    resolved_persist_dir = persist_dir or os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")

    try:
        os.makedirs(resolved_persist_dir, exist_ok=True)
        client = chromadb.PersistentClient(path=resolved_persist_dir)

        if reset_existing:
            try:
                client.delete_collection(resolved_collection_name)
            except Exception:
                pass

        return client.get_or_create_collection(
            name=resolved_collection_name,
            metadata={"hnsw:space": "cosine"},
        )
    except Exception as exc:
        raise RuntimeError(f"Failed to initialize ChromaDB collection: {exc}") from exc


def store_chunks(collection: Any, chunks: list[DocumentChunk]) -> None:
    """Embed chunks locally and store them in ChromaDB."""
    if not chunks:
        raise ValueError("Cannot store an empty chunk list.")

    try:
        documents = [chunk.text for chunk in chunks]
        embeddings = embed_texts(documents)
        collection.add(
            ids=[chunk.id for chunk in chunks],
            documents=documents,
            metadatas=[chunk.metadata for chunk in chunks],
            embeddings=embeddings,
        )
    except Exception as exc:
        raise RuntimeError(f"Failed to store chunks in ChromaDB: {exc}") from exc


def index_pdf(
    uploaded_file: Any,
    collection_name: str | None = None,
    persist_dir: str | None = None,
    reset_existing: bool = True,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> dict[str, Any]:
    """Run the full local ingestion pipeline for a PDF file."""
    source_name = getattr(uploaded_file, "name", "uploaded_document.pdf")
    pages = extract_pages_from_pdf(uploaded_file)
    chunks = split_pages_into_chunks(
        pages,
        source_name=source_name,
        chunk_size=chunk_size,
        overlap=overlap,
    )
    collection = get_chroma_collection(
        collection_name=collection_name,
        persist_dir=persist_dir,
        reset_existing=reset_existing,
    )
    store_chunks(collection, chunks)

    return {
        "collection": collection,
        "document_name": source_name,
        "file_type": "PDF",
        "page_count": len(pages),
        "chunk_count": len(chunks),
        "persist_dir": persist_dir or os.getenv("CHROMA_PERSIST_DIR", "./chroma_db"),
    }


def index_csv(
    uploaded_file: Any,
    collection_name: str | None = None,
    persist_dir: str | None = None,
    reset_existing: bool = True,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> dict[str, Any]:
    """Run the full local ingestion pipeline for a CSV file."""
    source_name = getattr(uploaded_file, "name", "uploaded_data.csv")
    rows = extract_rows_from_csv(uploaded_file)
    chunks = split_pages_into_chunks(
        rows,
        source_name=source_name,
        chunk_size=chunk_size,
        overlap=overlap,
    )
    collection = get_chroma_collection(
        collection_name=collection_name,
        persist_dir=persist_dir,
        reset_existing=reset_existing,
    )
    store_chunks(collection, chunks)

    return {
        "collection": collection,
        "document_name": source_name,
        "file_type": "CSV",
        "page_count": len(rows),
        "chunk_count": len(chunks),
        "persist_dir": persist_dir or os.getenv("CHROMA_PERSIST_DIR", "./chroma_db"),
    }


def retrieve_relevant_chunks(
    query: str,
    collection: Any,
    top_k: int = DEFAULT_TOP_K,
) -> list[dict[str, Any]]:
    """Retrieve the top-k most relevant local chunks from ChromaDB."""
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    try:
        if collection.count() == 0:
            raise ValueError("The vector store is empty. Upload and index a PDF first.")

        query_embedding = embed_texts([query])[0]
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
    except Exception as exc:
        raise RuntimeError(f"Failed to retrieve relevant chunks: {exc}") from exc

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    retrieved: list[dict[str, Any]] = []
    for document, metadata, distance in zip(documents, metadatas, distances):
        score = max(0.0, min(1.0, 1.0 - float(distance)))
        retrieved.append(
            {
                "text": document,
                "metadata": metadata or {},
                "distance": float(distance),
                "score": score,
            }
        )

    return retrieved


def format_context(chunks: list[dict[str, Any]]) -> str:
    """Format retrieved chunks as bounded context with source metadata."""
    context_blocks: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        metadata = chunk.get("metadata", {})
        source = metadata.get("source", "unknown")
        page = metadata.get("page", "unknown")
        chunk_number = metadata.get("chunk", "unknown")
        text = chunk.get("text", "")
        context_blocks.append(
            f"[Context {index} | Source: {source} | Page: {page} | Chunk: {chunk_number}]\n{text}"
        )
    return "\n\n".join(context_blocks)


def answer_query(
    query: str,
    collection: Any,
    top_k: int = DEFAULT_TOP_K,
) -> dict[str, Any]:
    """Retrieve local context, enforce privacy controls, and call the LLM adapter."""
    retrieved_chunks = retrieve_relevant_chunks(query, collection, top_k=top_k)
    if not retrieved_chunks:
        return {
            "answer": FALLBACK_ANSWER,
            "sources": [],
            "privacy_report": {},
            "retrieved_chunks": [],
        }

    raw_context = format_context(retrieved_chunks)
    llm_config = get_llm_config()
    safe_context, privacy_report = prepare_context_for_llm(
        raw_context,
        base_url=llm_config["base_url"],
    )

    if privacy_report.get("blocked"):
        raise RuntimeError(str(privacy_report.get("policy_message")))

    answer = generate_answer(query, safe_context)
    sources = [
        {
            "source": chunk.get("metadata", {}).get("source", "unknown"),
            "page": chunk.get("metadata", {}).get("page", "unknown"),
            "chunk": chunk.get("metadata", {}).get("chunk", "unknown"),
            "score": chunk.get("score", 0.0),
            "text": chunk.get("text", ""),
        }
        for chunk in retrieved_chunks
    ]

    return {
        "answer": answer,
        "sources": sources,
        "privacy_report": privacy_report,
        "retrieved_chunks": retrieved_chunks,
    }
