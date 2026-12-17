# DOCUMIND

DOCUMIND is a local Python app for asking grounded questions about public PDF documents. It uses Streamlit for the UI, SQLite for saved sessions and document chunks, and Gemini through an OpenAI-compatible client.

## Requirements

- Python 3
- A Gemini API key for AI answers
- A public or sample PDF for testing

## Setup

From the project directory, create a virtual environment:

```powershell
python -m venv .venv
```

Install the packages used by the app:

```powershell
.\.venv\Scripts\python.exe -m pip install streamlit fastapi uvicorn openai python-dotenv
```

For macOS/Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`.

`requirements.txt` is currently empty, so the explicit package command above is required.

## Environment

Create a local `.env` file from the example:

```powershell
Copy-Item .env.example .env
```

Open `.env` and replace the placeholder with your own Gemini key:

```dotenv
GEMINI_API_KEY=your_gemini_api_key_here
```

Never commit `.env`, paste a key into source files, or share a key in screenshots.

## Run the Streamlit app

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL shown by Streamlit. Upload only public or sample PDFs; do not upload personal or private documents.

The sample PDF is at `data/sample_syllabus.pdf`.

## Run the API

In one terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

In another terminal, check health:

```powershell
Invoke-RestMethod -Method Get -Uri 'http://127.0.0.1:8000/health'
```

The `/ask` endpoint expects JSON:

```json
{
  "question": "What are the units listed in the syllabus?",
  "session_id": 1
}
```

The `/upload` endpoint accepts a multipart PDF file named `file`.

## Architecture

- `app.py`: Streamlit UI, chat history, upload control, source passages, and no-result states.
- `backend.py`: PDF extraction, chunk search, session/message helpers, and study-plan tool.
- `db.py`: SQLite connection, schema, and parameterized database writes.
- `ai.py`: Gemini OpenAI-compatible client, system prompt, grounded answers, and tool calls.
- `api.py`: FastAPI `/health`, `/ask`, and `/upload` endpoints.
- `data/sample_syllabus.pdf`: Public sample PDF used for local testing.
- `tests/test_ai.py`: Five live AI behavior checks.

## Tests

Initialize the database:

```powershell
.\.venv\Scripts\python.exe db.py
```

Compile the Python files:

```powershell
.\.venv\Scripts\python.exe -m py_compile app.py backend.py db.py ai.py api.py tests/test_ai.py
```

Run the five live AI checks with a valid `.env` key:

```powershell
.\.venv\Scripts\python.exe tests/test_ai.py
```

The live checks cover two document answers, off-topic refusal, prompt-injection refusal, and a study-plan tool request.

## Deployment

For Streamlit Community Cloud, deploy `app.py`, add `GEMINI_API_KEY` as a secret in the deployment settings, and keep `.env` out of source control. The deployed URL should be added here when available.

Application screenshots are not yet available in this workspace.

## Sample data and privacy

- Upload only public or sample PDFs.
- Do not upload personal or private documents.
- Keep API keys and `.env` files out of source control.
- Do not include private student data in screenshots or documentation.
