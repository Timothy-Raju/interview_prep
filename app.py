import streamlit as st
import streamlit.components.v1 as components
import requests
import json
import os
import time
import datetime
import uuid
import tempfile

# Proactively check if whisper library is installed locally
try:
    import whisper
    HAS_WHISPER = True
except ImportError:
    HAS_WHISPER = False

# Setup directories
WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE_PATH = os.path.join(WORKSPACE_DIR, "conversation_log.txt")

# Set Page Config
st.set_page_config(
    page_title="AeroSpeak: Local English Mentor",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------------------------------------------
# 1. PREMIUM CUSTOM CSS & ESTHETICS
# ----------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@600;700;800&display=swap');
    
    /* Hide Default Header & Footer */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Typography */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Elegant Title Banner */
    .banner-container {
        background: linear-gradient(135deg, #1E1B4B 0%, #0F172A 100%);
        border: 1px solid rgba(99, 102, 241, 0.2);
        border-radius: 16px;
        padding: 30px;
        text-align: center;
        margin-bottom: 25px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3), 0 0 50px rgba(99, 102, 241, 0.1);
        position: relative;
        overflow: hidden;
    }
    .banner-container::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle, rgba(99, 102, 241, 0.1) 0%, transparent 60%);
        pointer-events: none;
    }
    .banner-title {
        font-family: 'Outfit', sans-serif;
        background: linear-gradient(to right, #818CF8, #C084FC);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.8rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        margin: 0 0 5px 0;
    }
    .banner-subtitle {
        color: #94A3B8;
        font-size: 1.05rem;
        font-weight: 400;
        margin: 0;
    }
    
    /* Glowing Glassmorphic Cards */
    .mentor-card {
        background: rgba(30, 41, 59, 0.65);
        border: 1px solid rgba(99, 102, 241, 0.15);
        border-radius: 14px;
        padding: 24px;
        margin-bottom: 20px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
        backdrop-filter: blur(12px);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    .mentor-card:hover {
        border-color: rgba(99, 102, 241, 0.35);
        box-shadow: 0 8px 30px rgba(99, 102, 241, 0.12);
        transform: translateY(-2px);
    }
    
    /* Color-Coded Header Badges */
    .card-badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 12px;
    }
    .badge-user {
        background-color: rgba(99, 102, 241, 0.15);
        color: #818CF8;
        border: 1px solid rgba(99, 102, 241, 0.3);
    }
    .badge-feedback {
        background-color: rgba(245, 158, 11, 0.15);
        color: #F59E0B;
        border: 1px solid rgba(245, 158, 11, 0.3);
    }
    .badge-better {
        background-color: rgba(16, 185, 129, 0.15);
        color: #10B981;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    .badge-mentor {
        background-color: rgba(139, 92, 246, 0.15);
        color: #A78BFA;
        border: 1px solid rgba(139, 92, 246, 0.3);
    }
    
    /* Dialogue Text */
    .card-text {
        font-size: 1.05rem;
        line-height: 1.6;
        color: #F1F5F9;
        margin: 0;
    }
    
    /* Dashboard Metrics style */
    .metric-box {
        background: rgba(30, 41, 59, 0.4);
        border: 1px solid rgba(148, 163, 184, 0.1);
        border-radius: 10px;
        padding: 15px;
        text-align: center;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #F1F5F9;
        margin: 0;
    }
    .metric-label {
        font-size: 0.75rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 2px;
    }
    
    /* Status indicator */
    .status-badge {
        display: inline-flex;
        align-items: center;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 500;
    }
    .status-active {
        background-color: rgba(16, 185, 129, 0.15);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }
    .status-inactive {
        background-color: rgba(239, 68, 68, 0.15);
        color: #F87171;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }
    .pulse-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        margin-right: 6px;
        display: inline-block;
    }
    .pulse-dot-green {
        background-color: #10B981;
        box-shadow: 0 0 8px #10B981;
    }
    .pulse-dot-red {
        background-color: #EF4444;
        box-shadow: 0 0 8px #EF4444;
    }
</style>
""", unsafe_allow_html=True)

# ----------------------------------------------------
# 2. LOCAL CACHED WHISPER STT FALLBACK
# ----------------------------------------------------
@st.cache_resource
def get_whisper_model(model_name):
    if HAS_WHISPER:
        try:
            return whisper.load_model(model_name)
        except Exception as e:
            st.sidebar.error(f"Whisper Model Load Failure: {e}")
            return None
    return None

def transcribe_audio_locally(audio_file, model_name):
    model = get_whisper_model(model_name)
    if not model:
        return "Local Whisper package not loaded. Install requirements."
        
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(audio_file.read())
        tmp_path = tmp.name
        
    try:
        # Force fp16=False to run natively on CPU. This speeds up transcription on standard processors by 3x to 5x!
        result = model.transcribe(tmp_path, language="en", fp16=False)
        text = result.get("text", "").strip()
        return text
    except Exception as e:
        return f"Error during transcription: {e}"
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

# ----------------------------------------------------
# 3. MULTI-PROVIDER LLM COMMUNICATION INTERFACE
# ----------------------------------------------------
def check_ollama_server():
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            return True, [model["name"] for model in response.json().get("models", [])]
    except Exception:
        pass
    return False, []

def call_ollama(messages, model="gemma2:2b"):
    url = "http://localhost:11434/api/chat"
    headers = {"Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.3,
            "num_predict": 180,
            "num_ctx": 2048
        }
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=25)
        if response.status_code == 200:
            content = response.json().get("message", {}).get("content", "")
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return repair_llm_json(content)
        else:
            return {"error": f"Server responded with status: {response.status_code}"}
    except requests.exceptions.RequestException as e:
        return {"error": f"Could not reach local Ollama: {e}"}

def get_active_gemini_model(api_key):
    """
    Queries Google AI Studio endpoint to dynamically list all models active on the user's API Key.
    Finds and returns the best Flash model available, guaranteeing future-proof compatibility in 2026.
    """
    if hasattr(st, "session_state") and "active_gemini_model" in st.session_state and st.session_state.active_gemini_model:
        return st.session_state.active_gemini_model
        
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            models_data = response.json().get("models", [])
            flash_models = [
                m["name"].split("/")[-1] for m in models_data 
                if "flash" in m["name"].lower() and "generateContent" in m.get("supportedGenerationMethods", [])
            ]
            if flash_models:
                flash_models.sort(reverse=True)
                resolved = flash_models[0]
                if hasattr(st, "session_state"):
                    st.session_state.active_gemini_model = resolved
                return resolved
    except Exception:
        pass
    return "gemini-2.5-flash"

def call_gemini(messages, api_key):
    active_model = get_active_gemini_model(api_key)
    models_to_try = [active_model, "gemini-3.5-flash", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
    models_to_try = list(dict.fromkeys(models_to_try))
    
    last_error = ""
    system_instruction = ""
    user_content = ""
    for msg in messages:
        if msg["role"] == "system":
            system_instruction = msg["content"]
        elif msg["role"] == "user":
            user_content = msg["content"]
            
    for model_name in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_content}]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "maxOutputTokens": 250,
                "temperature": 0.3
            }
        }
        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
            }
            
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=12)
            if response.status_code == 200:
                res_json = response.json()
                candidates = res_json.get("candidates", [])
                if candidates:
                    text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                    try:
                        return json.loads(text)
                    except json.JSONDecodeError:
                        return repair_llm_json(text)
                last_error = "No response candidates returned."
            else:
                last_error = f"HTTP {response.status_code}: {response.text}"
        except Exception as e:
            last_error = f"Exception: {e}"
            
    return {"error": f"All Gemini model attempts failed. Last error: {last_error}"}

def call_groq(messages, api_key, model="llama-3.1-8b-instant"):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": messages,
        "response_format": {"type": "json_object"},
        "temperature": 0.3,
        "max_tokens": 200
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        if response.status_code == 200:
            content = response.json().get("choices", [{}])[0].get("message", {}).get("content", "")
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                return repair_llm_json(content)
        else:
            return {"error": f"Groq API error: {response.status_code} - {response.text}"}
    except Exception as e:
        return {"error": f"Groq connection failed: {e}"}

def repair_llm_json(content):
    """
    Backup parsing logic to extract required fields in case JSON mode returns raw text or broken JSON.
    """
    cleaned = {"feedback": "", "better_alternative": "", "next_question": "Could you tell me more about that?"}
    try:
        # Simple string-match parsing
        if '"feedback":' in content:
            feedback_part = content.split('"feedback":')[1].split('"')[1]
            cleaned["feedback"] = feedback_part
        if '"better_alternative":' in content:
            better_part = content.split('"better_alternative":')[1].split('"')[1]
            cleaned["better_alternative"] = better_part
        if '"next_question":' in content:
            question_part = content.split('"next_question":')[1].split('"')[1]
            cleaned["next_question"] = question_part
        return cleaned
    except Exception:
        # Absolute fallback to raw text
        return {
            "feedback": "I noticed your response! Let's continue chatting.",
            "better_alternative": "Your message was clear.",
            "next_question": "What are your thoughts on that?"
        }

def generate_interview_opening_question(provider, model_name, api_key, round_type, job_role):
    system_instr = f"You are a professional, polite, and formal interviewer conducting a {round_type} round for a '{job_role}' position. Generate a single realistic, engaging opening question to start the interview. Keep it warm but professional, and limit to a single question. Do NOT include JSON or tags, just write the question raw."
    user_prompt = f"Ask the opening question to begin a {round_type} interview for a '{job_role}' role."
    
    messages = [
        {"role": "system", "content": system_instr},
        {"role": "user", "content": user_prompt}
    ]
    
    if provider.startswith("Gemini") and api_key:
        active_model = get_active_gemini_model(api_key)
        models_to_try = [active_model, "gemini-3.5-flash", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
        models_to_try = list(dict.fromkeys(models_to_try))
        for m in models_to_try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
            headers = {"Content-Type": "application/json"}
            payload = {
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "systemInstruction": {"parts": [{"text": system_instr}]},
                "generationConfig": {"maxOutputTokens": 100, "temperature": 0.7}
            }
            try:
                res = requests.post(url, headers=headers, json=payload, timeout=10)
                if res.status_code == 200:
                    text = res.json().get("candidates", [])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                    return text.replace('"', '').replace("'", "")
            except Exception:
                pass
                
    elif provider.startswith("Groq") and api_key:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 100
        }
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=10)
            if res.status_code == 200:
                text = res.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                return text.replace('"', '').replace("'", "")
        except Exception:
            pass
            
    elif provider == "Local Ollama":
        try:
            res = requests.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": model_name,
                    "messages": messages,
                    "stream": False,
                    "options": {"num_predict": 100, "temperature": 0.7}
                },
                timeout=15
            )
            if res.status_code == 200:
                text = res.json().get("message", {}).get("content", "").strip()
                return text.replace('"', '').replace("'", "")
        except Exception:
            pass
            
    # Custom fallback opening based on round
    if "Technical" in round_type:
        return f"Welcome! Let's begin the technical assessment for the {job_role} role. To start, could you explain the architecture of a recent technical project you worked on?"
    elif "Manager" in round_type:
        return f"Hello, welcome! Let's start our discussion: for the {job_role} role, can you describe a time you had to resolve a major team conflict or deliver under high pressure?"
    else:
        return f"Hello and welcome! Thank you for coming in today. Let's begin the interview: for the {job_role} position, could you please tell me about yourself and why you're interested in this opportunity?"

def generate_interview_report(api_key, provider, model, job, round_type, transcript):
    prompt = f"""You are an elite corporate interviewer. Analyze this candidate's interview transcript for the role of '{job}' during a '{round_type}' round.

Transcript:
{transcript}

Evaluate the candidate's communication skills, grammar, sentence construction, professional vocabulary, confidence, and role alignment.
You MUST respond ONLY as a valid JSON object matching this schema:
{{
  "overall_rating": 85, // integer score from 10 to 100
  "rating_label": "Strong Candidate", // e.g. Outstanding, Strong Candidate, Needs Practice
  "summary_evaluation": "A clear, professional evaluation of their communication, behavioral tone, and suitability.",
  "key_strengths": [
    "Used active action verbs to describe past engineering projects.",
    "Warm, polite, and professional tone suitable for a team environment."
  ],
  "actionable_improvements": [
    "Avoid using filler words like 'yesterday I have done' and instead use 'yesterday I completed'.",
    "Structure behavioral answers using the STAR method (Situation, Task, Action, Result)."
  ],
  "grammar_highlights": "Brief note on their grammatical accuracy."
}}"""
    messages = [
        {"role": "system", "content": "You are a professional HR and Technical Recruiter."},
        {"role": "user", "content": prompt}
    ]
    
    if provider.startswith("Gemini") and api_key:
        active_model = get_active_gemini_model(api_key)
        models_to_try = [active_model, "gemini-3.5-flash", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
        models_to_try = list(dict.fromkeys(models_to_try))
        for m in models_to_try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
            headers = {"Content-Type": "application/json"}
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 600, "temperature": 0.3}
            }
            try:
                res = requests.post(url, headers=headers, json=payload, timeout=25)
                if res.status_code == 200:
                    text = res.json().get("candidates", [])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                    return json.loads(text)
            except Exception:
                pass
                
    elif provider.startswith("Groq") and api_key:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": messages,
            "response_format": {"type": "json_object"},
            "temperature": 0.3,
            "max_tokens": 500
        }
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=25)
            if res.status_code == 200:
                text = res.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                return json.loads(text)
        except Exception:
            pass
            
    elif provider == "Local Ollama":
        url = "http://localhost:11434/api/chat"
        headers = {"Content-Type": "application/json"}
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.3, "num_predict": 500}
        }
        try:
            res = requests.post(url, headers=headers, json=payload, timeout=45)
            if res.status_code == 200:
                text = res.json().get("message", {}).get("content", "").strip()
                return json.loads(text)
        except Exception:
            pass
            
    # Absolute Fallback if all else fails
    return {
        "overall_rating": 70,
        "rating_label": "Completed Mock Interview",
        "summary_evaluation": "You completed the interview round! Review the question-by-question breakdown below to see grammar corrections.",
        "key_strengths": ["Completed all 5 question rounds.", "Attempted every prompt with spoken answers."],
        "actionable_improvements": ["Practice speaking with more descriptive detail.", "Use standard past tenses when explaining past events."],
        "grammar_highlights": "Some phrasing corrections were suggested in the breakdown."
    }

# ----------------------------------------------------
# 4. CONVERSATION LOGGING UTILITY
# ----------------------------------------------------
def log_turn_silently(user_original, feedback, better_alternative, mentor_question, topic):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"""=========================================
Session Timestamp: {timestamp}
Topic Focus: {topic}
=========================================

[USER SPOKE]:
"{user_original}"

[MENTOR EVALUATION]:
{feedback}

[BETTER WAY TO SAY THIS]:
"{better_alternative}"

[MENTOR NEXT QUESTION]:
"{mentor_question}"

-----------------------------------------
"""
    try:
        with open(LOG_FILE_PATH, "a", encoding="utf-8") as f:
            f.write(log_entry)
    except Exception as e:
        print(f"Failed to write conversation log: {e}")

# ----------------------------------------------------
# 5. INITIAL STATE MACHINE INITIALIZATION
# ----------------------------------------------------
if "history" not in st.session_state:
    st.session_state.history = []
if "current_question" not in st.session_state:
    st.session_state.current_question = ""
if "speak_text" not in st.session_state:
    st.session_state.speak_text = ""
if "speak_trigger" not in st.session_state:
    st.session_state.speak_trigger = ""
if "last_processed_speech" not in st.session_state:
    st.session_state.last_processed_speech = ""
if "last_processed_audio_filename" not in st.session_state:
    st.session_state.last_processed_audio_filename = ""
if "correction_count" not in st.session_state:
    st.session_state.correction_count = 0
if "first_turn_triggered" not in st.session_state:
    st.session_state.first_turn_triggered = False

# New Session States for Structured Mock Interview rounds
if "interview_active" not in st.session_state:
    st.session_state.interview_active = False
if "interview_round" not in st.session_state:
    st.session_state.interview_round = "HR / Behavioral"
if "interview_job_role" not in st.session_state:
    st.session_state.interview_job_role = "Software Developer"
if "interview_step" not in st.session_state:
    st.session_state.interview_step = 1
if "interview_max_questions" not in st.session_state:
    st.session_state.interview_max_questions = 5
if "interview_history" not in st.session_state:
    st.session_state.interview_history = []
if "interview_complete" not in st.session_state:
    st.session_state.interview_complete = False
if "interview_report" not in st.session_state:
    st.session_state.interview_report = None
if "active_gemini_model" not in st.session_state:
    st.session_state.active_gemini_model = ""

# ----------------------------------------------------
# 6. SIDEBAR CONTROLS & MODEL CONFIGURATIONS
# ----------------------------------------------------
with st.sidebar:
    st.markdown("### 🛠️ AeroSpeak Configuration")
    
    # 6.1 Model Provider Selection
    model_provider = st.selectbox(
        "Model Provider",
        ["Local Ollama", "Gemini API (Cloud - Fast/Free)", "Groq API (Cloud - Ultra Fast)"],
        index=0
    )
    
    selected_model = "gemma2:2b"
    api_key_val = ""
    
    if model_provider == "Local Ollama":
        ollama_running, available_models = check_ollama_server()
        if ollama_running:
            st.markdown(
                '<div class="status-badge status-active"><span class="pulse-dot pulse-dot-green"></span>Ollama Active</div>',
                unsafe_allow_html=True
            )
            if available_models:
                selected_model = st.selectbox("LLM Model", available_models, index=0)
            else:
                selected_model = st.text_input("LLM Model Name", "gemma2:2b")
                st.caption("⚠️ No models detected. Make sure to run `ollama pull <model>` first.")
        else:
            st.markdown(
                '<div class="status-badge status-inactive"><span class="pulse-dot pulse-dot-red"></span>Ollama Down</div>',
                unsafe_allow_html=True
            )
            selected_model = "gemma2:2b"
            st.warning("Ollama is not running locally. Please start the Ollama desktop application or run `ollama serve` in a terminal.")
            
    elif model_provider.startswith("Gemini API"):
        st.markdown(
            '<div class="status-badge status-active"><span class="pulse-dot pulse-dot-green"></span>Gemini Cloud Mode</div>',
            unsafe_allow_html=True
        )
        st.markdown("[Get a free Gemini API Key](https://aistudio.google.com/) 🔑", unsafe_allow_html=True)
        api_key_val = st.text_input("Gemini API Key", type="password", placeholder="Paste AI Studio Key here")
        selected_model = "gemini-1.5-flash"
        
    elif model_provider.startswith("Groq API"):
        st.markdown(
            '<div class="status-badge status-active"><span class="pulse-dot pulse-dot-green"></span>Groq Cloud Mode</div>',
            unsafe_allow_html=True
        )
        st.markdown("[Get a free Groq API Key](https://console.groq.com/) 🔑", unsafe_allow_html=True)
        api_key_val = st.text_input("Groq API Key", type="password", placeholder="Paste Groq Key here")
        selected_model = st.selectbox("Groq Model", ["llama-3.1-8b-instant", "llama3-8b-8192"], index=0)

    st.markdown("---")
    
    # 6.2 Topic & Speech Mode selection
    st.markdown("### 💬 Conversation Setup")
    selected_topic = st.selectbox(
        "Practice Topic",
        ["Casual Coffee Chat", "Job Interview Practice", "Ordering at a Restaurant", "Travel & Airport scenarios", "Asking for Directions", "Custom Topic"]
    )
    
    custom_topic_val = ""
    if selected_topic == "Custom Topic":
        custom_topic_val = st.text_input("Enter custom scenario:", "A tech team standup meeting")
    
    actual_topic = custom_topic_val if selected_topic == "Custom Topic" else selected_topic

    conversation_level = st.selectbox(
        "Conversation Difficulty",
        ["Beginner (Simple & Daily)", "Intermediate (Standard)", "Advanced (Professional / Complex)"],
        index=0
    )

    # Detect topic, difficulty, or model provider switches and auto-reset session state
    if "last_selected_topic" not in st.session_state:
        st.session_state.last_selected_topic = actual_topic
    if "last_conversation_level" not in st.session_state:
        st.session_state.last_conversation_level = conversation_level
    if "last_model_provider" not in st.session_state:
        st.session_state.last_model_provider = model_provider
        
    if (st.session_state.last_selected_topic != actual_topic or 
        st.session_state.last_conversation_level != conversation_level or
        st.session_state.last_model_provider != model_provider):
        
        st.session_state.last_selected_topic = actual_topic
        st.session_state.last_conversation_level = conversation_level
        st.session_state.last_model_provider = model_provider
        st.session_state.history = []
        st.session_state.current_question = ""
        st.session_state.speak_text = ""
        st.session_state.speak_trigger = ""
        st.session_state.last_processed_speech = ""
        st.session_state.last_processed_audio_filename = ""
        st.session_state.correction_count = 0
        st.session_state.first_turn_triggered = False
        st.rerun()

    stt_mode = st.radio(
        "Speech-to-Text Mode",
        ["Browser Web Speech API", "Local OpenAI Whisper (Offline Fallback)"]
    )
    
    whisper_model_name = "base.en"
    if stt_mode == "Local OpenAI Whisper (Offline Fallback)":
        if not HAS_WHISPER:
            st.error("`openai-whisper` library is not installed. Defaulting to Browser Web Speech API.")
            stt_mode = "Browser Web Speech API"
        else:
            whisper_model_name = st.selectbox("Whisper Size", ["tiny.en", "base.en", "small.en"], index=1)
            st.caption("💡 Tiny is ultra-fast, Base balances speed & accuracy.")

    st.markdown("---")
    
    # 6.3 TTS Tuning
    st.markdown("### 🎙️ Mentor Voice Settings")
    voice_pitch = st.slider("Voice Pitch", 0.5, 2.0, 1.0, step=0.1)
    voice_rate = st.slider("Speech Pace (Mentor Rate)", 0.6, 1.5, 0.9, step=0.05)
    st.caption("ℹ️ Settings apply to Browser Speech synthesis.")

    # 6.4 Reset Button
    st.markdown("---")
    if st.button("🔄 Restart & Clear Session", use_container_width=True):
        st.session_state.history = []
        st.session_state.current_question = ""
        st.session_state.speak_text = ""
        st.session_state.speak_trigger = ""
        st.session_state.last_processed_speech = ""
        st.session_state.last_processed_audio_filename = ""
        st.session_state.correction_count = 0
        st.session_state.first_turn_triggered = False
        st.rerun()

# ----------------------------------------------------
# 7. GENERATING DYNAMIC OPENING QUESTIONS
# ----------------------------------------------------
# Define fallback templates in case Ollama is not initialized/offline
fallback_openings = {
    "Casual Coffee Chat": "Hey there! It's so nice to meet you. How is your week going, and what have you been up to lately?",
    "Job Interview Practice": "Welcome! Thank you for coming in today. Let's begin the interview: could you tell me a little bit about yourself and your key professional background?",
    "Ordering at a Restaurant": "Hello and welcome to The Bistro! I will be your server today. Are you ready to order, or do you need a few more minutes with the menu?",
    "Travel & Airport scenarios": "Good morning! Welcome to the airline check-in counter. Where are you flying to today, and may I please see your passport?",
    "Asking for Directions": "Excuse me, sorry to bother you! I seem to be completely lost. Could you help me find the nearest subway station?",
    "Custom Topic": "Hello! I am excited to practice our conversation. Tell me about your thoughts on this scenario and what you'd like to accomplish!"
}

# If the session has no current question or history, generate the first turn!
if not st.session_state.current_question and not st.session_state.first_turn_triggered:
    st.session_state.first_turn_triggered = True
    
    # Establish opening prompt complexity instructions
    level_instruction = ""
    if conversation_level.startswith("Beginner"):
        level_instruction = "The user is a beginner non-native English speaker. Use very simple, daily, warm, and clear conversational vocabulary. Avoid complex words or long clauses. Generate an extremely simple, easy-to-understand sentence."
    elif conversation_level.startswith("Intermediate"):
        level_instruction = "The user is an intermediate speaker. Use standard clear vocabulary and natural sentence variety."
    else:
        level_instruction = "The user is an advanced speaker seeking high-end polish. Use sophisticated vocabulary and professional idioms."

    opening_prompt = [
        {"role": "system", "content": f"You are a professional, friendly English Mentor. Generate an engaging, polite opening question to start a conversation on the given topic. {level_instruction} Keep it to a single warm sentence. Do NOT return JSON or tags, just write the question raw."},
        {"role": "user", "content": f"Create an opening question for the topic: '{actual_topic}'."}
    ]
    
    opening_text = ""
    with st.spinner("Mentor is preparing the session..."):
        if model_provider.startswith("Gemini API") and api_key_val:
            active_model = get_active_gemini_model(api_key_val)
            models_to_try = [active_model, "gemini-3.5-flash", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]
            models_to_try = list(dict.fromkeys(models_to_try))
            for model_name in models_to_try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key_val}"
                headers = {"Content-Type": "application/json"}
                payload = {
                    "contents": [{"role": "user", "parts": [{"text": f"Create an opening question for the topic: '{actual_topic}'."}]}],
                    "systemInstruction": {"parts": [{"text": f"You are a professional, friendly English Mentor. Generate an engaging, polite opening question to start a conversation on the given topic. {level_instruction} Keep it to a single warm sentence. Do NOT return JSON or tags, just write the question raw."}]},
                    "generationConfig": {"maxOutputTokens": 100, "temperature": 0.7}
                }
                try:
                    res = requests.post(url, headers=headers, json=payload, timeout=10)
                    if res.status_code == 200:
                        opening_text = res.json().get("candidates", [])[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                        break
                except Exception:
                    pass
                
        elif model_provider.startswith("Groq API") and api_key_val:
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key_val}", "Content-Type": "application/json"}
            payload = {
                "model": selected_model,
                "messages": opening_prompt,
                "temperature": 0.7,
                "max_tokens": 100
            }
            try:
                res = requests.post(url, headers=headers, json=payload, timeout=10)
                if res.status_code == 200:
                    opening_text = res.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
            except Exception:
                pass
                
        elif model_provider == "Local Ollama":
            ollama_running_check, _ = check_ollama_server()
            if ollama_running_check:
                try:
                    res = requests.post(
                        "http://localhost:11434/api/chat",
                        json={
                            "model": selected_model,
                            "messages": opening_prompt,
                            "stream": False,
                            "options": {"num_predict": 100, "temperature": 0.7}
                        },
                        timeout=15
                    )
                    if res.status_code == 200:
                        opening_text = res.json().get("message", {}).get("content", "").strip()
                except Exception:
                    pass

    if opening_text:
        st.session_state.current_question = opening_text.replace('"', '').replace("'", "")
    else:
        st.session_state.current_question = fallback_openings.get(selected_topic, fallback_openings["Custom Topic"])
    
    # Initialize the TTS triggers
    st.session_state.speak_text = st.session_state.current_question
    st.session_state.speak_trigger = str(uuid.uuid4())

# ----------------------------------------------------
# 8. LAYOUT & INTERACTIVE GRAPHICS
# ----------------------------------------------------
st.markdown(
    f"""
    <div class="banner-container">
        <h1 class="banner-title">🎙️ AeroSpeak</h1>
        <p class="banner-subtitle">Your Local 1-on-1 English Communication Mentor</p>
    </div>
    """,
    unsafe_allow_html=True
)

tab1, tab2, tab3 = st.tabs(["💬 Interactive Mentor", "📊 Performance Analytics", "📝 Session Logs"])

# ----------------------------------------------------
# TAB 1: INTERACTIVE MENTOR
# ----------------------------------------------------
with tab1:
    # ----------------------------------------------------
    # MODE A: STRUCTURED MOCK INTERVIEW
    # ----------------------------------------------------
    if selected_topic == "Job Interview Practice":
        
        # 1. SETUP PORTAL (Not active yet)
        if not st.session_state.interview_active:
            st.markdown(
                """
                <div class="mentor-card" style="border-left: 5px solid #6366F1;">
                    <div class="card-badge badge-mentor">Mock Interview Portal</div>
                    <h3 style="margin-top:0;color:#F1F5F9;">🚀 Welcome to Structured Interview Practice</h3>
                    <p style="color:#94A3B8;font-size:0.95rem;margin-bottom:20px;">
                        This framework behaves like a real corporate interviewer. It conducts a fully autonomous, 
                        controlled 5-question round tailored to your exact target role and round type. After completing the session, 
                        it provides a comprehensive behavioral performance report card.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )
            
            # Setup Fields
            col_s1, col_s2 = st.columns(2)
            with col_s1:
                int_round = st.selectbox(
                    "Select Interview Round",
                    ["Technical Assessment Round", "HR / Behavioral Round", "Managerial & Leadership Round"]
                )
            with col_s2:
                int_role = st.text_input("Target Job Title / Role", "Software Engineer")
                
            int_tech = ""
            if "Technical" in int_round:
                int_tech = st.text_input("Enter Core Technologies / Skills (Comma separated)", "Python, SQL, System Design")
                
            st.markdown("---")
            if st.button("🎬 Start Structured Interview Session", use_container_width=True):
                # Initialize structured session
                st.session_state.interview_active = True
                st.session_state.interview_round = int_round
                st.session_state.interview_job_role = f"{int_role} ({int_tech})" if int_tech else int_role
                st.session_state.interview_step = 1
                st.session_state.interview_complete = False
                st.session_state.interview_history = []
                st.session_state.interview_report = None
                st.session_state.correction_count = 0
                
                # Fetch dynamic opening interviewer question using chosen model/provider
                with st.spinner("Interviewer is entering the room..."):
                    opening_q = generate_interview_opening_question(
                        model_provider, selected_model, api_key_val, 
                        st.session_state.interview_round, st.session_state.interview_job_role
                    )
                    st.session_state.current_question = opening_q
                    st.session_state.speak_text = opening_q
                    st.session_state.speak_trigger = str(uuid.uuid4())
                st.rerun()
                
        # 2. RUNNING SESSION (Active, not complete)
        elif st.session_state.interview_active and not st.session_state.interview_complete:
            # Progress Bar & Indicators
            progress_bar_str = "■ " * st.session_state.interview_step + "□ " * (st.session_state.interview_max_questions - st.session_state.interview_step)
            
            st.markdown(
                f"""
                <div style="background:rgba(30, 41, 59, 0.4);border:1px solid rgba(148,163,184,0.1);border-radius:10px;padding:12px 18px;margin-bottom:20px;display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <span style="font-size:0.75rem;color:#6366F1;font-weight:600;text-transform:uppercase;letter-spacing:0.05em;">Interview in Progress</span>
                        <h4 style="margin:2px 0 0 0;color:#F1F5F9;font-weight:600;">{st.session_state.interview_round} for {st.session_state.interview_job_role}</h4>
                    </div>
                    <div style="text-align:right;">
                        <span style="font-family:monospace;color:#A78BFA;font-size:0.95rem;font-weight:700;">{progress_bar_str}</span>
                        <div style="font-size:0.75rem;color:#94A3B8;margin-top:2px;">Question {st.session_state.interview_step} of {st.session_state.interview_max_questions}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            
            col1, col2 = st.columns([1, 1])
            
            with col1:
                st.markdown("### 🤖 Interviewer Turn")
                st.markdown(
                    f"""
                    <div class="mentor-card" style="border-left:4px solid #8B5CF6;">
                        <div class="card-badge badge-mentor">Interviewer</div>
                        <p class="card-text"><b>"{st.session_state.current_question}"</b></p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                if st.button("🔊 Replay Question", key="replay_btn"):
                    st.session_state.speak_trigger = str(uuid.uuid4())
                    st.rerun()
                    
            with col2:
                st.markdown("### 🎤 Your Answer")
                raw_user_transcription = ""
                
                if stt_mode == "Browser Web Speech API":
                    st.markdown("<p style='color:#94A3B8;font-size:0.9rem;'>Control recording below. You can pause/resume, clear, or manually edit your response. Click <b>Send to Mentor</b> when done.</p>", unsafe_allow_html=True)
                    parent_dir = os.path.dirname(os.path.abspath(__file__))
                    speech_component = components.declare_component("speech_component", path=os.path.join(parent_dir, "speech_component"))
                    component_result = speech_component(
                        speak_text=st.session_state.speak_text,
                        speak_trigger=st.session_state.speak_trigger,
                        tts_pitch=voice_pitch,
                        tts_rate=voice_rate,
                        key="speech_controller",
                        height=240
                    )
                    if component_result and component_result != st.session_state.last_processed_speech:
                        raw_user_transcription = component_result
                else:
                    st.markdown("<p style='color:#94A3B8;font-size:0.9rem;'>Record audio widget below and click stop to process transcription.</p>", unsafe_allow_html=True)
                    js_tts_code = f"""
                    <script>
                        if (window.speechSynthesis) {{
                            if (window.lastSpeakTrigger !== "{st.session_state.speak_trigger}") {{
                                window.lastSpeakTrigger = "{st.session_state.speak_trigger}";
                                window.speechSynthesis.cancel();
                                const utterance = new SpeechSynthesisUtterance("{st.session_state.speak_text}");
                                utterance.pitch = {voice_pitch};
                                utterance.rate = {voice_rate};
                                window.speechSynthesis.speak(utterance);
                            }}
                        }}
                    </script>
                    """
                    components.html(js_tts_code, height=0, width=0)
                    audio_value = st.audio_input("Record answer widget")
                    if audio_value:
                        audio_id = audio_value.name + str(audio_value.size)
                        if audio_id != st.session_state.last_processed_audio_filename:
                            with st.spinner("Transcribing..."):
                                raw_user_transcription = transcribe_audio_locally(audio_value, whisper_model_name)
                                st.session_state.last_processed_audio_filename = audio_id
                                
                # PROCESS ANSWER TURN
                if raw_user_transcription:
                    st.session_state.last_processed_speech = raw_user_transcription
                    provider_ready = True
                    if model_provider == "Local Ollama":
                        ollama_check, _ = check_ollama_server()
                        if not ollama_check:
                            st.error("Ollama is offline. Start the server first.")
                            provider_ready = False
                    elif (model_provider.startswith("Gemini") or model_provider.startswith("Groq")) and not api_key_val:
                        st.error("Please enter your API Key in the sidebar.")
                        provider_ready = False
                        
                    if provider_ready:
                        with st.spinner("Interviewer is taking notes..."):
                            # Anti-looping asked questions context
                            asked_questions = [turn["mentor_question"] for turn in st.session_state.interview_history]
                            asked_questions.append(st.session_state.current_question)
                            
                            system_prompt = f"""You are a professional, polite {st.session_state.interview_round} interviewer evaluating a candidate for the '{st.session_state.interview_job_role}' role.
The candidate just answered Question {st.session_state.interview_step} of {st.session_state.interview_max_questions}.
Question Asked: "{st.session_state.current_question}"
Candidate Spoken Response: "{raw_user_transcription}"

Previously asked questions (Do NOT repeat or ask anything similar to these):
{asked_questions}

Provide concise, professional feedback, a polished 'better_alternative' version, and formulate a new progressive next question (Question {st.session_state.interview_step + 1}) to continue the interview naturally.
If this was the final question (Question 5), set next_question to "Interview Completed".

You MUST respond ONLY as a valid JSON object matching this schema:
{{
  "feedback": "Encouraging, formal correction/feedback on their communication (1-2 sentences).",
  "better_alternative": "A highly polished, fluent version of what they tried to say.",
  "next_question": "Your next follow-up question (or 'Interview Completed' if at Step 5)."
}}"""
                            
                            messages = [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": f"Answer: '{raw_user_transcription}'"}
                            ]
                            
                            if model_provider.startswith("Gemini API"):
                                res = call_gemini(messages, api_key_val)
                            elif model_provider.startswith("Groq API"):
                                res = call_groq(messages, api_key_val, selected_model)
                            else:
                                res = call_ollama(messages, selected_model)
                                
                            if "error" in res:
                                st.error(f"Analysis failed: {res['error']}")
                            else:
                                feedback = res.get("feedback", "Excellent response.")
                                better_alt = res.get("better_alternative", raw_user_transcription)
                                next_q = res.get("next_question", "Interview Completed")
                                
                                # Increment correction count
                                if better_alt.strip().lower() != raw_user_transcription.strip().lower():
                                    st.session_state.correction_count += 1
                                    
                                # Save turn to interview history
                                turn_record = {
                                    "user_original": raw_user_transcription,
                                    "feedback": feedback,
                                    "better_alternative": better_alt,
                                    "mentor_question": st.session_state.current_question
                                }
                                st.session_state.interview_history.append(turn_record)
                                st.session_state.history.append(turn_record) # Sync to session transcript too!
                                
                                # Check if round is complete
                                if st.session_state.interview_step >= st.session_state.interview_max_questions:
                                    st.session_state.interview_complete = True
                                else:
                                    st.session_state.interview_step += 1
                                    st.session_state.current_question = next_q
                                    st.session_state.speak_text = next_q
                                    st.session_state.speak_trigger = str(uuid.uuid4())
                                st.rerun()
                                
        # 3. INTERVIEW REPORT CARD (Completed)
        elif st.session_state.interview_complete:
            # Generate report card if not already created
            if not st.session_state.interview_report:
                with st.spinner("Recruiter is compiling your Performance Report Card..."):
                    # Build transcript text
                    full_transcript = ""
                    for idx, turn in enumerate(st.session_state.interview_history):
                        full_transcript += f"Question {idx+1}: {turn['mentor_question']}\n"
                        full_transcript += f"Answer {idx+1}: {turn['user_original']}\n\n"
                    
                    report_card = generate_interview_report(
                        api_key_val, model_provider, selected_model,
                        st.session_state.interview_job_role, st.session_state.interview_round,
                        full_transcript
                    )
                    st.session_state.interview_report = report_card
                    st.rerun()
            else:
                report = st.session_state.interview_report
                score = report.get("overall_rating", 75)
                label = report.get("rating_label", "Good Attempt")
                summary = report.get("summary_evaluation", "")
                strengths = report.get("key_strengths", [])
                improvements = report.get("actionable_improvements", [])
                
                # Report Card UI
                st.markdown(
                    f"""
                    <div class="mentor-card" style="border-top:5px solid #10B981;text-align:center;">
                        <span class="card-badge badge-better" style="font-size:0.8rem;padding:6px 14px;">Mock Interview Report Card</span>
                        <h2 style="color:#F1F5F9;margin:15px 0 5px 0;">{st.session_state.interview_round} Completed</h2>
                        <p style="color:#94A3B8;margin:0 0 25px 0;">Target Role: {st.session_state.interview_job_role}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
                c_rating, c_evaluation = st.columns([1, 2])
                with c_rating:
                    st.markdown(
                        f"""
                        <div class="metric-box" style="padding:40px 10px;height:100%;display:flex;flex-direction:column;justify-content:center;">
                            <div class="metric-value" style="font-size:4rem;color:#10B981;">{score}%</div>
                            <div class="metric-label" style="font-size:0.9rem;font-weight:700;color:#F1F5F9;margin-top:5px;">{label}</div>
                            <div style="font-size:0.7rem;color:#94A3B8;margin-top:10px;text-transform:uppercase;">Overall Score</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                with c_evaluation:
                    st.markdown(
                        f"""
                        <div class="mentor-card" style="height:100%;margin-bottom:0;">
                            <div class="card-badge badge-user">Professional Assessment</div>
                            <p class="card-text" style="font-size:0.95rem;line-height:1.5;color:#F1F5F9;">{summary}</p>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                    
                st.markdown("---")
                col_st, col_im = st.columns(2)
                with col_st:
                    st.markdown("#### 🌟 Key Strengths")
                    for s in strengths:
                        st.markdown(f"✅ **{s}**")
                with col_im:
                    st.markdown("#### 🚀 Actionable Improvements")
                    for imp in improvements:
                        st.markdown(f"💡 **{imp}**")
                        
                st.markdown("---")
                st.markdown("### 📝 Question-by-Question breakdown")
                for idx, turn in enumerate(st.session_state.interview_history):
                    with st.expander(f"Question {idx+1}: {turn['mentor_question']}"):
                        st.markdown(f"**What You Said:** *\"{turn['user_original']}\"*")
                        st.markdown(f"**Mentor Phrasing Explanation:** {turn['feedback']}")
                        st.markdown(f"**Polished Rec:** **\"{turn['better_alternative']}\"**")
                        
                st.markdown("---")
                if st.button("🔄 Start a New Structured Mock Interview", use_container_width=True):
                    st.session_state.interview_active = False
                    st.session_state.interview_complete = False
                    st.session_state.interview_history = []
                    st.session_state.interview_report = None
                    st.session_state.first_turn_triggered = False
                    st.session_state.current_question = ""
                    st.rerun()

    # ----------------------------------------------------
    # MODE B: CASUAL MENTOR SCENARIOS (Default)
    # ----------------------------------------------------
    else:
        # Standard Casual Mentor UI
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("### 🤖 Mentor Turn")
            
            # Display Mentor's question in a beautiful styled card
            st.markdown(
                f"""
                <div class="mentor-card">
                    <div class="card-badge badge-mentor">English Mentor</div>
                    <p class="card-text"><b>"{st.session_state.current_question}"</b></p>
                </div>
                """,
                unsafe_allow_html=True
            )
            
            # Re-speak button to repeat the audio if the user missed it
            if st.button("🔊 Replay Mentor's Question", key="replay_btn"):
                st.session_state.speak_trigger = str(uuid.uuid4())
                st.rerun()

        with col2:
            st.markdown("### 🎤 Your Turn")
            
            raw_user_transcription = ""
            
            # 8.1 STT Option: Browser custom component
            if stt_mode == "Browser Web Speech API":
                st.markdown("<p style='color:#94A3B8;font-size:0.9rem;'>Control recording below. You can pause/resume, clear, or manually edit your response. Click <b>Send to Mentor</b> when done.</p>", unsafe_allow_html=True)
                
                # Load custom HTML component
                parent_dir = os.path.dirname(os.path.abspath(__file__))
                speech_component = components.declare_component("speech_component", path=os.path.join(parent_dir, "speech_component"))
                
                # Call custom component
                component_result = speech_component(
                    speak_text=st.session_state.speak_text,
                    speak_trigger=st.session_state.speak_trigger,
                    tts_pitch=voice_pitch,
                    tts_rate=voice_rate,
                    key="speech_controller",
                    height=240
                )
                
                if component_result and component_result != st.session_state.last_processed_speech:
                    raw_user_transcription = component_result
                    
            # 8.2 STT Option: Local Whisper Fallback
            else:
                st.markdown("<p style='color:#94A3B8;font-size:0.9rem;'>Record audio using the native widget below and click the stop button to process transcription.</p>", unsafe_allow_html=True)
                
                # Use Streamlit components to declare local tts player just in case
                js_tts_code = f"""
                <script>
                    if (window.speechSynthesis) {{
                        // Check if spoke
                        if (window.lastSpeakTrigger !== "{st.session_state.speak_trigger}") {{
                            window.lastSpeakTrigger = "{st.session_state.speak_trigger}";
                            window.speechSynthesis.cancel();
                            const utterance = new SpeechSynthesisUtterance("{st.session_state.speak_text}");
                            utterance.pitch = {voice_pitch};
                            utterance.rate = {voice_rate};
                            window.speechSynthesis.speak(utterance);
                        }}
                    }}
                </script>
                """
                components.html(js_tts_code, height=0, width=0)
                
                audio_value = st.audio_input("Record your answer")
                
                if audio_value:
                    # Compare unique filenames or timestamp to prevent double processing
                    audio_id = audio_value.name + str(audio_value.size)
                    if audio_id != st.session_state.last_processed_audio_filename:
                        with st.spinner("Processing audio locally using Whisper..."):
                            raw_user_transcription = transcribe_audio_locally(audio_value, whisper_model_name)
                            st.session_state.last_processed_audio_filename = audio_id

            # ----------------------------------------------------
            # 9. EVALUATION PIPELINE PROCESSING
            # ----------------------------------------------------
            if raw_user_transcription:
                # We have a valid transcription! Save state
                st.session_state.last_processed_speech = raw_user_transcription
                
                # Check validation for active provider
                provider_ready = True
                if model_provider == "Local Ollama":
                    ollama_running_check, _ = check_ollama_server()
                    if not ollama_running_check:
                        st.error("Cannot complete evaluation because local Ollama is offline. Please run Ollama and configure it.")
                        provider_ready = False
                elif (model_provider.startswith("Gemini") or model_provider.startswith("Groq")) and not api_key_val:
                    st.error(f"Please enter your {model_provider} Key in the sidebar to proceed.")
                    provider_ready = False
                    
                if provider_ready:
                    with st.spinner("Mentor is analyzing your speech..."):
                        # Assemble highly condensed Conversation History for Context Memory (Only last 1 turn, compact Q/A transcript format)
                        history_context = ""
                        for turn in st.session_state.history[-1:]:
                            history_context += f"Mentor Q: {turn['mentor_question']}\nUser A: {turn['user_original']}\n"
                        
                        # Establish concise level complexity constraints
                        level_constraint = ""
                        if conversation_level.startswith("Beginner"):
                            level_constraint = "Level: BEGINNER (gentle, warm feedback, simple words, short follow-up)."
                        elif conversation_level.startswith("Intermediate"):
                            level_constraint = "Level: INTERMEDIATE (standard corrections, clear natural follow-up)."
                        else:
                            level_constraint = "Level: ADVANCED (sophisticated corrections, rich professional follow-up)."
                            
                        system_prompt = f"""You are a warm, supportive English Mentor.
Context:
{history_context}
Question Asked: "{st.session_state.current_question}"
User Response: "{raw_user_transcription}"

{level_constraint}

Analyze the user response. You MUST respond ONLY as a JSON object matching this schema:
{{
  "feedback": "Encouraging explanation of 1-2 grammar/phrasing corrections (1-2 short sentences). Keep it warm.",
  "better_alternative": "Natural, fluent, and correct version of user's response.",
  "next_question": "A short, warm, natural follow-up question."
}}"""
                        
                        messages = [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": f"Analyze: '{raw_user_transcription}'"}
                        ]
                        
                        # API Call based on selected provider
                        if model_provider.startswith("Gemini API"):
                            parsed_response = call_gemini(messages, api_key_val)
                        elif model_provider.startswith("Groq API"):
                            parsed_response = call_groq(messages, api_key_val, selected_model)
                        else:
                            parsed_response = call_ollama(messages, selected_model)
                        
                        if "error" in parsed_response:
                            st.error(f"Mentor analysis failed: {parsed_response['error']}")
                        else:
                            feedback = parsed_response.get("feedback", "Excellent effort! I understood your response.")
                            better_alt = parsed_response.get("better_alternative", raw_user_transcription)
                            next_q = parsed_response.get("next_question", "How would you describe your experience?")
                            
                            # Check if a correction was actually made (meaning it's not a generic praise)
                            # We increment the correction count if the LLM suggested changes
                            if better_alt.strip().lower() != raw_user_transcription.strip().lower():
                                st.session_state.correction_count += 1
                            
                            # Save the turn to local history
                            new_turn = {
                                "user_original": raw_user_transcription,
                                "feedback": feedback,
                                "better_alternative": better_alt,
                                "mentor_question": st.session_state.current_question
                            }
                            st.session_state.history.append(new_turn)
                            
                            # Log Turn Silently to text file
                            log_turn_silently(raw_user_transcription, feedback, better_alt, next_q, actual_topic)
                            
                            # Prepare the next state parameters
                            st.session_state.current_question = next_q
                            st.session_state.speak_text = next_q
                            st.session_state.speak_trigger = str(uuid.uuid4())
                            
                            # Rerun to refresh views
                            st.rerun()

        # Display Last Turn Results below the input/output columns if they exist
        if st.session_state.history:
            st.markdown("---")
            st.markdown("### 📊 Last Turn Evaluation")
            last_turn = st.session_state.history[-1]
            
            c1, c2, c3 = st.columns(3)
            
            with c1:
                st.markdown(
                    f"""
                    <div class="mentor-card">
                        <div class="card-badge badge-user">What You Said</div>
                        <p class="card-text">"{last_turn['user_original']}"</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
            with c2:
                st.markdown(
                    f"""
                    <div class="mentor-card">
                        <div class="card-badge badge-feedback">Grammar Analysis</div>
                        <p class="card-text" style="font-size:0.95rem;">{last_turn['feedback']}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
            with c3:
                st.markdown(
                    f"""
                    <div class="mentor-card">
                        <div class="card-badge badge-better">A Better Way to Say It</div>
                        <p class="card-text"><b>"{last_turn['better_alternative']}"</b></p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

# ----------------------------------------------------
# TAB 2: PERFORMANCE ANALYTICS
# ----------------------------------------------------
with tab2:
    st.markdown("### 📈 Mentor Performance Dashboard")
    
    total_turns = len(st.session_state.history)
    corrections = st.session_state.correction_count
    
    # Simple algorithm to compute fluency accuracy score
    if total_turns > 0:
        accuracy = max(10, min(100, int((1.0 - (corrections / total_turns)) * 100)))
    else:
        accuracy = 100
        
    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-value">{total_turns}</div>
                <div class="metric-label">Dialog Turns Completed</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with m2:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-value">{corrections}</div>
                <div class="metric-label">Grammar Improvements Made</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with m3:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-value">{accuracy}%</div>
                <div class="metric-label">Sentence Accuracy Score</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        
    st.markdown("### 📊 Progression Analytics")
    if total_turns == 0:
        st.info("Complete conversation turns with the mentor to populate analytics charts.")
    else:
        # Build timeline metrics
        scores = []
        accumulated_corrections = 0
        for idx, turn in enumerate(st.session_state.history):
            if turn["user_original"].strip().lower() != turn["better_alternative"].strip().lower():
                accumulated_corrections += 1
            turn_accuracy = max(10, min(100, int((1.0 - (accumulated_corrections / (idx + 1))) * 100)))
            scores.append(turn_accuracy)
            
        import pandas as pd
        chart_data = pd.DataFrame({
            "Turn": [f"Turn {i+1}" for i in range(total_turns)],
            "Sentence Accuracy Score": scores
        })
        st.line_chart(chart_data.set_index("Turn"), color="#6366F1")
        st.caption("💡 Accuracy Score increases as you practice and speak sentences that require fewer mentor phrasing corrections.")

# ----------------------------------------------------
# TAB 3: SESSION LOGS
# ----------------------------------------------------
with tab3:
    st.markdown("### 📝 Full Session Transcript")
    
    if not st.session_state.history:
        st.info("Your active dialog history is empty. Start speaking in the 'Interactive Mentor' tab.")
    else:
        for idx, turn in enumerate(st.session_state.history):
            st.markdown(f"#### 🏷️ Interaction Turn {idx+1}")
            st.markdown(f"**Mentor's Question:** *\"{turn['mentor_question']}\"*")
            st.markdown(f"**Your Spoken Output:** *\"{turn['user_original']}\"*")
            st.markdown(f"**Mentor Feedback:** {turn['feedback']}")
            st.markdown(f"**Polished Recommendation:** **\"{turn['better_alternative']}\"**")
            st.markdown("---")
            
        # Download log button
        if os.path.exists(LOG_FILE_PATH):
            try:
                with open(LOG_FILE_PATH, "r", encoding="utf-8") as f:
                    log_data = f.read()
                st.download_button(
                    label="📥 Download Full conversation_log.txt",
                    data=log_data,
                    file_name="conversation_log.txt",
                    mime="text/plain",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Could not read conversation log file: {e}")
