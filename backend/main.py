import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from groq import Groq
from pydantic import BaseModel, Field
from pypdf import PdfReader


load_dotenv()

client = Groq(
    api_key = os.getenv("GROQ_API_KEY")
)

model = "openai/gpt-oss-120b"
app = FastAPI()

# allow the frontend (opened from a file or another port) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

#pdf extraction
def read_pdf(file_path):
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text

class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = []

class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None

    total_experience_years: float | None = None

    skills: list[str] = []
    experiences: list[Experience] = []
    education: list[str] = []
    projects: list[str] = []
    certifications: list[str] = []

resume_schema = Resume.model_json_schema()

class ChatRequest(BaseModel):
    question:str

def ask_candidate(question: str, resume: Resume):
    system_prompt = f"""
    You are an AI assistant representing a job candidate.
    Below is everything you know about the candidate.

    {resume.model_dump_json(indent = 2)}

    Rules:

    1. Answer only using this information.
    2. Never hallucinate.
    3. If information is unavailable,
    say:
    "I don't have enough information to answer that."
    5. Answer as if HR is interviewing this candidate.
    """

    response = client.chat.completions.create(
        model = model,
        messages = [
            {
                "role":"system",
                "content": system_prompt
            },

            {
                "role":"user",
                "content": question
            }
        ]
    )

    return response.choices[0].message.content
#parse resume
def parse_resume(resume_text):
    system_prompt = f"""
    You are an expert resume parser.

    Extract information from the resume based on its meaning,
    not only based on exact section headings

    Different resumes may use different headings

    For example:
    -Experience
    - Professional Experience
    - Work history
    - Employment
    - Internships

    These may all contain relevant experience.

    skills may also appear in the skills section, work experience, internships or projects.

    Return ONLY valid JSON matching this schema:

    {json.dumps(resume_schema)}

    Important rules:

    1. Do not invent information.
    2. If a value is not available, return null.
    3. If a list has no information, return an empty list.
    4. Include internships inside experiences.
    5. Extract skills mentioned across the entire resume.
    """

    user_prompt = f"""
    Parse the following resume:
    
    {resume_text}
    """

    message_system = {
        "role" : "system",
        "content" : system_prompt
    }

    message_user = {
        "role" : "user",
        "content" : user_prompt
    }

    messages = [message_system, message_user]
    response_format = {
        "type" : "json_object"
    }

    response = client.chat.completions.create(model=model, messages = messages, response_format = response_format)
    raw_output = response.choices[0].message.content
    data = json.loads(raw_output)
    resume = Resume(**data)
    return resume


# parse the resume once and reuse it (parsing is a slow LLM call)
cached_resume = None

def get_resume():
    global cached_resume
    if cached_resume is None:
        resume_text = read_pdf(Path("my_resume.pdf"))
        cached_resume = parse_resume(resume_text)
    return cached_resume


class SuggestRequest(BaseModel):
    question: str
    answer: str

def suggest_questions(question: str, answer: str) -> list[str]:
    prompt = f"""
    HR asked: {question}
    Candidate answered: {answer}

    Suggest 3 short follow-up questions HR could ask next, based on this exchange.
    Each question must be under 10 words.
    Return JSON: {{"questions": ["...", "...", "..."]}}
    """
    response = client.chat.completions.create(
        model = model,
        messages = [{"role": "user", "content": prompt}],
        response_format = {"type": "json_object"}
    )
    data = json.loads(response.choices[0].message.content)
    return data.get("questions", [])[:3]


@app.get("/")
def home():
    # force a fresh parse (e.g. after replacing my_resume.pdf)
    global cached_resume
    cached_resume = None
    resume = get_resume()
    print(resume.model_dump_json(indent=2))
    return {
        "message" : "Resume Parsed Succesfully!"
    }


@app.post("/chat")
def chat(request: ChatRequest):
    resume = get_resume()
    answer = ask_candidate(request.question, resume)
    return{
        "answer":answer
    }


@app.post("/suggest")
def suggest(request: SuggestRequest):
    return {
        "suggestions": suggest_questions(request.question, request.answer)
    }
