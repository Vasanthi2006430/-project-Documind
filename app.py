import streamlit as st

from ai import answer_question
from backend import (
    MIN_RETRIEVAL_SCORE,
    create_session,
    load_messages,
    load_sessions,
    process_pdf_upload,
    save_message,
    search_chunks,
)


st.set_page_config(
    page_title="DOCUMIND",
    page_icon="D",
    layout="wide",
    initial_sidebar_state="expanded",
)

NO_INFORMATION_RESPONSE = "I could not find that in the uploaded documents."

st.markdown(
    """
    <style>
    :root {
        --bg: #0a0d14;
        --sidebar: #11141d;
        --panel: #151922;
        --panel-2: #1b202b;
        --line: #29303d;
        --text: #f7f8fb;
        --muted: #9aa3b5;
        --purple: #8a30ff;
        --purple-2: #6724dc;
    }

    html, body, [class*="css"] {
        font-family: Inter, ui-sans-serif, system-ui, -apple-system, sans-serif;
    }

    #MainMenu, footer, [data-testid="stDecoration"] {
        visibility: hidden;
    }

    .stApp {
        background: var(--bg);
        color: var(--text);
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stSidebar"] {
        width: 238px !important;
        background: var(--sidebar);
        border-right: 1px solid #242a36;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding: 1.25rem 1rem 1.4rem;
    }

    [data-testid="stSidebar"] * {
        color: #f7f8fb;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: var(--muted);
    }

    [data-testid="stSidebar"] .stButton > button {
        width: 100%;
        min-height: 42px;
        border: 1px solid #303746;
        border-radius: 11px;
        background: #191d27;
        color: #f7f8fb;
        text-align: left;
        font-weight: 620;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        border-color: #8a30ff;
        background: #23283a;
    }

    [data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div {
        background: #191d27;
        border-color: #303746;
        border-radius: 11px;
    }

    .block-container {
        max-width: 1180px;
        margin: 0 auto;
        padding: 1.15rem 1.4rem 6.8rem;
    }

    .sidebar-logo {
        display: flex;
        align-items: center;
        gap: 0.72rem;
        margin: 0.15rem 0 1.35rem;
    }

    .sidebar-logo-icon {
        display: grid;
        place-items: center;
        width: 46px;
        height: 46px;
        border-radius: 14px;
        background: linear-gradient(145deg, #9b42ff, #5b20d8);
        box-shadow: 0 8px 24px rgba(116, 39, 226, 0.34);
        font-size: 1.35rem;
        font-weight: 850;
    }

    .sidebar-logo strong {
        display: block;
        color: #ffffff;
        font-size: 1.08rem;
        letter-spacing: -0.02em;
    }

    .sidebar-logo span {
        display: block;
        margin-top: 0.12rem;
        color: #979fb1;
        font-size: 0.72rem;
    }

    .sidebar-nav {
        display: grid;
        gap: 0.32rem;
        margin: 0.6rem 0 1.15rem;
    }

    .sidebar-nav-item {
        display: flex;
        align-items: center;
        gap: 0.65rem;
        padding: 0.68rem 0.76rem;
        border-radius: 11px;
        color: #c0c6d3;
        font-size: 0.84rem;
        font-weight: 620;
    }

    .sidebar-nav-item.active {
        background: linear-gradient(90deg, #6630bd, #51208f);
        color: #ffffff;
        box-shadow: 0 8px 22px rgba(91, 34, 164, 0.28);
    }

    .sidebar-nav-icon {
        width: 20px;
        text-align: center;
        font-size: 1rem;
    }

    .sidebar-tip {
        margin-top: 1.4rem;
        padding: 0.9rem;
        border: 1px solid #303746;
        border-radius: 14px;
        background: #171b24;
        text-align: center;
    }

    .sidebar-tip strong {
        display: block;
        margin: 0.35rem 0;
        font-size: 0.82rem;
    }

    .sidebar-tip p {
        margin: 0;
        color: #949daf;
        font-size: 0.72rem;
        line-height: 1.45;
    }

    .hero {
        max-width: 790px;
        margin: 0.2rem auto 0;
        text-align: center;
    }

    .hero-icon {
        display: inline-grid;
        place-items: center;
        width: 72px;
        height: 72px;
        margin-bottom: 0.4rem;
        border: 1px solid #3c294e;
        border-radius: 22px;
        background: linear-gradient(145deg, #252033, #161923);
        box-shadow: 0 18px 42px rgba(111, 40, 210, 0.16);
        font-size: 2.35rem;
    }

    .hero h1 {
        margin: 0;
        color: #ffffff;
        font-size: clamp(2.2rem, 5vw, 3.7rem);
        line-height: 1;
        letter-spacing: -0.055em;
    }

    .hero h1 span {
        color: #9b40ff;
    }

    .hero-subtitle {
        margin: 0.45rem 0 0;
        color: #aab2c2;
        font-size: clamp(0.92rem, 1.7vw, 1.08rem);
        line-height: 1.55;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        max-width: 790px;
        margin: 1.35rem auto 0;
        padding: 1.25rem 1.2rem 1rem;
        border: 1px dashed #8d32f1;
        border-radius: 20px;
        background:
            radial-gradient(circle at 50% 0%, rgba(126, 48, 230, 0.11), transparent 50%),
            #151922;
        box-shadow: 0 18px 45px rgba(4, 6, 12, 0.22);
    }

    .upload-copy {
        margin-bottom: 0.72rem;
        text-align: center;
    }

    .upload-copy .upload-icon {
        display: block;
        margin-bottom: 0.25rem;
        color: #9b40ff;
        font-size: 2.15rem;
        line-height: 1;
    }

    .upload-copy strong {
        display: block;
        color: #f7f8fb;
        font-size: 1rem;
    }

    .upload-copy span {
        display: block;
        margin-top: 0.23rem;
        color: #949daf;
        font-size: 0.78rem;
    }

    [data-testid="stFileUploader"] {
        max-width: 530px;
        margin: 0 auto;
    }

    [data-testid="stFileUploader"] [data-testid="stMarkdownContainer"] p {
        color: #a5adbd;
    }

    [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzone"] {
        border: 0;
        background: transparent;
        padding: 0.35rem;
    }

    [data-testid="stFileUploader"] button {
        border: 0;
        border-radius: 11px;
        background: linear-gradient(90deg, #8a30ff, #6824d7);
        color: #ffffff;
        font-weight: 700;
        box-shadow: 0 8px 22px rgba(121, 39, 226, 0.22);
    }

    .feature-line {
        max-width: 790px;
        margin: 0.65rem auto 0;
        color: #8d96a7;
        text-align: center;
        font-size: 0.74rem;
    }

    .suggestions {
        max-width: 790px;
        margin: 1.1rem auto 0;
    }

    .suggestions-title {
        display: flex;
        align-items: center;
        gap: 0.45rem;
        margin: 0 0 0.62rem;
        color: #a94cff;
        font-size: 0.86rem;
        font-weight: 730;
    }

    div[data-testid="stHorizontalBlock"] [data-testid="stButton"] > button {
        min-height: 46px;
        border: 1px solid #2d4a58;
        border-radius: 13px;
        background: #151922;
        color: #dce2eb;
        font-size: 0.82rem;
        font-weight: 650;
        text-align: left;
        padding: 0.65rem 0.9rem;
    }

    div[data-testid="stHorizontalBlock"] [data-testid="stButton"] > button:hover {
        border-color: #9b40ff;
        background: #1d202a;
        color: #ffffff;
    }

    [data-testid="stChatMessage"] {
        max-width: 790px;
        margin: 0 auto 0.72rem;
        border: 1px solid #303746;
        border-radius: 17px;
        background: #151922;
        padding: 0.72rem 0.95rem;
        color: #eef1f6;
        box-shadow: 0 8px 24px rgba(3, 5, 10, 0.18);
    }

    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li,
    [data-testid="stChatMessage"] span {
        color: #eef1f6;
    }

    [data-testid="stChatInput"] {
        max-width: 790px;
        margin: 0 auto;
    }

    [data-testid="stChatInput"] > div {
        border: 1px solid #303746;
        border-radius: 18px;
        background: #151922;
        box-shadow: 0 12px 35px rgba(3, 5, 10, 0.28);
    }

    [data-testid="stChatInput"] textarea {
        color: #f7f8fb;
    }

    [data-testid="stExpander"] {
        border: 1px solid #303746;
        border-radius: 13px;
        background: #11151d;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] p,
    [data-testid="stExpander"] span {
        color: #d9deea;
    }

    [data-testid="stAlert"] {
        max-width: 790px;
        margin: 0.8rem auto;
        background: #151922;
        border: 1px solid #303746;
        color: #eef1f6;
    }

    @media (max-width: 760px) {
        [data-testid="stSidebar"] {
            width: 280px !important;
        }

        .block-container {
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }

        .hero-icon {
            width: 58px;
            height: 58px;
            font-size: 1.85rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


sessions = load_sessions()

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-logo">
            <div class="sidebar-logo-icon">D</div>
            <div><strong>DOCUMIND</strong><span>Chat with Your PDFs</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="sidebar-nav">
            <div class="sidebar-nav-item active"><span class="sidebar-nav-icon">⌂</span>Home</div>
            <div class="sidebar-nav-item"><span class="sidebar-nav-icon">▤</span>My Documents</div>
            <div class="sidebar-nav-item"><span class="sidebar-nav-icon">◴</span>Chat History</div>
            <div class="sidebar-nav-item"><span class="sidebar-nav-icon">ⓘ</span>About</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("+  New Chat", use_container_width=True):
        st.session_state.session_id = create_session("New chat")
        st.rerun()

    if "session_id" not in st.session_state:
        if sessions:
            st.session_state.session_id = sessions[0]["id"]
        else:
            st.session_state.session_id = create_session("New chat")

    session_options = load_sessions()
    if session_options:
        selected_id = st.selectbox(
            "Recent chats",
            options=[session["id"] for session in session_options],
            format_func=lambda session_id: next(
                (
                    session["title"] or f"Chat {session['id']}"
                    for session in session_options
                    if session["id"] == session_id
                ),
                f"Chat {session_id}",
            ),
            index=[
                index
                for index, session in enumerate(session_options)
                if session["id"] == st.session_state.session_id
            ][0]
            if any(
                session["id"] == st.session_state.session_id
                for session in session_options
            )
            else 0,
        )
        st.session_state.session_id = selected_id

    st.markdown(
        """
        <div class="sidebar-tip">
            <div style="font-size:1.45rem">✦</div>
            <strong>Upload. Ask. Explore.</strong>
            <p>Get accurate answers from your PDFs.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


st.markdown(
    """
    <section class="hero">
        <div class="hero-icon">📄</div>
        <h1>DOCU<span>MIND</span></h1>
        <p class="hero-subtitle">Upload your PDF, ask questions in natural language,<br>
        and get precise answers with references.</p>
    </section>
    """,
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown(
        """
        <div class="upload-copy">
            <span class="upload-icon">☁</span>
            <strong>Drag &amp; Drop your PDF here</strong>
            <span>or choose a PDF from your device</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    uploaded_pdf = st.file_uploader(
        "Upload PDF",
        type=["pdf"],
        accept_multiple_files=False,
        label_visibility="collapsed",
    )

document = None
if uploaded_pdf is not None:
    try:
        document = process_pdf_upload(uploaded_pdf.name, uploaded_pdf.getvalue())
    except ValueError as error:
        st.error(str(error))
    else:
        st.success(
            f"{document['title']} · {document['page_count']} pages "
            f"· {document['chunk_count']} chunks"
        )

st.markdown(
    '<div class="feature-line">Supports multiple PDFs · Instant answers · '
    "Source references</div>",
    unsafe_allow_html=True,
)

source_pages_by_id = st.session_state.get("source_pages_by_id", {})
source_passages_by_id = st.session_state.get("source_passages_by_id", {})
messages = load_messages(st.session_state.session_id)

if not messages:
    st.markdown(
        '<div class="suggestions">'
        '<div class="suggestions-title">✦ Try asking...</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    suggestion_row_one = st.columns(2)
    suggestion_row_two = st.columns(2)
    with suggestion_row_one[0]:
        if st.button("Summarize this document", use_container_width=True):
            st.session_state.quick_prompt = "Summarize this document."
            st.rerun()
    with suggestion_row_one[1]:
        if st.button("What are the key points?", use_container_width=True):
            st.session_state.quick_prompt = "What are the key points?"
            st.rerun()
    with suggestion_row_two[0]:
        if st.button("Explain this topic simply", use_container_width=True):
            st.session_state.quick_prompt = "Explain the main topic simply."
            st.rerun()
    with suggestion_row_two[1]:
        if st.button("Give me a study plan", use_container_width=True):
            st.session_state.quick_prompt = (
                "Create a 5-day study plan for the main topic in this document."
            )
            st.rerun()

for message in messages:
    with st.chat_message(
        message["role"],
        avatar="🤖" if message["role"] == "assistant" else "👤",
    ):
        if message["content"] == NO_INFORMATION_RESPONSE:
            st.info(message["content"])
        else:
            st.markdown(message["content"])
        if message["role"] == "assistant":
            source_pages = source_pages_by_id.get(message["id"])
            if source_pages:
                st.caption(f"Source pages: {source_pages}")
            source_passages = source_passages_by_id.get(message["id"], [])
            if source_passages:
                with st.expander(
                    f"Source passages — Pages {source_pages or 'unavailable'}"
                ):
                    for passage in source_passages:
                        st.markdown(
                            f"**Page {passage['page_number']} — "
                            f"{passage['title']}**"
                        )
                        st.write(passage["chunk_text"])

quick_prompt = st.session_state.pop("quick_prompt", None)
prompt = quick_prompt or st.chat_input("Ask anything about your PDFs...")
if prompt:
    save_message(st.session_state.session_id, "user", prompt)
    passages = [
        passage
        for passage in search_chunks(prompt)
        if passage["score"] >= MIN_RETRIEVAL_SCORE
    ]
    if passages:
        try:
            answer = answer_question(prompt, passages)
        except RuntimeError as error:
            st.error(str(error))
        else:
            source_pages = ", ".join(
                str(page)
                for page in sorted(
                    {int(passage["page_number"]) for passage in passages}
                )
            )
            assistant_id = save_message(
                st.session_state.session_id,
                "assistant",
                answer,
            )
            source_pages_by_id[assistant_id] = source_pages
            source_passages_by_id[assistant_id] = passages
            st.session_state.source_pages_by_id = source_pages_by_id
            st.session_state.source_passages_by_id = source_passages_by_id
            st.rerun()
    else:
        save_message(
            st.session_state.session_id,
            "assistant",
            NO_INFORMATION_RESPONSE,
        )
        st.rerun()
