# HireMe AI

Chat with a resume. Point it at a PDF, ask questions like an interviewer would, and get answers based only on what's in the resume.

Built while learning LLM app development.

## Screenshots

![Chat answering a question, with suggested follow-up questions](docs/demo.png)

## How it works

1. `pypdf` pulls the text out of the resume PDF.
2. The LLM parses it into structured JSON (skills, education, projects, experience), validated with Pydantic.
3. Questions go to `/chat`, where the model answers using only the parsed resume.
4. After each answer, `/suggest` generates 3 follow-up questions from the last question and answer.

The resume is parsed once and cached, so each question costs one model call.

## Architecture

```mermaid
flowchart LR
    UI["Frontend<br/>index.html"] -- "POST /chat<br/>POST /suggest<br/>GET /" --> API["FastAPI backend<br/>main.py"]
    API -- "read text" --> PDF[("my_resume.pdf")]
    API -- "parse / answer / suggest" --> LLM["Groq API<br/>gpt-oss-120b"]
    API -. "cached after first parse" .-> Cache[("Parsed Resume<br/>(Pydantic model)")]
```

## Request flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Frontend
    participant API as FastAPI
    participant LLM as Groq LLM

    User->>UI: Ask a question
    UI->>API: POST /chat {question}
    alt resume not parsed yet
        API->>API: Read my_resume.pdf (pypdf)
        API->>LLM: Parse resume into JSON (JSON mode)
        LLM-->>API: Resume JSON
        API->>API: Validate with Pydantic, cache it
    end
    API->>LLM: Question + parsed resume
    LLM-->>API: Answer
    API-->>UI: {answer}
    UI->>User: Show answer (Markdown rendered)
    UI->>API: POST /suggest {question, answer}
    API->>LLM: Last question + answer
    LLM-->>API: {"questions": [...]}
    API-->>UI: {suggestions}
    UI->>User: Show 3 follow-up questions
```

## Stack

- FastAPI, Uvicorn
- Groq API (`openai/gpt-oss-120b`)
- Pydantic, pypdf
- Plain HTML/CSS/JS frontend

## Run it

Needs [uv](https://docs.astral.sh/uv/) and a Groq API key.

```bash
git clone https://github.com/MalleshKumar-jpg/resume-chatbot-fastapi.git
cd resume-chatbot-fastapi
echo "GROQ_API_KEY=your_key_here" > .env
```

Put your resume at `backend/my_resume.pdf` (it isn't in the repo), then:

```bash
cd backend
uv run uvicorn main:app --reload
```

Open `frontend/index.html` in a browser.

## Endpoints

| Method | Path       | Body                    | Returns                   |
|--------|------------|-------------------------|---------------------------|
| GET    | `/`        | none                    | re-parses the resume      |
| POST   | `/chat`    | `{"question"}`          | `{"answer"}`              |
| POST   | `/suggest` | `{"question", "answer"}`| `{"suggestions": [...]}`  |
