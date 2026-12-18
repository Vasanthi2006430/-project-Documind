from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from streamlit.testing.v1 import AppTest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import db
from backend import create_session, load_messages, save_message


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def run() -> int:
    with TemporaryDirectory() as temporary_directory:
        db.DB_PATH = Path(temporary_directory) / "documind.db"
        session_id = create_session("History test")
        message_id = save_message(session_id, "user", "old text")

        at = AppTest.from_file(
            str(PROJECT_ROOT / "app.py"),
            default_timeout=60,
        ).run()
        check(not at.exception, "The history UI raised an exception.")
        check(
            at.button(key=f"edit_message_{message_id}"),
            "The edit option was not displayed.",
        )
        check(
            at.button(key=f"delete_message_{message_id}"),
            "The delete option was not displayed.",
        )

        at.button(key=f"edit_message_{message_id}").click().run()
        at.text_area(key=f"edited_message_{message_id}").set_value("new text")
        at.button(key=f"save_message_{message_id}").click().run()
        check(
            load_messages(session_id)[0]["content"] == "new text",
            "Editing the message did not update SQLite.",
        )

        at.button(key=f"delete_message_{message_id}").click().run()
        at.button(
            key=f"confirm_delete_message_{message_id}"
        ).click().run()
        check(
            not load_messages(session_id),
            "Deleting the message did not update SQLite.",
        )

    print("PASS: edit and delete history controls")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except AssertionError as error:
        print(f"FAIL: {error}")
        raise SystemExit(1)
