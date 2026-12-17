from datetime import datetime, timezone
import base64
from collections import Counter
import json
import math
import re
import zlib
from pathlib import Path

from db import save_document_with_chunks, save_study_plan

from db import get_connection, initialize_database


_SEARCH_STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "how",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "the",
    "to",
    "using",
    "what",
    "which",
    "with",
}

MIN_RETRIEVAL_SCORE = 2.0
DEFAULT_DOCUMENT_NAME = "DOCUMIND_SRS (1).pdf"


def create_study_plan(topic: str, available_days: int) -> dict[str, object]:
    if not isinstance(topic, str) or not 1 <= len(topic) <= 100:
        raise ValueError("topic must be a string between 1 and 100 characters.")
    if (
        isinstance(available_days, bool)
        or not isinstance(available_days, int)
        or not 1 <= available_days <= 30
    ):
        raise ValueError("available_days must be an integer between 1 and 30.")

    topic = topic.strip()
    if not topic:
        raise ValueError("topic must not be blank.")

    plan = {
        "title": f"Study plan: {topic}",
        "days": [
            {
                "day": day,
                "tasks": [
                    f"Review syllabus topics for {topic}",
                    f"Practice one document-grounded exercise for {topic}",
                ],
            }
            for day in range(1, available_days + 1)
        ],
        "source": "student-created from document-grounded syllabus passages",
    }
    session_id = create_session(f"Study plan: {topic}")
    save_study_plan(
        session_id,
        topic,
        available_days,
        json.dumps(plan, ensure_ascii=False),
    )
    return plan


