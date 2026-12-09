import os
import requests
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from openai import OpenAI

app = FastAPI(title="JARVIS Online AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://cleanpulsehousekeeping-cpu.github.io"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)

def verify_owner(authorization: str | None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Login required")

    supabase_url = os.getenv("SUPABASE_URL")
    anon_key = os.getenv("SUPABASE_ANON_KEY")
    if not all([supabase_url, anon_key]):
        raise HTTPException(503, "Owner security not configured")

    token = authorization.split(" ", 1)[1]

    try:
        user_response = requests.get(
            f"{supabase_url}/auth/v1/user",
            headers={"apikey": anon_key, "Authorization": f"Bearer {token}"},
            timeout=10
        )
        if user_response.status_code != 200:
            raise HTTPException(401, "Invalid login")

        user_id = user_response.json().get("id")
        if not user_id:
            raise HTTPException(401, "Invalid user")

        owner_response = requests.post(
            f"{supabase_url}/rest/v1/rpc/is_jarvis_owner",
            headers={
                "apikey": anon_key,
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            },
            json={},
            timeout=10
        )
        if owner_response.status_code != 200:
            raise HTTPException(503, "Owner verification failed")
        if owner_response.json() is not True:
            raise HTTPException(403, "Owner access only")
        return user_id

    except requests.RequestException:
        raise HTTPException(503, "Authentication service unavailable")

@app.get("/")
def home():
    return {"status": "JARVIS Online AI ready"}

@app.get("/owner")
def owner_status(authorization: str | None = Header(default=None)):
    user_id = verify_owner(authorization)
    return {"owner": True, "user_id": user_id}

@app.post("/chat")
def chat(data: ChatRequest, authorization: str | None = Header(default=None)):
    verify_owner(authorization)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(503, "AI key not configured")

    try:
        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input=data.message
        )
        return {"reply": response.output_text}
    except Exception as exc:
        # Keep detailed diagnostics in private Render logs; never return secrets to the browser.
        print(f"OpenAI request failed: {type(exc).__name__}: {str(exc)[:1000]}", flush=True)
        raise HTTPException(502, "AI request failed. Check Render logs for the server-side diagnostic.")
