import streamlit as st
from openai import APIError

from ai import answer_question
from backend import (
    MIN_RETRIEVAL_SCORE,
    create_session,
    delete_message,
    ensure_default_document,
    load_messages,
    load_sessions,
    process_pdf_upload,
    save_message,
    search_chunks,
    update_message,
)


st.title("DOCUMIND – Chat with Your PDFs")

NO_INFORMATION_RESPONSE = "I could not find that in the uploaded documents."

ensure_default_document()
sessions = load_sessions()

with st.sidebar:
    st.header("Chat sessions")
    uploaded_pdf = st.file_uploader(
        "Upload a public PDF",
        type=["pdf"],
        accept_multiple_files=False,
    )
    st.caption(
        "Upload only public or sample PDFs. Do not upload personal or private documents."
    )
    if uploaded_pdf is not None:
        try:
            document = process_pdf_upload(
                uploaded_pdf.name,
                uploaded_pdf.getvalue(),
            )
        except ValueError as error:
            st.error(str(error))
        else:
            st.success(
                f"{document['title']} — {document['page_count']} pages "
                f"({document['chunk_count']} chunks)"
            )

    if st.button("New session"):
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
            "Session",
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

source_pages_by_id = st.session_state.get("source_pages_by_id", {})
source_passages_by_id = st.session_state.get("source_passages_by_id", {})

for message in load_messages(st.session_state.session_id):
    with st.chat_message(message["role"]):
        message_id = int(message["id"])
        editing_message_id = st.session_state.get("editing_message_id")
        deleting_message_id = st.session_state.get("deleting_message_id")

        if editing_message_id == message_id:
            edited_content = st.text_area(
                "Edit message",
                value=message["content"],
                key=f"edited_message_{message_id}",
            )
            save_column, cancel_column = st.columns(2)
            if save_column.button("Save", key=f"save_message_{message_id}"):
                try:
                    update_message(
                        message_id,
                        st.session_state.session_id,
                        edited_content,
                    )
                except (LookupError, ValueError) as error:
                    st.error(str(error))
                else:
                    st.session_state.pop("editing_message_id", None)
                    st.session_state.pop(f"edited_message_{message_id}", None)
                    st.rerun()
            if cancel_column.button("Cancel", key=f"cancel_edit_{message_id}"):
                st.session_state.pop("editing_message_id", None)
                st.session_state.pop(f"edited_message_{message_id}", None)
                st.rerun()
        elif deleting_message_id == message_id:
            st.warning("Delete this message?")
            delete_column, cancel_column = st.columns(2)
            if delete_column.button(
                "Delete",
                key=f"confirm_delete_message_{message_id}",
            ):
                try:
                    delete_message(
                        message_id,
                        st.session_state.session_id,
                    )
                except LookupError as error:
                    st.error(str(error))
                else:
                    st.session_state.pop("deleting_message_id", None)
                    st.rerun()
            if cancel_column.button(
                "Cancel",
                key=f"cancel_delete_{message_id}",
            ):
                st.session_state.pop("deleting_message_id", None)
                st.rerun()
        else:
            if message["content"] == NO_INFORMATION_RESPONSE:
                st.info(message["content"])
            else:
                st.markdown(message["content"])

            edit_column, delete_column = st.columns([1, 1])
            if edit_column.button("Edit", key=f"edit_message_{message_id}"):
                st.session_state.editing_message_id = message_id
                st.session_state.pop("deleting_message_id", None)
                st.rerun()
            if delete_column.button(
                "Delete",
                key=f"delete_message_{message_id}",
            ):
                st.session_state.deleting_message_id = message_id
                st.session_state.pop("editing_message_id", None)
                st.rerun()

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

prompt = st.chat_input("Ask a question")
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
        except (APIError, RuntimeError) as error:
            st.error(str(error))
            st.rerun()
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
    else:
        save_message(
            st.session_state.session_id,
            "assistant",
            NO_INFORMATION_RESPONSE,
        )
        st.session_state.source_pages = ""
    st.rerun()
