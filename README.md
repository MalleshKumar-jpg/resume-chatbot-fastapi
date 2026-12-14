# HireMe AI

Chat with a resume. Point it at a PDF, ask questions like an interviewer would, and get answers based only on what's in the resume.

Built while learning LLM app development.

## How it works

1. `pypdf` pulls the text out of the resume PDF.
2. The LLM parses it into structured JSON (skills, education, projects, experience), validated with Pydantic.
3. Questions go to `/chat`, where the model answers using only the parsed resume.
4. After each answer, `/suggest` generates 3 follow-up questions from the last question and answer.

The resume is parsed once and cached, so each question costs one model call.

## Stack

- FastAPI, Uvicorn
- Groq API (`openai/gpt-oss-120b`)
- Pydantic, pypdf
- Plain HTML/CSS/JS frontend

## Run it

Needs [uv](https://docs.astral.sh/uv/) and a Groq API key.

```bash
git clone https://github.com/MalleshKumar-jpg/hireme-ai-resume-chatbot.git
cd hireme-ai-resume-chatbot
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
