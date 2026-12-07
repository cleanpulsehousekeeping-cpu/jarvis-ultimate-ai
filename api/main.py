import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI

app = FastAPI(title="JARVIS Online AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://cleanpulsehousekeeping-cpu.github.io"
    ],
    allow_credentials=False,
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type"],
)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class ChatRequest(BaseModel):
    message: str

@app.get("/")
def home():
    return {"status": "JARVIS Online AI is ready"}

@app.post("/chat")
def chat(data: ChatRequest):
    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(503, "AI key is not configured")

    try:
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input=data.message
        )
        return {"reply": response.output_text}
    except Exception:
        raise HTTPException(500, "AI request failed")
