import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import db
from backend import create_study_plan, load_messages
from streamlit.testing.v1 import AppTest


SAMPLE_PDF = PROJECT_ROOT / "data" / "sample_syllabus.pdf"
QUESTION = "What are the units listed in the syllabus?"


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def check_ui() -> tuple[int, str]:
    at = AppTest.from_file(
        str(PROJECT_ROOT / "app.py"),
        default_timeout=60,
    ).run()
    check(not at.exception, "The Streamlit app raised an exception.")

    pdf_bytes = SAMPLE_PDF.read_bytes()
    at.file_uploader[0].set_value(
        (SAMPLE_PDF.name, pdf_bytes, "application/pdf")
    )
    at.run()
    check(
        any("sample_syllabus" in success.value for success in at.success),
        "The sample PDF upload did not succeed.",
    )

    at.chat_input[0].set_value(QUESTION)
    at.run()
    check(not at.exception, "The document question raised an exception.")
    check(
        any("units" in markdown.value.casefold() for markdown in at.markdown),
        "The document answer did not mention units.",
    )
    check(
        any("Source pages:" in caption.value for caption in at.caption),
        "The answer did not show source pages.",
    )

    session_id = int(at.session_state["session_id"])
    messages = load_messages(session_id)
    check(
        any(message["role"] == "user" for message in messages),
        "SQLite history did not save the user message.",
    )
    check(
        any(message["role"] == "assistant" for message in messages),
        "SQLite history did not save the assistant answer.",
    )
    return session_id, at.markdown[-1].value


def check_study_tool() -> None:
    plan = create_study_plan("Data Structures", 5)
    check(plan["title"] == "Study plan: Data Structures", "Study-plan title failed.")
    check(len(plan["days"]) == 5, "Study-plan day count failed.")
    check(
        all("tasks" in day and len(day["tasks"]) == 2 for day in plan["days"]),
        "Study-plan tasks failed.",
    )


def check_api(session_id: int) -> None:
    from fastapi.testclient import TestClient

    from api import app

    client = TestClient(app)
    health = client.get("/health")
    check(health.status_code == 200, "API /health did not return HTTP 200.")
    check(health.json()["status"] == "ok", "API /health status failed.")
    check(health.json()["database"] == "ok", "API /health database failed.")

    ask = client.post("/ask", json={"question": QUESTION, "session_id": session_id})
    check(ask.status_code == 200, "API /ask did not return HTTP 200.")
    check(
        "units" in ask.json()["answer"].casefold(),
        "API /ask answer did not mention units.",
    )
    check(
        bool(ask.json()["sources"]) and all(
            "page" in source and "text" in source
            for source in ask.json()["sources"]
        ),
        "API /ask sources failed.",
    )


def check_deployed_url(url: str) -> None:
    try:
        with urlopen(url, timeout=20) as response:
            body = response.read().decode("utf-8", errors="replace")
            check(response.status == 200, "Deployed URL did not return HTTP 200.")
    except (OSError, URLError) as error:
        raise AssertionError(f"Deployed URL was unavailable: {error}") from error

    check(
        "GEMINI_API_KEY" not in body,
        "The deployed page exposed the secret key name.",
    )
    api_key = os.getenv("GEMINI_API_KEY")
    check(
        not api_key or api_key not in body,
        "The deployed page exposed the Gemini API key.",
    )


def run() -> int:
    parser = argparse.ArgumentParser(description="Run the DOCUMIND MVP smoke test.")
    parser.add_argument(
        "--deployed-url",
        default=os.getenv("DEPLOYED_URL"),
        help="Public Streamlit Community Cloud URL.",
    )
    args = parser.parse_args()

    load_dotenv(PROJECT_ROOT / ".env")
    check(bool(os.getenv("GEMINI_API_KEY")), "GEMINI_API_KEY is missing.")
    check(bool(args.deployed_url), "Provide --deployed-url or DEPLOYED_URL.")

    with TemporaryDirectory() as temporary_directory:
        db.DB_PATH = Path(temporary_directory) / "documind.db"
        db.initialize_database()

        session_id, _ = check_ui()
        print("PASS: upload, question, source page, and SQLite history")

        check_study_tool()
        print("PASS: study tool")

        check_api(session_id)
        print("PASS: API /health and /ask")

    check_deployed_url(args.deployed_url)
    print("PASS: deployed URL")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except AssertionError as error:
        print(f"FAIL: {error}")
        raise SystemExit(1)
