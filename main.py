import os
import sqlite3
import re
from datetime import datetime, timedelta
from typing import Generator
from fastapi import FastAPI, HTTPException,Body
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from fastapi.responses import  HTMLResponse,RedirectResponse
from google.oauth2 import id_token as google_auth_id_token
from google.auth.transport import requests as google_requests
import secrets

# LangChain Structural Components
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage
from prompts import get_psychologist_system_prompt

class Settings(BaseSettings):
    app_name: str
    gemini_api_key: str
    environment: str = "development"
    min_age_limit: int = 15
    max_age_limit: int = 90
    google_client_id: str
    google_client_secret: str
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()

from google import genai
from google.genai import types
client = genai.Client(api_key=settings.gemini_api_key)

app = FastAPI(title=settings.app_name)
DB_FILE = "wellness_studio.db"

def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS journals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                content TEXT NOT NULL,
                mood_score INTEGER NOT NULL,
                FOREIGN KEY(email) REFERENCES users(email)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                FOREIGN KEY(email) REFERENCES users(email)
            )
        """)


        conn.commit()

init_db()

def compute_linguistic_score(text: str) -> int:
    msg = text.lower()
    weights = {
        "sad": -3, "lonely": -3, "depressed": -4, "hurt": -3, "cry": -2, "crying": -2,
        "anxious": -2, "stressed": -2, "overwhelmed": -3, "panic": -3,
        "happy": 3, "excited": 4, "peaceful": 3, "calm": 2, "glad": 2
    }
    return sum(weight for word, weight in weights.items() if word in msg)

def verify_and_track_streak(email: str) -> dict:
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT date(timestamp) FROM journals WHERE email = ? ORDER BY timestamp DESC", (email,))
        dates = [datetime.strptime(row[0], "%Y-%m-%d").date() for row in cursor.fetchall()]
    
    if not dates:
        return {"streak": 0, "alert_triggered": False}
    
    streak = 1
    current_date = dates[0]
    for next_date in dates[1:]:
        if current_date - next_date == timedelta(days=1):
            streak += 1
            current_date = next_date
        elif current_date - next_date == timedelta(days=0):
            continue
        else:
            break
            
    return {"streak": streak, "alert_triggered": (streak >= 7)}

# --- Pydantic Data Validation with Strict Email Rules ---
class UserLoginRequest(BaseModel):
    email: str
    name: str
    age: int = Field(..., ge=15, le=90)

    @field_validator('email')
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        # Strict Gmail-only pattern (forces ending exactly with @gmail.com)
        gmail_regex = r'^[a-zA-Z0-9._%+-]+@gmail\.com$'
        
        clean_email = v.strip().lower()
        if not re.match(gmail_regex, clean_email):
            raise ValueError('Access Denied. Only standard @gmail.com addresses are supported for streak notifications.')
        return clean_email

class StreamChatRequest(BaseModel):
    email: str
    user_input: str  # Placed inside the class fields properly

    @field_validator('email')
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        # Uniform validation across endpoints
        gmail_regex = r'^[a-zA-Z0-9._%+-]+@gmail\.com$'
        
        clean_email = v.strip().lower()
        if not re.match(gmail_regex, clean_email):
            raise ValueError('Access Denied. Invalid email format.')
        return clean_email
# --- Google Authentication Layer ---
# Temporary backend memory cache to sync browser confirmations with your terminal script
authenticated_sessions = {}

@app.get("/auth/login")
async def auth_login():
    """Generates the secure Google OAuth login pathway."""
    state = secrets.token_urlsafe(16)
    google_oauth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?response_type=id_token"
        f"&client_id={settings.google_client_id}"
        f"&redirect_uri=http://127.0.0.1:8000/auth/callback"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
        f"&nonce={secrets.token_urlsafe(16)}"
    )
    return RedirectResponse(google_oauth_url)

@app.get("/auth/callback")
async def auth_callback(id_token: str = None, token_type: str = None):
    """Processes the cryptographically signed token returned by Google."""
    html_content = """
    <html>
        <body onload="processToken()">
            <h2 style='font-family:sans-serif; text-align:center; margin-top:50px;'>
                🔐 Authenticating Session... Processing secure signatures.
            </h2>
            <script>
                function processToken() {
                    const hash = window.location.hash.substring(1);
                    if (hash && !window.location.search.includes('id_token')) {
                        window.location.href = "/auth/callback?" + hash;
                    }
                }
            </script>
        </body>
    </html>
    """
    if not id_token:
        return HTMLResponse(content=html_content, status_code=200)

    try:
        # Verify the token against Google's public security keys
        id_info = google_auth_id_token.verify_oauth2_token(
            id_token, 
            google_requests.Request(), 
            settings.google_client_id
        )
        
        verified_email = id_info.get("email")
        verified_name = id_info.get("name", "Mind Traveler")
        
        # Cache this verified state into local memory so the terminal can fetch it
        session_token = secrets.token_hex(16)
        authenticated_sessions[session_token] = {
            "email": verified_email,
            "name": verified_name
        }
        
        return HTMLResponse(
            content=f"""
            <div style='text-align:center; font-family:sans-serif; margin-top:60px;'>
                <h2 style='color:#2e7d32;'>✅ Verification Successful!</h2>
                <p>Hello, <b>{verified_name}</b>. Your profile is securely locked down.</p>
                <p style='color:#555;'>Copy this verification session token and paste it into your terminal loop:</p>
                <code style='background:#f5f5f5; padding:8px 15px; border-radius:4px; font-size:1.2em; border:1px solid #ddd;'>{session_token}</code>
            </div>
            """
        )
    except Exception as e:
        return HTMLResponse(content=f"<h2>❌ Verification Failed: {str(e)}</h2>", status_code=400)
# --- API Routing Layer ---

@app.post("/auth/login")
async def login_user(session_token: str = Body(..., embed=True)):
    """
    Validates the token from the terminal, registers/logs the user 
    using Google-verified details, and triggers personalized streaks.
    """
    # 1. Intercept the token and fetch Google verified profile information
    if session_token not in authenticated_sessions:
        raise HTTPException(status_code=401, detail="Session invalid or expired.")
        
    google_profile = authenticated_sessions[session_token]
    user_email = google_profile["email"]
    user_name = google_profile["name"]
    default_age = 23 # Google doesn't give age information; initialize safely.

    is_new_user = False
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT email, name, age FROM users WHERE email = ?", (user_email,))
        user = cursor.fetchone()
        
        if not user:
            is_new_user = True
            # Matches your exact 4-value local schema: email, name, age, created_at
            cursor.execute("INSERT INTO users VALUES (?, ?, ?, ?)", 
                           (user_email, user_name, default_age, datetime.utcnow().isoformat()))
            conn.commit()
            
        cursor.execute("SELECT content, mood_score FROM journals WHERE email = ? ORDER BY timestamp DESC LIMIT 1", (user_email,))
        last_log = cursor.fetchone()
        
    # Runs your exact verified tracking functions using verified data parameters
    streak_info = verify_and_track_streak(user_email)
    
    # Smart Greeting Assignment
    if is_new_user:
        greeting = f"Welcome to your first session, {user_name}! I am your Mind Wellness Guide. I am here to help you log your thoughts securely and clear your mind. To log a secure, permanent entry, start your message with 'Journal:'. When you are done, simply type 'exit' or 'quit' to view your weekly analytics dashboard and close the session. How can I assist you today?"
    else:
        greeting = f"Welcome back, {user_name}! I am ready to support your mind wellness space today."
        if last_log and last_log[1] < -1:
            greeting = f"Welcome back, {user_name}. Last time we spoke, you mentioned feeling weighted or stressed. How are you holding up with that specific situation right now?"

    return {
        "status": "Authenticated",
        "email": user_email, # Return this back down to terminal for session persistence
        "name": user_name,
        "proactive_greeting": greeting,
        "streak_days": streak_info["streak"],
        "trigger_streak_alert": streak_info["alert_triggered"]
    }

@app.post("/assistant/stream")
async def stream_chat(request: StreamChatRequest):
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name, age FROM users WHERE email = ?", (request.email,))
        user_profile = cursor.fetchone()
        if not user_profile:
            raise HTTPException(status_code=404, detail="User not found. Please log in first.")
        name, age = user_profile
        
        cursor.execute("SELECT content FROM journals WHERE email = ? ORDER BY id DESC LIMIT 3", (request.email,))
        historical_context = " | ".join([row[0] for row in cursor.fetchall()]) or "No past history logged."
        # 3. 🕒 NEW FEATURE: Fetch Casual Chat History restricted to a strict 3-Day Rolling Window
        # This keeps multi-user testing fast and ensures the database drops parsing overhead automatically.
        three_days_ago = (datetime.utcnow() - timedelta(days=3)).isoformat()
        cursor.execute(
            "SELECT role, message FROM chat_history WHERE email = ? AND timestamp >= ? ORDER BY id ASC",
            (request.email, three_days_ago)
        )
        history_rows = cursor.fetchall()
        
    # Calculate how many messages the user has sent in this rolling window
    user_message_count = sum(1 for role, _ in history_rows if role == 'user')
    
    # Format the conversational memory string for the model
    formatted_chat_history = ""
    for role, msg in history_rows:
        formatted_chat_history += f"{'User' if role == 'user' else 'Assistant'}: {msg}\n"
    
    
    current_mood_score = compute_linguistic_score(request.user_input)
    is_journal = request.user_input.lower().startswith("journal:")
    # If age isn't set, check if they just provided it in response to an age prompt
    if age == 0 or age is None:
        age_match = re.search(r'\b(1[5-9]|[2-8][0-9]|90)\b', request.user_input)
        if age_match:
            new_age = int(age_match.group(1))
            with sqlite3.connect(DB_FILE) as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE users SET age = ? WHERE email = ?", (new_age, request.email))
                conn.commit()
            age = new_age  # Lock into their tier immediately for the next step!

    # 4. Fetch past 3 persistent dedicated journal records for analytical context
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT content FROM journals WHERE email = ? ORDER BY id DESC LIMIT 3", (request.email,))
        historical_context = " | ".join([row[0] for row in cursor.fetchall()]) or "No past history logged."

    # 🌟 NEW FEATURE: FRIENDLY EMOTION INTERACTION LAYER
    happy_keywords = ['love', 'happy', 'excited', 'amazing', 'incredible', 'joy', 'wonderful', 'glad']
    contains_happy_word = any(word in request.user_input.lower() for word in happy_keywords)
    
    # Base system instruction

    selected_persona_rules = "You are a professional Mind Wellness Guide."
    
    if contains_happy_word and not is_journal:
        selected_persona_rules = (
            f"You are an empathetic, highly intelligent warm, vibrant, and enthusiastic best friend & Mind Wellness Guide talking to {name}. "
            "If a user is a new user and he/she does his/her chat first time with system then along with giving the user response to their talk/query ask his/her age in 3 chat. "
            "CRITICAL: Do not assume the user is stressed just because they mention college, engineering, or daily routines. "
            "Match their incredible, happy energy! Celebrate their joy completely. "
            "Carefully analyze the sentiment of their specific words. If they use positive framing (e.g., 'adorable', 'love', 'happy', 'excited' etc.), "
            "Only offer grounding or breathing exercises if they explicitly express distress, anxiety, or heavy tracking indicators. "
            "At the very end of your response, add a casual, friendly 1-sentence tip letting them know and also suggest them tell the reason if they wish to share in chat "
            "that if they want to save this beautiful memory into their permanent weekly analytics dashboard, "
            "they can write it again starting with the keyword 'journal:'."
        )
    elif is_journal:
        selected_persona_rules = f"You are a Mind Wellness Guide logging a secure entry for {name}. Validate their feelings warmly."

    if is_journal:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO journals (email, timestamp, content, mood_score) VALUES (?, ?, ?, ?)",
                           (request.email, datetime.utcnow().isoformat(), request.user_input, current_mood_score))
            conn.commit()

    # 5. 🔥 CHOOSE THE SYSTEM PROMPT DYNAMICALLY BASED ON TRUST LEVEL
    if age == 0 or age is None:
        if user_message_count < 2:
            # 🌸 Phase 1: Build Rapport, Comfort, and Warmth First!
            age_group_prompt = (
                f"You are a warm, highly empathetic best friend talking to {name}. This is the absolute start of your relationship. "
                "Focus entirely on greeting them beautifully, asking light interactive questions about how their day is treating them, "
                "and validating their initial feelings. Do NOT ask for their age yet. Keep the atmosphere cozy, completely safe, and natural."
            )
        else:
            # 🌸 Phase 2: Smoothly ask for their age as part of the natural conversation flow
            age_group_prompt = (
                f"You are a warm, supportive best friend chatting with {name}. A couple of lines have passed, so you have built good rapport. "
                "Respond to their latest thought compassionately. Then,you are explicitly REQUIRED to finish your response by adding a casual, friendly "
                "request asking how old they are so you can customize your advice perfectly for their specific life routine. Frame it beautifully, not clinically."
            )
    else:
        # 🌸 Phase 3: Trust is established and Age is unlocked! Apply the 4-tier segmentation
        if 19 <= age <= 30:
            age_group_prompt = (
                f"USER SEGMENT [19-30 YOUNG ADULT/STUDENT]: {name} is building their future. Speak as an energetic, relatable, tech-savvy peer. "
                "Understand pressures around university routines (like engineering studies), career mapping, and peer relationships. Use clean, modern vocabulary with warm emojis (✨, 💻, 🚀)."
            )
        elif 31 <= age <= 50:
            age_group_prompt = (
                f"USER SEGMENT [31-50 MID-LIFE BUILDER]: {name} is navigating an active phase of life. Speak as a grounded, reassuring lifestyle consultant. "
                "Empathize heavily with work-life balance, corporate stress, family commitments, and burnout mitigation. Keep your style practical."
            )
        elif 51 <= age <= 75:
            age_group_prompt = (
                f"USER SEGMENT [51-75 TRANSITION & MATURITY]: {name} is exploring long-term personal space. Speak as a deeply thoughtful, calming, warm life guide. "
                "Focus validation on lifestyle shifts, physical well-being tracking, and finding slow mindfulness."
            )
        elif 76 <= age <= 90:
            age_group_prompt = (
                f"USER SEGMENT [76-90 GOLDEN LEGACY]: {name} is in their highly respected golden years. Speak with exceptional patience, deep respect, and traditional comfort. "
                "ABSOLUTELY AVOID internet slang or excessive emoji icons. Focus answers on cognitive peace and gentle day-to-day comfort."
            )
        else:
            age_group_prompt = f"Speak as a friendly, supportive peer counseling {name} who is {age} years old."
    
    # Ensure this block is aligned properly with your function indentation
    psychologist_system_prompt = get_psychologist_system_prompt(
        name=name,
        selected_persona_rules=selected_persona_rules,
        age_group_prompt=age_group_prompt
    )
    prompt_template = ChatPromptTemplate.from_messages([
        SystemMessage(content=psychologist_system_prompt),
        HumanMessage(content=(
            f"[INTERNAL DATA INJECTION - INVISIBLE TO USER]\n"
            f"Silent Context: {historical_context}\n"
            f"Active Conversational Memory (Past 3 Days):\n{formatted_chat_history}\n"
            f"Metric Intercept Score: {current_mood_score}\n"
            f"Is Archive Committed: {is_journal}\n\n"
            f"User Input: {request.user_input}"
        ))
    ])
    
    formatted_prompt = prompt_template.format()

    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_history (email, timestamp, role, message) VALUES (?, ?, ?, ?)",
            (request.email, datetime.utcnow().isoformat(), "user", request.user_input)
        )
        conn.commit()

    def generate_stream_chunks() -> Generator[str, None, None]:
        full_response_text = ""
        try:
            response_stream = client.models.generate_content_stream(
                model='gemini-2.5-flash',
                contents=formatted_prompt,
                config=types.GenerateContentConfig(temperature=0.7,
                top_p=0.8,                # Limits choice to top 80% probable tokens for consistency
                max_output_tokens=500     # Hard cutoff to enforce the 2-5 sentence brevity rule
                )
            )
            for chunk in response_stream:
                if chunk.text:
                    full_response_text += chunk.text
                    yield chunk.text
            
            with sqlite3.connect(DB_FILE) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO chat_history (email, timestamp, role, message) VALUES (?, ?, ?, ?)",
                    (request.email, datetime.utcnow().isoformat(), "model", full_response_text)
                )
                conn.commit()


        except Exception as e:
            # 👈 THIS WILL PRINT THE REAL ERROR IN YOUR UVICORN TERMINAL LOGS
            print(f"\n❌ GEMINI API STREAMING ERROR: {e}\n")
            yield f"\n[Backend Error Connection Loop: {str(e)}]"

    return StreamingResponse(generate_stream_chunks(), media_type="text/plain")

@app.get("/analytics/exit-report/{email}")
async def generate_exit_report(email: str):
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT mood_score FROM journals WHERE email = ? ORDER BY id DESC LIMIT 7", (email,))
        rows = cursor.fetchall()
        
    if not rows:
        return {"report": "\n📊 YOUR WEEKLY WELLNESS ACCURACY DASHBOARD:\n No journal entries tracked this session. Keep writing to build your wellness dashboard!\n\nOverall Wellness Index Rating: 0.0 😐"}
        
    scores = [row[0] for row in rows]
    avg_score = sum(scores) / len(scores)
    emoji = "😊" if avg_score > 0.5 else "😢" if avg_score < -0.5 else "😐"
    
    chart = ["\n📊 YOUR WEEKLY WELLNESS ACCURACY DASHBOARD:"]
    for idx, val in enumerate(reversed(scores)):
        # 💡 FIX: Safely scale decimal scores (like 0.7) to integer bars (7 blocks) so string multiplication works!
        if isinstance(val, float) and abs(val) <= 1.0:
            display_units = int(abs(val) * 10)
        else:
            display_units = int(abs(val))
            
        bar = "#" * display_units if display_units > 0 else "|"
        tag = "(+)" if val > 0 else "(-)" if val < 0 else "(•)"
        chart.append(f" Entry {idx+1}: {tag} {bar} ({val})")
        
    chart.append(f"\nOverall Wellness Index Rating: {round(avg_score, 2)} {emoji}")
    return {"report": "\n".join(chart)}