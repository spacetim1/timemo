"""
TiMemo FastAPI Backend

Endpoints:
- POST /api/auth/signup     - Create account
- POST /api/auth/login      - Login
- GET  /api/assessment       - Get BFI-10 questions
- POST /api/assessment       - Submit answers, get profile
- GET  /api/profile          - Get user profile + config
- GET  /api/messages         - Get today's messages
- POST /api/chat             - Send message, get response
- POST /api/task             - Set/clear current task
- POST /api/feedback         - Submit thumbs up/down
"""

from dotenv import load_dotenv
load_dotenv()

import os
import json
import logging
from datetime import datetime, date
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types as genai_types
from supabase import create_client, Client

from assessment import get_questions, score_assessment
from profile_configs import match_profile, get_profile_config, PROFILES
from agents import generate_response

# ── Logging ──
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("timemo")

# ── Config ──
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")  # anon key
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")  # service role key
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# ── Clients ──
supabase: Client = None
gemini_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global supabase, gemini_client
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    logger.info("TiMemo backend started")
    yield
    logger.info("TiMemo backend shutting down")


app = FastAPI(title="TiMemo", version="1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Auth helpers ──
async def get_current_user(request: Request) -> dict:
    """Extract and validate the JWT from the Authorization header."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")

    token = auth_header.split(" ", 1)[1]

    try:
        # Create a client with the user's token to respect RLS
        user_client = create_client(SUPABASE_URL, SUPABASE_KEY)
        user = user_client.auth.get_user(token)
        if not user or not user.user:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {"id": user.user.id, "email": user.user.email, "token": token}
    except Exception as e:
        logger.error(f"Auth error: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")


def get_user_client(token: str) -> Client:
    """Create a Supabase client authenticated as the user (respects RLS)."""
    client = create_client(SUPABASE_URL, SUPABASE_KEY)
    client.postgrest.auth(token)
    return client


# ── Request/Response models ──
class SignupRequest(BaseModel):
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class AssessmentSubmission(BaseModel):
    answers: list[int]  # 10 integers, 1-5
    core_goals: list[str] = []

class ChatMessage(BaseModel):
    message: str

class TaskUpdate(BaseModel):
    task: str | None = None

class FeedbackSubmission(BaseModel):
    message_id: str
    rating: str  # 'positive' or 'negative'


# ── Auth endpoints ──
@app.post("/api/auth/signup")
async def signup(req: SignupRequest):
    try:
        result = supabase.auth.sign_up({
            "email": req.email,
            "password": req.password,
        })
        if result.user:
            if not result.session:
                raise HTTPException(
                    status_code=400,
                    detail="Check your email to confirm your account, then log in.",
                )
            return {
                "user_id": result.user.id,
                "access_token": result.session.access_token,
            }
        raise HTTPException(status_code=400, detail="Signup failed")
    except Exception as e:
        logger.error(f"Signup error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/auth/login")
async def login(req: LoginRequest):
    try:
        result = supabase.auth.sign_in_with_password({
            "email": req.email,
            "password": req.password,
        })
        if result.user and result.session:
            return {
                "user_id": result.user.id,
                "access_token": result.session.access_token,
            }
        raise HTTPException(status_code=401, detail="Invalid credentials")
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=400, detail="Invalid credentials")


# ── Assessment endpoints ──
@app.get("/api/assessment")
async def get_assessment():
    """Return the BFI-10 questions."""
    return {"questions": get_questions()}


@app.post("/api/assessment")
async def submit_assessment(
    submission: AssessmentSubmission,
    user: dict = Depends(get_current_user),
):
    """Score the BFI-10, assign a profile, and store in Supabase."""
    try:
        big_five = score_assessment(submission.answers)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    profile_type = match_profile(big_five)
    profile_config = get_profile_config(profile_type)

    metadata = {
        "big_five": big_five,
        "core_goals": submission.core_goals,
        "current_task": None,
        "assessment_completed_at": datetime.utcnow().isoformat(),
    }

    # Use service key to bypass RLS for insert (user just created)
    service_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

    try:
        service_client.table("user_memories").upsert({
            "user_id": user["id"],
            "profile_type": profile_type,
            "metadata": metadata,
        }).execute()
    except Exception as e:
        logger.error(f"Failed to store profile: {e}")
        raise HTTPException(status_code=500, detail="Could not save profile")

    return {
        "profile_type": profile_type,
        "profile_label": profile_config["label"],
        "profile_reveal": profile_config["profile_reveal"],
        "big_five": big_five,
    }


# ── Profile endpoint ──
@app.get("/api/profile")
async def get_profile(user: dict = Depends(get_current_user)):
    """Get the user's profile and config."""
    client = get_user_client(user["token"])

    result = client.table("user_memories") \
        .select("*") \
        .eq("user_id", user["id"]) \
        .maybe_single() \
        .execute()

    if not result.data:
        raise HTTPException(status_code=404, detail="Profile not found. Complete the assessment first.")

    profile_config = get_profile_config(result.data["profile_type"])
    metadata = result.data["metadata"]

    return {
        "profile_type": result.data["profile_type"],
        "profile_label": profile_config["label"],
        "big_five": metadata.get("big_five", {}),
        "core_goals": metadata.get("core_goals", []),
        "current_task": metadata.get("current_task"),
        "profile_reveal": profile_config["profile_reveal"],
    }


# ── Messages endpoint ──
@app.get("/api/messages")
async def get_messages(user: dict = Depends(get_current_user)):
    """Get today's messages for the chat."""
    client = get_user_client(user["token"])
    today = date.today().isoformat()

    result = client.table("messages") \
        .select("*") \
        .eq("user_id", user["id"]) \
        .gte("created_at", f"{today}T00:00:00") \
        .order("created_at", desc=False) \
        .limit(50) \
        .execute()

    return {"messages": result.data or []}


# ── Chat endpoint ──
@app.post("/api/chat")
async def chat(
    msg: ChatMessage,
    user: dict = Depends(get_current_user),
):
    """Main chat endpoint. Runs the full orchestrator pipeline."""
    start = datetime.utcnow()
    client = get_user_client(user["token"])

    # Step 1: Load user context
    profile_result = client.table("user_memories") \
        .select("*") \
        .eq("user_id", user["id"]) \
        .maybe_single() \
        .execute()

    if not profile_result.data:
        raise HTTPException(status_code=404, detail="Complete the assessment first")

    user_data = profile_result.data
    metadata = user_data["metadata"]
    profile_config = get_profile_config(user_data["profile_type"])
    core_goals = metadata.get("core_goals", [])
    current_task = metadata.get("current_task")

    # Load today's messages
    today = date.today().isoformat()
    messages_result = client.table("messages") \
        .select("role, content") \
        .eq("user_id", user["id"]) \
        .gte("created_at", f"{today}T00:00:00") \
        .order("created_at", desc=False) \
        .limit(30) \
        .execute()
    today_messages = messages_result.data or []

    # Load recent daily summaries
    summaries_result = client.table("daily_summaries") \
        .select("*") \
        .eq("user_id", user["id"]) \
        .order("date", desc=True) \
        .limit(5) \
        .execute()
    daily_summaries = summaries_result.data or []

    # Step 2: Store user message
    client.table("messages").insert({
        "user_id": user["id"],
        "role": "user",
        "content": msg.message,
        "current_task": current_task,
    }).execute()

    # Add user message to context for this call
    today_messages.append({"role": "user", "content": msg.message})

    # Step 3: Generate response through orchestrator
    response_text = await generate_response(
        user_message=msg.message,
        profile_config=profile_config,
        core_goals=core_goals,
        current_task=current_task,
        daily_summaries=daily_summaries,
        today_messages=today_messages,
        model=gemini_client,
    )

    # Step 4: Store assistant message
    assistant_msg = client.table("messages").insert({
        "user_id": user["id"],
        "role": "assistant",
        "content": response_text,
        "current_task": current_task,
    }).execute()

    latency = (datetime.utcnow() - start).total_seconds()
    logger.info(f"Chat response: user={user['id'][:8]}, latency={latency:.2f}s, profile={user_data['profile_type']}")

    return {
        "message": response_text,
        "message_id": assistant_msg.data[0]["id"] if assistant_msg.data else None,
    }


# ── Task endpoint ──
@app.post("/api/task")
async def update_task(
    task: TaskUpdate,
    user: dict = Depends(get_current_user),
):
    """Set or clear the current task."""
    service_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

    # Update the current_task in metadata
    result = service_client.table("user_memories") \
        .select("metadata") \
        .eq("user_id", user["id"]) \
        .single() \
        .execute()

    if not result.data:
        raise HTTPException(status_code=404, detail="Profile not found")

    metadata = result.data["metadata"]
    metadata["current_task"] = task.task

    service_client.table("user_memories") \
        .update({"metadata": metadata}) \
        .eq("user_id", user["id"]) \
        .execute()

    return {"current_task": task.task}


# ── Feedback endpoint ──
@app.post("/api/feedback")
async def submit_feedback(
    fb: FeedbackSubmission,
    user: dict = Depends(get_current_user),
):
    """Submit thumbs up/down for a message."""
    if fb.rating not in ("positive", "negative"):
        raise HTTPException(status_code=400, detail="Rating must be 'positive' or 'negative'")

    client = get_user_client(user["token"])

    # Get user's current profile type
    profile_result = client.table("user_memories") \
        .select("profile_type") \
        .eq("user_id", user["id"]) \
        .single() \
        .execute()

    client.table("feedback").insert({
        "user_id": user["id"],
        "message_id": fb.message_id,
        "rating": fb.rating,
        "profile_type": profile_result.data["profile_type"] if profile_result.data else "unknown",
    }).execute()

    return {"status": "ok"}


# ── Health check ──
@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0"}