def search_chunks(
    question: str,
    limit: int = 3,
) -> list[dict[str, int | float | str]]:
    query_terms = [
        term
        for term in re.findall(r"[a-z0-9]+", question.casefold())
        if term not in _SEARCH_STOP_WORDS
    ]
    if not query_terms or limit <= 0:
        return []

    initialize_database()
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT chunks.id, chunks.document_id, documents.title,
                   chunks.page_number, chunks.chunk_text
            FROM chunks
            JOIN documents ON documents.id = chunks.document_id
            """
        ).fetchall()
    finally:
        connection.close()

    if not rows:
        return []

    term_counts = [
        Counter(re.findall(r"[a-z0-9]+", row[4].casefold()))
        for row in rows
    ]
    document_frequencies = Counter(
        term
        for counts in term_counts
        for term in counts
    )
    query_counts = Counter(query_terms)
    total_chunks = len(rows)
    ranked: list[tuple[float, tuple[int, int, str, int, str]]] = []

    for row, counts in zip(rows, term_counts):
        score = 0.0
        for term, query_frequency in query_counts.items():
            frequency = counts.get(term, 0)
            if frequency:
                inverse_document_frequency = math.log(
                    (total_chunks + 1) / (document_frequencies[term] + 1)
                ) + 1
                score += (
                    (1 + math.log(query_frequency))
                    * (1 + math.log(frequency))
                    * inverse_document_frequency
                )
        if score > 0:
            ranked.append((score, row))

    ranked.sort(key=lambda result: (-result[0], result[1][3], result[1][0]))
    results: list[dict[str, int | float | str]] = []
    seen_passages: set[tuple[int, str]] = set()
    for score, row in ranked:
        passage_key = (row[3], " ".join(row[4].casefold().split()))
        if passage_key in seen_passages:
            continue
        seen_passages.add(passage_key)
        results.append({
            "id": row[0],
            "document_id": row[1],
            "title": row[2],
            "page_number": row[3],
            "chunk_text": row[4],
            "score": score,
        })
        if len(results) == limit:
            break
    return results


def extract_pdf_pages(pdf_bytes: bytes) -> list[str]:
    object_pattern = re.compile(
        rb"(?s)(\d+)\s+0\s+obj\b(.*?)stream\s*\r?\n(.*?)endstream",
        re.DOTALL,
    )
    objects: dict[int, tuple[bytes, bytes]] = {}
    for match in object_pattern.finditer(pdf_bytes):
        object_number = int(match.group(1))
        dictionary = match.group(2)
        raw_stream = match.group(3).strip()
        try:
            if b"ASCII85Decode" in dictionary:
                if raw_stream.endswith(b"~>"):
                    raw_stream = raw_stream[:-2]
                raw_stream = base64.a85decode(raw_stream)
            if b"FlateDecode" in dictionary:
                raw_stream = zlib.decompress(raw_stream)
        except (ValueError, zlib.error):
            continue
        objects[object_number] = (dictionary, raw_stream)

    page_pattern = re.compile(
        rb"(?s)(\d+)\s+0\s+obj\b(.*?)endobj",
        re.DOTALL,
    )
    pages: list[tuple[int, list[int]]] = []
    for match in page_pattern.finditer(pdf_bytes):
        object_number = int(match.group(1))
        body = match.group(2)
        if not re.search(rb"/Type\s*/Page\b", body):
            continue
        content_numbers = [
            int(number)
            for number in re.findall(rb"/Contents\s*\[?\s*(\d+)\s+0\s+R", body)
        ]
        pages.append((object_number, content_numbers))

    def decode_pdf_string(raw: str) -> str:
        escapes = {
            "n": "\n",
            "r": "\r",
            "t": "\t",
            "b": "\b",
            "f": "\f",
        }
        output: list[str] = []
        index = 0
        while index < len(raw):
            if raw[index] != "\\":
                output.append(raw[index])
                index += 1
                continue
            if index + 1 >= len(raw):
                break
            escaped = raw[index + 1]
            if escaped in escapes:
                output.append(escapes[escaped])
                index += 2
            elif escaped.isdigit():
                digits = raw[index + 1:index + 4]
                digits = digits.rstrip(" ")
                output.append(chr(int(digits[:3], 8)))
                index += 1 + len(digits)
            else:
                output.append(escaped)
                index += 2
        return "".join(output)

    def text_from_stream(stream: bytes) -> str:
        text = stream.decode("latin-1", errors="replace")
        pieces: list[str] = []
        for block in re.findall(r"BT\b(.*?)ET\b", text, flags=re.DOTALL):
            for raw_string in re.findall(r"\((?:\\.|[^\\)])*\)", block):
                pieces.append(decode_pdf_string(raw_string[1:-1]))
        return " ".join(pieces).strip()

    extracted_pages: list[str] = []
    if pages:
        for _, content_numbers in pages:
            page_text = " ".join(
                text_from_stream(objects[number][1])
                for number in content_numbers
                if number in objects
            ).strip()
            extracted_pages.append(page_text)
    else:
        for _, stream in objects.values():
            page_text = text_from_stream(stream)
            if page_text:
                extracted_pages.append(page_text)
    return extracted_pages


def chunk_page_text(page_text: str, page_number: int) -> list[tuple[int, str, int]]:
    if not page_text:
        return []
    chunks: list[tuple[int, str, int]] = []
    start = 0
    chunk_index = 0
    while start < len(page_text):
        end = min(start + 900, len(page_text))
        chunk = page_text[start:end].strip()
        if chunk:
            chunks.append((page_number, chunk, chunk_index))
            chunk_index += 1
        if end == len(page_text):
            break
        start = end - 150
    return chunks


def process_pdf_upload(file_name: str, pdf_bytes: bytes) -> dict[str, int | str]:
    if not file_name.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are accepted.")
    if not pdf_bytes:
        raise ValueError("The PDF file is empty.")
    if not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError("The uploaded file is not a valid PDF.")

    pages = extract_pdf_pages(pdf_bytes)
    if not pages:
        raise ValueError("No extractable text was found in the PDF.")

    chunks: list[tuple[int, str, int]] = []
    for page_number, page_text in enumerate(pages, start=1):
        chunks.extend(chunk_page_text(page_text, page_number))
    if not chunks:
        raise ValueError("No extractable text was found in the PDF.")

    title = file_name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    if title.lower().endswith(".pdf"):
        title = title[:-4]
    uploaded_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    document_id = save_document_with_chunks(
        title,
        file_name,
        len(pages),
        "ready",
        uploaded_at,
        chunks,
    )
    return {
        "id": document_id,
        "title": title,
        "page_count": len(pages),
        "status": "ready",
        "chunk_count": len(chunks),
    }


def ensure_default_document() -> dict[str, int | str] | None:
    initialize_database()
    connection = get_connection()
    try:
        chunk_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM chunks
            JOIN documents ON documents.id = chunks.document_id
            WHERE documents.title = ?
            """,
            (DEFAULT_DOCUMENT_NAME.removesuffix(".pdf"),),
        ).fetchone()[0]
    finally:
        connection.close()

    if chunk_count:
        return None

    default_document_path = Path(__file__).with_name(DEFAULT_DOCUMENT_NAME)
    if not default_document_path.is_file():
        raise FileNotFoundError(
            f"Default document is missing: {default_document_path}"
        )
    return process_pdf_upload(
        default_document_path.name,
        default_document_path.read_bytes(),
    )


def create_session(title: str | None = None) -> int:
    initialize_database()
    connection = get_connection()
    try:
        with connection:
            cursor = connection.execute(
                "INSERT INTO sessions (title, created_at) VALUES (?, ?)",
                (title, datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
            return cursor.lastrowid
    finally:
        connection.close()


def save_message(session_id: int, role: str, content: str) -> int:
    initialize_database()
    connection = get_connection()
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO messages (session_id, role, content, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    session_id,
                    role,
                    content,
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
            return cursor.lastrowid
    finally:
        connection.close()


def load_messages(session_id: int) -> list[dict[str, int | str]]:
    initialize_database()
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, session_id, role, content, created_at
            FROM messages
            WHERE session_id = ?
            ORDER BY id
            """,
            (session_id,),
        ).fetchall()
        return [
            {
                "id": row[0],
                "session_id": row[1],
                "role": row[2],
                "content": row[3],
                "created_at": row[4],
            }
            for row in rows
        ]
    finally:
        connection.close()


def load_sessions() -> list[dict[str, int | str]]:
    initialize_database()
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, title, created_at
            FROM sessions
            ORDER BY id DESC
            """
        ).fetchall()
        return [
            {
                "id": row[0],
                "title": row[1],
                "created_at": row[2],
            }
            for row in rows
        ]
    finally:
        connection.close()
