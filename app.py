from __future__ import annotations

from html import escape
from typing import Any

import streamlit as st
from dotenv import load_dotenv
from rag_engine import answer_query, index_csv, index_pdf

load_dotenv()


st.set_page_config(
    page_title="Sovereign Document Assistant",
    page_icon="SDA",
    layout="wide",
    initial_sidebar_state="collapsed",
)


SUGGESTIONS = {
    ":material/description: Summarize this document": "Summarize this document",
    ":material/policy: Extract key obligations": "Extract key obligations",
    ":material/payments: Find financial limits": "Find financial limits",
    ":material/groups: List responsible teams": "List responsible teams",
}

USER_AVATAR = "assets/user-avatar.svg"
ASSISTANT_AVATAR = "assets/assistant-avatar.svg"


def initialize_session_state() -> None:
    defaults: dict[str, Any] = {
        "messages": [],
        "collection": None,
        "document_ready": False,
        "index_summary": None,
        "indexed_signature": None,
        "upload_key": 0,
        "top_k": 3,
        "chunk_size": 500,
        "chunk_overlap": 50,
        "show_source_excerpts": True,
        "show_privacy_details": True,
        "pending_prompt": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def apply_styles() -> None:
    """Light-only styling that keeps Streamlit's native chat behavior."""
    st.markdown(
        """
        <style>
        :root {
            --bg: #fbf7f1;
            --text: #343640;
            --muted: #788196;
            --line: #d8deea;
            --soft: rgba(255, 255, 255, 0.62);
            --user: #ff6f61;
            --assistant: #f4a12a;
            --ready: #2ca879;
            --file-bg: #ffffff;
            --file-border: #d9dee8;
            --panel-width: 820px;
        }

html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 85% 15%, rgba(255, 143, 112, 0.25) 0, transparent 45%),
        radial-gradient(circle at 15% 85%, rgba(189, 115, 255, 0.22) 0, transparent 45%),
        radial-gradient(circle at 50% 0%, rgba(255, 215, 0, 0.1) 0, transparent 40%),
        linear-gradient(180deg, #fcfafc 0%, #f7f5f9 100%) !important;
    background-attachment: fixed !important;
    color: #2d2a32;
    font-family: "Source Sans Pro", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

        [data-testid="stAppViewContainer"]:before {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            background:
                linear-gradient(90deg, rgba(255,255,255,0.48), rgba(255,255,255,0.18), rgba(255,255,255,0.42)),
                radial-gradient(circle at 50% 36%, rgba(255,255,255,0.58), rgba(255,255,255,0) 42%);
            z-index: 0;
        }

        [data-testid="stBottom"],
        [data-testid="stChatInputRootElement"],
        [data-testid="stBottomBlockContainer"],
        div[data-testid="stVerticalBlock"]:has([data-testid="stChatInput"]) {
            background: transparent !important;
        }

        [data-testid="stBottom"] {
            background:
                linear-gradient(180deg, rgba(255, 244, 238, 0) 0%, rgba(255, 246, 240, 0.72) 34%, rgba(255, 246, 240, 0.96) 100%) !important;
            backdrop-filter: blur(10px);
        }

        [data-testid="stBottom"] > div {
            background: transparent !important;
        }

        [data-testid="stHeader"], .main, .main .block-container {
            background: transparent !important;
        }

        header, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
            display: none !important;
        }

        [data-testid="collapsedControl"] {
            display: none !important;
        }

        .main .block-container {
            max-width: 1180px;
            padding-top: 3.8rem;
            padding-bottom: 8.5rem;
            position: relative;
            z-index: 1;
        }

        section[data-testid="stSidebar"] {
            background: #f7f7f8;
            border-right: 1px solid var(--line);
            box-shadow: 8px 0 28px rgba(28, 31, 38, 0.04);
        }

        section[data-testid="stSidebar"] > div:first-child {
            padding-top: 1.2rem;
        }

        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] small {
            color: #4a4e59 !important;
        }

        .assistant-logo {
            width: 56px;
            height: 56px;
            margin: 0 auto 1.25rem;
        }

        .assistant-logo.compact {
            width: 42px;
            height: 42px;
            margin-bottom: 0.8rem;
        }

        .assistant-logo svg {
            width: 100%;
            height: 100%;
            display: block;
            overflow: visible;
        }

        .assistant-title {
            color: var(--text);
            font-size: clamp(3rem, 5vw, 4.4rem);
            font-weight: 700;
            letter-spacing: -0.055em;
            line-height: 1.05;
            text-align: center;
            margin-bottom: 0.85rem;
        }

        .assistant-title.compact {
            font-size: clamp(1.95rem, 3vw, 2.65rem);
            margin-bottom: 0.7rem;
        }

        .assistant-title:not(.compact) {
            font-size: clamp(2.6rem, 4.2vw, 3.6rem);
        }

        .restart-row {
            display: flex;
            justify-content: flex-end;
            margin-bottom: 0.7rem;
        }

        .restart-row .stButton > button {
            border: 1px solid var(--line) !important;
            border-radius: 9px !important;
            background: #ffffff !important;
            color: #333741 !important;
            min-height: 2.35rem !important;
            padding: 0.35rem 0.85rem !important;
            font-weight: 400 !important;
            box-shadow: none !important;
        }

        .restart-row .stButton > button:hover {
            background: var(--soft) !important;
            border-color: #d9dce3 !important;
        }

        [data-testid="stChatMessage"] {
            max-width: var(--panel-width);
            margin-left: auto;
            margin-right: auto;
        }

        [data-testid="stChatMessageContent"] {
            font-size: 1.06rem;
            line-height: 1.6;
        }

        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
            background: rgba(255, 255, 255, 0.52);
            border-radius: 0.55rem;
            padding: 0.65rem 0.75rem;
            box-shadow: inset 0 0 0 1px rgba(216, 222, 234, 0.45);
        }

        [data-testid="stChatMessageAvatarUser"],
        [data-testid="stChatMessageAvatarUser"] > div,
        [data-testid="stChatMessageAvatarUser"] span {
            background: linear-gradient(135deg, #ff6b5f 0%, #ff3f50 100%) !important;
            color: #ffffff !important;
            border: 0 !important;
            box-shadow: 0 7px 18px rgba(255, 75, 75, 0.24) !important;
        }

        [data-testid="stChatMessageAvatarAssistant"],
        [data-testid="stChatMessageAvatarAssistant"] > div,
        [data-testid="stChatMessageAvatarAssistant"] span {
            background: linear-gradient(135deg, #ffb02e 0%, #f59e0b 100%) !important;
            color: #ffffff !important;
            border: 0 !important;
            box-shadow: 0 7px 18px rgba(245, 158, 11, 0.24) !important;
        }

        [data-testid="stChatMessageAvatarUser"],
        [data-testid="stChatMessageAvatarAssistant"] {
            border-radius: 12px !important;
            overflow: hidden !important;
            background: transparent !important;
            box-shadow: none !important;
        }

        [data-testid="stChatMessageAvatarUser"] svg,
        [data-testid="stChatMessageAvatarAssistant"] svg {
            color: #ffffff !important;
            fill: #ffffff !important;
            stroke: #ffffff !important;
        }

        [data-testid="stChatInput"] {
            max-width: var(--panel-width);
            width: 100%;
            margin-left: auto;
            margin-right: auto;
            border: 1.5px solid #cfd5df !important;
            border-radius: 16px !important;
            background: rgba(255, 255, 255, 0.84) !important;
            backdrop-filter: blur(18px);
            box-shadow: 0 10px 28px rgba(28, 31, 38, 0.07) !important;
            transition: border-color 140ms ease, box-shadow 140ms ease;
        }

        [data-testid="stChatInput"]:hover {
            border-color: #b9c1cf !important;
            box-shadow: 0 12px 32px rgba(28, 31, 38, 0.09) !important;
        }

        [data-testid="stChatInput"]:focus-within {
            border-color: #ff8a7a !important;
            box-shadow: 0 0 0 4px rgba(255, 75, 75, 0.10), 0 14px 36px rgba(28, 31, 38, 0.10) !important;
        }

        [data-testid="stChatInput"] textarea {
            font-size: 1.05rem !important;
            color: #30333b !important;
        }

        [data-testid="stChatInput"] button {
            border: 1px solid #d6dbe5 !important;
            border-radius: 10px !important;
            background: #eef1f6 !important;
            color: #667085 !important;
        }

        [data-testid="stChatInput"]:focus-within button {
            background: #ff4b4b !important;
            border-color: #ff4b4b !important;
            color: #ffffff !important;
        }

        [data-testid="stExpander"] {
            max-width: var(--panel-width);
            margin-left: auto;
            margin-right: auto;
            border-color: #d9dce3;
            border-radius: 0.55rem;
            background: #ffffff;
        }

        .suggestion-chip-row,
        [data-testid="stPills"] {
            max-width: var(--panel-width);
            width: 100%;
            margin: 1.05rem auto 0;
            box-sizing: border-box;
        }

        .suggestion-chip-row [data-testid="stPills"] {
            margin-top: 0;
        }

        .suggestion-chip-row [role="radiogroup"],
        [data-testid="stPills"] [role="radiogroup"] {
            display: grid !important;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.48rem;
            width: 100% !important;
            box-sizing: border-box;
        }

        [data-testid="stPills"] [role="radio"],
        [data-testid="stPills"] label,
        [data-testid="stPills"] button,
        [data-testid="stPills"] label > div {
            width: 100% !important;
            min-height: 2.45rem !important;
            justify-content: center !important;
            border: 0 !important;
            border-radius: 999px !important;
            color: #252832 !important;
            font-weight: 700 !important;
            letter-spacing: 0.005em;
            box-sizing: border-box !important;
            box-shadow: 0 8px 20px rgba(46, 49, 62, 0.08) !important;
            transition: transform 120ms ease, box-shadow 120ms ease, filter 120ms ease;
        }

        [data-testid="stPills"] [role="radio"]:hover,
        [data-testid="stPills"] label:hover,
        [data-testid="stPills"] button:hover,
        [data-testid="stPills"] label:hover > div {
            transform: translateY(-1px);
            filter: saturate(1.06);
            box-shadow: 0 10px 24px rgba(46, 49, 62, 0.12) !important;
        }

        [data-testid="stPills"] [role="radio"]:nth-child(1),
        [data-testid="stPills"] label:nth-child(1),
        [data-testid="stPills"] button:nth-child(1),
        [data-testid="stPills"] label:nth-child(1) > div { background: #ff9d85 !important; }
        [data-testid="stPills"] [role="radio"]:nth-child(2),
        [data-testid="stPills"] label:nth-child(2),
        [data-testid="stPills"] button:nth-child(2),
        [data-testid="stPills"] label:nth-child(2) > div { background: #9be7d8 !important; }
        [data-testid="stPills"] [role="radio"]:nth-child(3),
        [data-testid="stPills"] label:nth-child(3),
        [data-testid="stPills"] button:nth-child(3),
        [data-testid="stPills"] label:nth-child(3) > div { background: #ffc857 !important; }
        [data-testid="stPills"] [role="radio"]:nth-child(4),
        [data-testid="stPills"] label:nth-child(4),
        [data-testid="stPills"] button:nth-child(4),
        [data-testid="stPills"] label:nth-child(4) > div { background: #a8c5ff !important; }

        [data-testid="stPills"] [aria-checked="true"],
        [data-testid="stPills"] [data-baseweb="tag"] {
            filter: saturate(1.08) !important;
            outline: 2px solid rgba(38, 42, 53, 0.16) !important;
            outline-offset: 2px !important;
        }

        /* pill 1 — coral bg → deep red text + icon */
        [data-testid="stPills"] label:nth-child(1) p,
        [data-testid="stPills"] label:nth-child(1) span,
        [data-testid="stPills"] label:nth-child(1) svg,
        [data-testid="stPills"] label:nth-child(1) svg path { color: #8B1800 !important; fill: #8B1800 !important; }

        /* pill 2 — mint bg → deep teal text + icon */
        [data-testid="stPills"] label:nth-child(2) p,
        [data-testid="stPills"] label:nth-child(2) span,
        [data-testid="stPills"] label:nth-child(2) svg,
        [data-testid="stPills"] label:nth-child(2) svg path { color: #0A4A38 !important; fill: #0A4A38 !important; }

        /* pill 3 — amber bg → deep brown text + icon */
        [data-testid="stPills"] label:nth-child(3) p,
        [data-testid="stPills"] label:nth-child(3) span,
        [data-testid="stPills"] label:nth-child(3) svg,
        [data-testid="stPills"] label:nth-child(3) svg path { color: #5C3200 !important; fill: #5C3200 !important; }

        /* pill 4 — periwinkle bg → deep navy text + icon */
        [data-testid="stPills"] label:nth-child(4) p,
        [data-testid="stPills"] label:nth-child(4) span,
        [data-testid="stPills"] label:nth-child(4) svg,
        [data-testid="stPills"] label:nth-child(4) svg path { color: #1A2E7A !important; fill: #1A2E7A !important; }

        .evidence-card {
            border: 1px solid var(--line);
            border-radius: 14px;
            background: #ffffff;
            padding: 0.78rem 0.85rem;
            margin-bottom: 0.65rem;
        }

        .evidence-title {
            color: #30333b;
            font-size: 0.9rem;
            font-weight: 700;
            margin-bottom: 0.25rem;
        }

        .evidence-copy {
            color: var(--muted);
            font-size: 0.85rem;
            line-height: 1.45;
        }

        .source-line {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.55rem;
            max-width: 900px;
            margin: -0.1rem auto 1.55rem;
            color: #667085;
            font-size: 0.9rem;
            line-height: 1.35;
            text-align: center;
        }

        .source-line.empty {
            color: #8a93a3;
        }

        .source-dot {
            width: 0.42rem;
            height: 0.42rem;
            border-radius: 999px;
            background: #0f9f6e;
            flex: 0 0 auto;
        }

        .source-line.empty .source-dot {
            background: #c7cbd3;
        }

        .source-label {
            color: #8a93a3;
            font-weight: 600;
        }

        .source-name {
            color: #30333b;
            font-weight: 650;
            max-width: min(520px, 55vw);
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .source-meta {
            color: #8a93a3;
        }

        .side-panel-title {
            color: #30333b;
            font-size: 1.25rem;
            font-weight: 700;
            letter-spacing: -0.03em;
            margin: 0.8rem 0 0.2rem;
        }

        .side-panel-copy {
            color: var(--muted);
            font-size: 0.88rem;
            line-height: 1.45;
            margin-bottom: 1.2rem;
        }

        .side-section-title {
            color: #30333b;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin: 1.2rem 0 0.45rem;
        }

        .side-info-card {
            border: 1px solid var(--line);
            border-radius: 14px;
            background: #ffffff;
            padding: 0.85rem;
            margin-bottom: 0.75rem;
        }

        .side-help-card {
            border: 1px solid var(--line);
            border-radius: 14px;
            background: #ffffff;
            padding: 0.85rem;
            margin-bottom: 0.75rem;
            color: var(--muted);
            font-size: 0.86rem;
            line-height: 1.45;
        }

        .side-help-card strong {
            color: #30333b;
            display: block;
            margin-bottom: 0.2rem;
        }

        .side-info-line {
            display: flex;
            justify-content: space-between;
            gap: 0.75rem;
            padding: 0.35rem 0;
            font-size: 0.86rem;
            border-bottom: 1px solid #eef0f4;
        }

        .side-info-line:last-child { border-bottom: 0; }
        .side-label { color: var(--muted); }
        .side-value { color: #30333b; text-align: right; word-break: break-word; }

        .side-status {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            border-radius: 999px;
            background: #f6f7f9;
            border: 1px solid var(--line);
            color: #30333b;
            font-size: 0.82rem;
            padding: 0.35rem 0.65rem;
            margin-bottom: 0.35rem;
        }

        .side-status:before {
            content: "";
            width: 0.48rem;
            height: 0.48rem;
            border-radius: 999px;
            background: #137a53;
        }

        section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
            border: 1px dashed #d9dce3;
            border-radius: 13px;
            background: #ffffff;
            min-height: 92px;
        }

        section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] > div {
            padding: 0.75rem;
        }

        @media (max-width: 760px) {
            .main .block-container {
                padding-top: 2.5rem;
            }
            .assistant-title {
                font-size: 2.4rem;
            }
            [data-testid="stPills"] [role="radiogroup"] {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
            [data-testid="stPills"] label,
            [data-testid="stPills"] button {
                font-size: 0.82rem !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def index_uploaded_document(uploaded_file: Any) -> None:
    chunk_size = int(st.session_state.get("chunk_size", 500))
    chunk_overlap = int(st.session_state.get("chunk_overlap", 50))
    filename = getattr(uploaded_file, "name", "").lower()
    with st.spinner("Indexing file locally..."):
        if filename.endswith(".pdf"):
            result = index_pdf(
                uploaded_file,
                reset_existing=True,
                chunk_size=chunk_size,
                overlap=chunk_overlap,
            )
        elif filename.endswith(".csv"):
            result = index_csv(
                uploaded_file,
                reset_existing=True,
                chunk_size=chunk_size,
                overlap=chunk_overlap,
            )
        else:
            raise ValueError("Unsupported file type. Upload a PDF or CSV file.")
    st.session_state.collection = result["collection"]
    st.session_state.document_ready = True
    st.session_state.index_summary = result
    st.session_state.indexed_signature = f"{uploaded_file.name}:{uploaded_file.size}"
    st.toast("Document indexed", icon=":material/check_circle:")


def reset_document() -> None:
    st.session_state.collection = None
    st.session_state.document_ready = False
    st.session_state.index_summary = None
    st.session_state.indexed_signature = None
    st.session_state.messages = []
    st.session_state.upload_key += 1


def render_logo(compact: bool = False) -> None:
    compact_class = " compact" if compact else ""
    st.markdown(
        f"""
        <div class="assistant-logo{compact_class}" aria-hidden="true">
            <svg viewBox="0 0 72 72" fill="none" xmlns="http://www.w3.org/2000/svg">
                <g stroke="#3f414b" stroke-width="4" stroke-linecap="round">
                    <path d="M36 12V60" />
                    <path d="M12 36H60" />
                    <path d="M19 19L53 53" />
                    <path d="M53 19L19 53" />
                </g>
                <g fill="#3f414b">
                    <circle cx="36" cy="36" r="6" />
                    <circle cx="36" cy="8" r="6" />
                    <circle cx="36" cy="64" r="6" />
                    <circle cx="8" cy="36" r="6" />
                    <circle cx="64" cy="36" r="6" />
                    <circle cx="16" cy="16" r="6" />
                    <circle cx="56" cy="16" r="6" />
                    <circle cx="16" cy="56" r="6" />
                    <circle cx="56" cy="56" r="6" />
                </g>
            </svg>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sources(sources: list[dict[str, object]]) -> None:
    if not sources or not st.session_state.get("show_source_excerpts", True):
        return

    with st.expander("Sources", expanded=False, icon=":material/folder_open:"):
        for index, source in enumerate(sources, start=1):
            raw_source_name = str(source.get("source", "unknown"))
            source_name = escape(raw_source_name)
            is_csv = raw_source_name.lower().endswith(".csv")
            location_label = "Row" if is_csv else "Page"
            page = escape(str(source.get("page", "unknown")))
            chunk = escape(str(source.get("chunk", "unknown")))
            score = float(source.get("score", 0.0))
            excerpt = escape(str(source.get("text", ""))[:650])
            st.markdown(
                f"""
                <div class="evidence-card">
                    <div class="evidence-title">{index}. {source_name}</div>
                    <div class="evidence-copy">{location_label} {page} | Chunk {chunk} | Relevance {score:.2f}</div>
                    <div class="evidence-copy" style="margin-top: 0.45rem;">{excerpt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_privacy_report(report: dict[str, object]) -> None:
    if not st.session_state.get("show_privacy_details", True):
        return

    redactions = report.get("redactions", {}) if report else {}
    if isinstance(redactions, dict) and redactions:
        total = sum(int(value) for value in redactions.values())
        with st.expander("Privacy details", expanded=False, icon=":material/security:"):
            st.caption(f"Redacted {total} sensitive pattern(s) before generation.")


def render_messages() -> None:
    for message in st.session_state.messages:
        role = str(message["role"])
        avatar = USER_AVATAR if role == "user" else ASSISTANT_AVATAR
        with st.chat_message(role, avatar=avatar):
            st.markdown(str(message["content"]))
            if role == "assistant":
                render_sources(message.get("sources", []))
                render_privacy_report(message.get("privacy_report", {}))


def answer_prompt(prompt: str, append_user: bool = True) -> None:
    if append_user:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar=USER_AVATAR):
            st.markdown(prompt)

    with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
        if not st.session_state.document_ready or st.session_state.collection is None:
            response = "Upload a PDF or CSV first, then I can answer from it."
            st.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})
            return

        with st.spinner("Thinking..."):
            try:
                result = answer_query(
                    prompt,
                    st.session_state.collection,
                    top_k=int(st.session_state.get("top_k", 3)),
                )
                response = result["answer"]
                st.markdown(response)
                render_sources(result.get("sources", []))
                render_privacy_report(result.get("privacy_report", {}))
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": response,
                        "sources": result.get("sources", []),
                        "privacy_report": result.get("privacy_report", {}),
                    }
                )
            except Exception as exc:
                response = f"The assistant could not complete the request: {exc}"
                st.error(response)
                st.session_state.messages.append(
                    {"role": "assistant", "content": response}
                )


def handle_chat_submission(submission: Any) -> None:
    text = ""
    files = []

    if isinstance(submission, str):
        text = submission.strip()
    else:
        text = getattr(submission, "text", "") or ""
        text = text.strip()
        files = list(getattr(submission, "files", []) or [])

    for uploaded_file in files:
        try:
            index_uploaded_document(uploaded_file)
        except Exception as exc:
            st.error(str(exc))
            return

    if text:
        st.session_state.messages.append({"role": "user", "content": text})
        st.session_state.pending_prompt = text
    elif files:
        st.success(
            "Document indexed. Ask a question when you're ready.",
            icon=":material/check_circle:",
        )


def render_document_status() -> None:
    if not st.session_state.index_summary:
        st.markdown(
            """
            <div class="source-line empty">
                <span class="source-dot"></span>
                <span>Attach a PDF or CSV to start</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    filename = escape(
        str(st.session_state.index_summary.get("document_name", "Document indexed"))
    )
    file_type = str(st.session_state.index_summary.get("file_type", "file"))
    unit_label = "rows" if file_type == "CSV" else "pages"
    pages = st.session_state.index_summary.get("page_count", "-")
    chunks = st.session_state.index_summary.get("chunk_count", "-")
    st.markdown(
        f"""
        <div class="source-line">
            <span class="source-dot"></span>
            <span class="source-label">Source</span>
            <span class="source-name">{filename}</span>
            <span class="source-meta">{file_type} · {pages} {unit_label} · {chunks} chunks</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    initialize_session_state()
    apply_styles()

    has_chat = bool(st.session_state.messages)
    submission = None
    left_col, center_col, right_col = st.columns([0.18, 1.0, 0.18], gap="large")
    with center_col:
        if has_chat:
            st.markdown('<div class="restart-row">', unsafe_allow_html=True)
            if st.button("Restart", icon=":material/refresh:"):
                st.session_state.messages = []
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        render_logo(compact=has_chat)
        title_class = "assistant-title compact" if has_chat else "assistant-title"
        st.markdown(
            f'<div class="{title_class}">Sovereign Document Assistant</div>',
            unsafe_allow_html=True,
        )
        render_document_status()

        render_messages()

        pending_prompt = st.session_state.get("pending_prompt")
        if pending_prompt:
            st.session_state.pending_prompt = None
            answer_prompt(str(pending_prompt), append_user=False)

        if not has_chat:
            submission = st.chat_input(
                "Ask a question...",
                accept_file=True,
                file_type=["pdf", "csv"],
                key="landing_chat_input",
            )
            st.markdown('<div class="suggestion-chip-row">', unsafe_allow_html=True)
            selected = st.pills(
                "Try asking",
                list(SUGGESTIONS.keys()),
                label_visibility="collapsed",
                width="stretch",
            )
            st.markdown("</div>", unsafe_allow_html=True)
            if selected:
                prompt = SUGGESTIONS[selected]
                st.session_state.messages.append({"role": "user", "content": prompt})
                st.session_state.pending_prompt = prompt
                st.rerun()

    if has_chat:
        submission = st.chat_input(
            "Ask a follow-up...",
            accept_file=True,
            file_type=["pdf", "csv"],
            key="follow_up_chat_input",
        )

    if submission:
        handle_chat_submission(submission)
        st.rerun()


if __name__ == "__main__":
    main()
