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

Install the packages used by the Streamlit app:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For macOS/Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`.

The API additionally requires `fastapi` and `uvicorn`. Install them only when you
want to run the API:

```powershell
.\.venv\Scripts\python.exe -m pip install fastapi uvicorn
```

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

## MVP smoke test and feature freeze

The MVP feature scope is frozen after this checklist. Do not add features without
a team decision.

Install the API test dependencies if they are not already available:

```powershell
.\.venv\Scripts\python.exe -m pip install fastapi uvicorn
```

Run the full smoke test with a valid `.env` key and the public deployment URL:

```powershell
.\.venv\Scripts\python.exe tests/test_app.py --deployed-url "https://your-app.streamlit.app"
```

The test verifies:

- The Streamlit app uploads `data/sample_syllabus.pdf`.
- A document question returns an answer and source pages.
- SQLite saves the user and assistant messages.
- The study-plan tool creates a five-day plan.
- API `/health` and `/ask` return successful responses.
- The public URL responds with HTTP 200 without exposing `GEMINI_API_KEY` or
  its value.

The smoke test requires live Gemini access and a public deployment URL. A
failure in any check blocks the MVP freeze until the critical issue is fixed.

## Deployment

To deploy the MVP on Streamlit Community Cloud:

1. Push this repository to GitHub.
2. In Streamlit Community Cloud, create an app from the repository and select
   `app.py` as the main file.
3. In the app's **Advanced settings > Secrets**, add:

   ```toml
   GEMINI_API_KEY = "your_gemini_api_key_here"
   ```

   Use the value from `.streamlit/secrets.toml.example` only as the key name.
   Never paste a real key into source files or commit it to Git.
4. Deploy the app. Streamlit will install the packages in `requirements.txt`.
5. Open the public URL and test the deployment with the sample PDF.

The deployed URL should be added here when available.

Application screenshots are not yet available in this workspace.

## Sample data and privacy

- Upload only public or sample PDFs.
- Do not upload personal or private documents.
- Keep API keys and `.env` files out of source control.
- Do not include private student data in screenshots or documentation.
