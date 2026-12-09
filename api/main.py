import os
import requests
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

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

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(503, "Gemini API key not configured")

    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    try:
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={
                "x-goog-api-key": api_key,
                "Content-Type": "application/json"
            },
            json={
                "contents": [{"role": "user", "parts": [{"text": data.message}]}],
                "generationConfig": {"maxOutputTokens": 1024}
            },
            timeout=60
        )
        if response.status_code != 200:
            print(
                f"Gemini request failed: HTTP {response.status_code}: {response.text[:1200]}",
                flush=True
            )
            raise HTTPException(502, f"Gemini API error ({response.status_code}). Check Render logs.")
        result = response.json()
        reply = (
            result.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text")
        )
        if not reply:
            raise HTTPException(502, "Gemini returned an empty response")
        return {"reply": reply}
    except requests.RequestException as exc:
        print(f"Gemini connection failed: {type(exc).__name__}: {str(exc)[:500]}", flush=True)
        raise HTTPException(502, "Could not connect to Gemini API. Check Render logs.")
