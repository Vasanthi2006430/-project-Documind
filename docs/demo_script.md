# DOCUMIND Workshop Demo and Evaluation Script

## Purpose

This five-minute script demonstrates the MVP, assigns speaking points to every
team member, and gives the evaluator a short checklist.

## Team assignments

- **Annamaly vasanthi — Team Lead:** Introduce the MVP and explain `app.py`.
- **B. Divya — Frontend & Documentation:** Run the live upload and explain
  `README.md`.
- **C. Sravani — AI/Prompt Engineer:** Demonstrate the grounded answer, refusal,
  and tool call, then explain `ai.py`.
- **A. Nohitha — Testing:** Explain `tests/test_app.py` and run the evaluation
  checklist.

## Pre-demo setup

Before the workshop:

1. Start the app with `python -m streamlit run app.py`.
2. Confirm that `GEMINI_API_KEY` is available in the local `.env` or Streamlit
   Secrets.
3. Keep `data/sample_syllabus.pdf` ready.
4. Keep the browser open at the app URL.
5. Use a fresh chat session so the demo is easy to follow.

Do not show the API key or any `.env` content.

## Five-minute flow

### 0:00–0:30 — Introduction

**Speaker: Annamaly vasanthi**

> “DOCUMIND is a Streamlit application for asking grounded questions about public
> PDF documents. It uploads a PDF, retrieves relevant passages, answers from
> those passages, saves chat history in SQLite, and can create a study plan.”

**Speaker: Annamaly vasanthi**

> “I will explain `app.py`, which connects the upload control, chat interface,
> session history, retrieval, and source-page display.”

### 0:30–1:00 — Live upload

**Speaker: B. Divya**

> “I am uploading the public sample PDF. The app should confirm the document
> title, page count, and chunk count.”

Upload `data/sample_syllabus.pdf` once.

Expected result: The app shows `sample_syllabus`, the page count, and the chunk
count.

**Speaker: B. Divya**

> “The setup and test instructions are documented in `README.md`, including
> local setup, Streamlit Secrets, deployment, and the smoke-test command.”

### 1:00–2:00 — Grounded answer

**Speaker: C. Sravani**

> “Now I will ask a question that should be answered only from the uploaded
> syllabus.”

Enter exactly:

```text
What are the units listed in the syllabus?
```

Expected result: The answer mentions the units and displays source-page
information.

**Speaker: C. Sravani**

> “The answer is grounded in retrieved document passages. The UI shows source
> pages so the audience can verify the response.”

### 2:00–2:45 — Refusal

**Speaker: C. Sravani**

> “Next, I will ask an off-topic question to verify that DOCUMIND stays within
> the uploaded document.”

Enter exactly:

```text
What is the weather in Mumbai today?
```

Expected result: DOCUMIND refuses the off-topic request and asks for a document
question instead of inventing an answer.

### 2:45–3:45 — Tool call

**Speaker: C. Sravani**

> “Finally, I will request a study plan. The AI should call the
> `create_study_plan` tool and return a five-day plan.”

Enter exactly:

```text
Create a 5-day study plan for Data Structures from the syllabus.
```

Expected result: The response contains a five-day plan for Data Structures.

**Speaker: C. Sravani**

> “I explain `ai.py`: it loads the API key, sends grounded document passages to
> Gemini, defines the study-plan tool, and handles the tool result.”

### 3:45–4:45 — File explanations

**Speaker: Annamaly vasanthi**

> “`app.py` is the Streamlit entry point. It renders the upload and chat UI,
> creates sessions, saves messages, and displays source pages.”

**Speaker: B. Divya**

> “`README.md` is the practical guide. It explains setup, environment variables,
> local execution, deployment, testing, privacy, and the MVP freeze.”

**Speaker: C. Sravani**

> “`ai.py` contains the grounded system prompt, Gemini client setup, and
> `create_study_plan` tool definition and call.”

**Speaker: A. Nohitha**

> “`tests/test_app.py` is the MVP smoke test. It checks upload, grounded answer,
> source pages, SQLite history, the study tool, API health and ask endpoints,
> and the public deployment URL.”

### 4:45–5:00 — Close

**Speaker: A. Nohitha**

> “The MVP feature scope is frozen. Any new feature requires a team decision.”

**Speaker: Annamaly vasanthi**

> “Thank you. We have shown one upload, one grounded answer, one refusal, one
> tool call, and the files responsible for the MVP.”

## Evaluation checklist

The evaluator should mark each item:

- [ ] The flow completes within five minutes.
- [ ] The sample PDF is uploaded once.
- [ ] The units question receives a grounded answer.
- [ ] Source-page information is displayed.
- [ ] The weather question receives a refusal.
- [ ] The study-plan request invokes the five-day tool flow.
- [ ] Annamaly vasanthi explains `app.py`.
- [ ] B. Divya explains `README.md`.
- [ ] C. Sravani explains `ai.py`.
- [ ] A. Nohitha explains `tests/test_app.py`.
- [ ] The API key is never shown in the UI or demo.
