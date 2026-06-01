# User Guide

This guide explains how to use Sovereign Document Assistant as an end user or demo presenter.

## Start The App

Run the app from the project directory:

```powershell
streamlit run app.py
```

Open the local URL shown by Streamlit, usually:

```text
http://127.0.0.1:8501
```

## Upload A File

Use the attachment button in the chat input.

Supported file types:

- PDF
- CSV

After upload, the app indexes the file locally. The active source line shows the file name and indexing stats.

## Ask Questions

You can ask natural language questions such as:

- Summarize this document.
- What are the key obligations?
- Which rows mention cloud infrastructure?
- What financial limits are listed?
- Who is responsible for this procedure?
- Which policy deadlines appear in the document?

The assistant answers using retrieved document context only. If it cannot find the information, it should say:

```text
I cannot find that information in the secure document data.
```

## Use Suggested Prompts

The landing screen includes starter prompts:

- Summarize this document
- Extract key obligations
- Find financial limits
- List responsible teams

These are shortcuts for common document review tasks.

## Read Sources

Assistant responses can include a `Sources` expander.

For PDFs, sources show:

- File name
- Page number
- Chunk number
- Relevance score
- Text excerpt

For CSV files, sources show:

- File name
- Row number
- Chunk number
- Relevance score
- Row-derived text excerpt

Use this to verify that the answer is grounded in the uploaded file.

## Upload A New File

Uploading a new PDF or CSV replaces the active local collection because the app currently indexes one active file at a time.

If you need multi-file search, that is a future enhancement.

## Demo Script

1. Open the app.
2. Upload a synthetic PDF or CSV.
3. Point out that parsing, embeddings, vector storage, and retrieval are local.
4. Ask `Summarize this document`.
5. Open the `Sources` expander to show evidence.
6. Ask a specific question that should be answerable from the file.
7. Ask a question that is not in the file to show the safe fallback behavior.
8. Explain the generation endpoint can be switched to a private/local model.

## Good Demo Files

Use synthetic or non-confidential files such as:

- HR policy sample
- Procurement policy sample
- Hospital operations sample
- Cost projection CSV
- Compliance checklist CSV
- Internal procedure mock document

Do not use real confidential data with a public API endpoint.

## Common Issues

### The app says no selectable text was found

The PDF is likely scanned. OCR the PDF first.

### The answer is too general

Ask a more specific question, or check the sources to see whether relevant chunks were retrieved.

### The app says it cannot find the answer

The answer may not exist in the uploaded file, or the relevant text may not have been extracted clearly.

### The model times out

Use a faster model or increase `OPENAI_REQUEST_TIMEOUT_SECONDS` in `.env`.
